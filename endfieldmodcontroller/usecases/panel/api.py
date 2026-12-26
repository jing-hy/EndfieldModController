# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层窗口的专属 js_api：只做面板需要的四件事（**js_api 方法名一个不改**）。

为什么不把 `EndfieldModControllerApi` 整个挂到覆盖层窗口上：

* 它有一百多个方法（下载、卸载、铺装、清理…），覆盖层是"游戏上的一层浮窗"，
  不该具备整机管理权限 —— 一旦前端被注入脚本，攻击面完全不同；
* 覆盖层要的只有：**给我动作清单**、**切一档**、**重载**、**状态**。

## 重载为什么不在调用里同步做

`hot_reload.send_f10` 要先把游戏拉前台、再 `SendInput`、还要按住 180ms
（见 `hot_reload.py` 的两条硬约束），一次 0.4~0.6 秒。js_api 调用跑在 GUI 线程上，
同步做会让面板点一下卡半秒。所以这里改成：**立即写值并返回，重载交给后台合并器**，
连续点多个动作只发一次 F10（合并器在 `usecases/panel/reload.py`）。
"""
from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

from ...messages import msg

from . import apply as _apply
from . import ports as _ports
from . import reload as _reload
from . import state as _state
from . import throttle as _throttle
from . import views as _views

RELOAD_DEBOUNCE_SECONDS = _reload.RELOAD_DEBOUNCE_SECONDS


class OverlayApi:
    """挂在覆盖层窗口上的 js_api。"""

    def __init__(
        self,
        api: Any,
        *,
        ports: _ports.Ports,
        hotkey: str = "",
        scale: float = 1.0,
        reload_debounce: float = RELOAD_DEBOUNCE_SECONDS,
        throttle_interval: float = _throttle.MIN_ACTION_INTERVAL_SECONDS,
    ) -> None:
        self._api = api
        self._ports = ports
        self._host: Any = None
        self._hotkey = hotkey
        self._scale = scale
        self._throttle = _throttle.ActionThrottle(interval=throttle_interval)
        self._lock = threading.Lock()
        self._views_cache: list[_views.ActionView] = []
        #: 上次读清单时它的 (mtime, size)。清单被重写（热重载/生成控制器）就自动重读 ——
        #: 2026-12-13 现场：面板只认自己那份缓存，游戏跑着重新生成控制器后仍显示旧 Mod 列表。
        self._views_signature: tuple[int, int] = (0, 0)
        # 按住 Alt 时发出去的 F10 会被游戏/注入器吞掉 ⇒ 让合并器**先等松开再发**：
        # 没按就立刻发（用户看不到任何等待提示），按着就一直等（界面只在这时显示"重载中"）。
        self._reload = _reload.ReloadScheduler(
            self._send_f10, debounce=reload_debounce,
            alt_held=lambda: bool(self._ports.reload.alt_down()),
        )
        #: 面板「呼出」次数。每次 show 递增，前端据此重读档位（2026-12-06 用户要求：
        #  「每次开面板的时候就记录一次」）。
        self._open_seq = 0
        self._key_lock = threading.Lock()

    # -- 内部 ----------------------------------------------------------------

    @property
    def _config(self) -> Any:
        return self._api.config

    def _log(self, message: str) -> None:
        try:
            self._ports.logs.write(self._config, message)
        except Exception:  # noqa: BLE001 - 记日志失败不能挡面板
            pass

    def _load_views(self, *, force: bool = False) -> list[_views.ActionView]:
        """读动作清单；**文件变了就重读**（缓存只在清单没动时生效）。

        为什么判签名而不是一直重读：`status()` 每 1.5 秒被前端轮询一次，重读并解析
        `actions.json` 是白花；而只判缓存又会让"热重载重新生成了清单"看不见。
        """
        signature = _views.manifest_signature(self._ports, self._config.controller_dir)
        with self._lock:
            if self._views_cache and not force and signature == self._views_signature:
                return self._views_cache
        _, views = _views.load_views(self._ports, self._config.controller_dir)
        with self._lock:
            self._views_cache = views
            self._views_signature = signature
        return views

    def _views_with_state(self) -> list[dict[str, Any]]:
        views = self._load_views()
        user_ini = Path(self._config.user_ini_path)
        targets = [key for view in views for key in view.targets]
        current = _state.read_current(self._ports, user_ini, targets)
        payload: list[dict[str, Any]] = []
        for view in views:
            entry = view.to_dict()
            index = _state.current_index(view, current)
            entry["index"] = index
            entry["current"] = (
                view.values[index] if 0 <= index < len(view.values) else ""
            )
            payload.append(entry)
        return payload

    def _send_f10(self) -> dict[str, Any]:
        def _attempt() -> dict[str, Any]:
            return self._ports.reload.send_f10(self._config, log=self._log)

        try:
            result = _attempt()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("panel.send_f10_failed", error=exc)}
        # ⚠️ **抢不到前台时收起面板再发一次**（2026-12-13 现场）：面板一收，前台必然回到游戏，
        #    3DMigoto 的 `check_foreground_window` 才放行 F10。只有明确"没抢到"才这么做 ——
        #    正常情况（focused=True 或后端没给这个字段）绝不隐式多收一次面板。
        if result.get("focused") is False and self._host is not None:
            self._log("面板重载：游戏窗口没抢到前台 —— 先收起面板再发一次 F10")
            try:
                self._host.hide()
                time.sleep(0.25)
                result = _attempt()
            except Exception as exc:  # noqa: BLE001 —— 收起失败也要把面板恢复
                self._log(f"面板重载：收起面板失败（忽略）：{exc}")
            finally:
                try:
                    self._host.show()
                except Exception as exc:  # noqa: BLE001
                    self._log(f"面板重载：重新显示面板失败（忽略）：{exc}")
        message = str(result.get("message") or "")
        self._log(f"面板重载：{message or result}")
        return result

    def _record_missing(self) -> int:
        """把所有动作里**还没记录**的当前档位补写进 d3dx_user.ini。返回写入的键数。

        为什么要有它（2026-12-06 用户）：「同一面板开始的时候不要未记录，每次开面板的
        时候就记录一次」。面板读的是 `persist` 变量，没记录过就只能显示「未记录」；
        补一条等于把 mod ini 的初值落盘，行为不变、面板有档位可显示。
        """
        views = self._load_views()
        user_ini = Path(self._config.user_ini_path)
        targets = [key for view in views for key in view.targets]
        current = _state.read_current(self._ports, user_ini, targets)
        written = 0
        for view in views:
            written += _state.record_missing(self._ports, view, user_ini, current)
        with self._lock:
            self._views_cache = list(self._views_cache or views)
        return written

    def note_panel_shown(self) -> dict[str, Any]:
        """面板**每次呼出**都记一次：补记没落盘的动作当前档位，并推进 `open_seq`。

        由 `OverlayHost.show()` 的 `on_shown` 回调触发（组合根接线）。
        前端轮询 `status().open_seq`，一旦变化就重新 bootstrap ⇒ 面板不会停在旧值/未记录。
        """
        with self._lock:
            self._open_seq += 1
            seq = self._open_seq
        written = 0
        try:
            written = self._record_missing()
        except Exception as exc:  # noqa: BLE001 - 记录失败不能挡面板
            self._log(f"面板打开：记录当前档位失败（忽略）：{exc}")
        self._log(f"面板打开（第 {seq} 次）：补记录 {written} 项动作的当前档位")
        return {"ok": True, "seq": seq, "recorded": written}

    # -- js_api --------------------------------------------------------------

    def bootstrap(self) -> dict[str, Any]:
        """面板首屏数据：分组动作 + 当前档位 + 环境状态。"""
        # 首开页面也补记一次（呼出回调与页面加载可能同时发生，这里幂等）。
        try:
            self._record_missing()
        except Exception:  # noqa: BLE001
            pass
        try:
            actions = self._views_with_state()
        except _views.PanelDataError as exc:
            return {"ok": False, "error": str(exc), "actions": [], "groups": [], "status": self.status()}
        groups = _views.group_views(self._load_views())
        return {"ok": True, "actions": actions, "groups": groups, "status": self.status()}

    def apply_action(self, wire_id: Any) -> dict[str, Any]:
        """把某个动作切到下一档；写值后排队一次 F10。"""
        try:
            target_wire = int(wire_id)
        except (TypeError, ValueError):
            return {"ok": False, "error": msg("panel.bad_action_id", wire_id=wire_id)}
        try:
            views = self._load_views()
        except _views.PanelDataError as exc:
            return {"ok": False, "error": str(exc)}
        view = next((item for item in views if item.wire_id == target_wire), None)
        if view is None:
            return {"ok": False, "error": msg("panel.action_not_found", wire_id=target_wire)}
        if not self._throttle.allow(view.action_id):
            return {"ok": False, "wire_id": target_wire, "error": msg("panel.throttled")}

        result = _apply.apply_action(
            self._ports, view, Path(self._config.user_ini_path),
        )
        if not result.get("ok"):
            return result

        game_running = False
        try:
            game_running = bool(self._ports.games.state().get("running"))
        except Exception:  # noqa: BLE001
            game_running = False
        if game_running:
            # ★ **先按控制器协议发一串键**（2026-12-13 现场）：只写值 + F10 的话，Mod 里
            #    由命令列表算出来的状态不会重算 —— 变量改了、模型不变（"按了没反应"）。
            #    2026-12-26 优化：改为后台线程**串行异步**发键（每个键 hold+gap 约 0.3s，
            #    同步发送会让面板每次点击硬卡 1.5~2 秒）；写值已同步完成，前端可立刻响应。
            def _dispatch_keys(wire: int = target_wire) -> None:
                with self._key_lock:
                    try:
                        keys = self._ports.reload.send_controller_keys(
                            self._config, wire, log=self._log)
                    except Exception as exc:  # noqa: BLE001 —— 发键失败不该让"已写值"回滚
                        self._log(f"面板切档：发送控制键失败（忽略）：{exc}")
                        return
                    if not keys.get("ok"):
                        self._log("面板切档：控制键没发出去 —— 只靠写值 + F10"
                                  "（对靠命令列表出画面的 Mod 会没反应）")

            threading.Thread(
                target=_dispatch_keys, name=f"mc-panel-keys-{target_wire}", daemon=True
            ).start()
            result["keys"] = "queued"
            if bool(getattr(self._config, "panel_skip_auto_reload", True)):
                result["reload"] = "skipped_by_setting"
                reload_note = "不自动重载"
            else:
                self._reload.schedule()
                result["reload"] = "queued"
                reload_note = "已排队重载"
        else:
            result["reload"] = "skipped"
            result["message"] = "已保存；终末地没在运行，下次启动时生效"
            reload_note = "游戏未运行"
        self._log(
            f"面板动作 #{target_wire} {view.label}：{result.get('from')!r} → {result.get('to')!r}"
            f"（{reload_note}）"
        )
        return result

    def reload(self) -> dict[str, Any]:
        """手动重载（面板上的「重载」按钮）。"""
        try:
            running = bool(self._ports.games.state().get("running"))
        except Exception:  # noqa: BLE001
            running = False
        if not running:
            return {"ok": False, "message": msg("panel.reload_game_not_running")}
        self._reload.schedule()
        return {"ok": True, "message": msg("panel.reload_queued"), "queued": True}

    def status(self) -> dict[str, Any]:
        """面板底部状态行 / 首屏判断用。"""
        game_running = False
        game_window = ""
        try:
            state = self._ports.games.state()
            game_running = bool(state.get("running"))
            game_window = str(state.get("window") or "")
        except Exception:  # noqa: BLE001
            pass
        controller_dir = Path(self._config.controller_dir)
        #: 前端看到它变了就重新 bootstrap（面板不用等下次呼出才更新）。
        signature = _views.manifest_signature(self._ports, controller_dir)
        # 首次使用提示页：**游戏在跑**才算"用上了面板"（面板只有在游戏里才有意义；
        # 游戏没开时调试呼出不该消耗掉这次说明）。
        intro_pending = bool(
            game_running and not bool(getattr(self._config, "panel_intro_seen", False))
        )
        return {
            "intro_pending": intro_pending,
            # 主题跟随管理器（2026-11-29 用户要求「页面主题色那些要跟随管理器」）：
            # 面板与主界面读同一份 config，前端据此设 data-theme / data-theme-accent，
            # 与 `store.js` 的 applyTheme() 用的是同一套属性名。
            "theme": str(getattr(self._config, "theme", "light") or "light"),
            "theme_accent": str(getattr(self._config, "theme_accent", "blue") or "blue"),
            "game_running": game_running,
            "game_window": game_window,
            "actions_ready": _views.manifest_ready(self._ports, controller_dir),
            "actions_revision": f"{signature[0]}:{signature[1]}",
            "controller_dir": str(controller_dir),
            "user_ini": str(self._config.user_ini_path),
            "hotkey": self._hotkey,
            "scale": self._scale,
            "reload_busy": self._reload.busy,
            # 只有**按着 Alt 在排队**时才为真：界面据此决定显不显示"重载中"提示
            # （2026-12-13：不再一律弹"请松开 Alt"）。
            "reload_waiting_alt": self._reload.waiting_alt,
            "reload_last": self._reload.last_result,
            # 面板每次呼出 +1；前端看到变化就重新读档位（见 note_panel_shown）。
            "open_seq": self._open_seq,
        }

    def panel_drag(self) -> dict[str, Any]:
        """标题栏拖动：用户要求面板可以移动（2026-11-29「统一管理器还是不能移动啊」）。

        拖完把窗口位置写进配置，下次呼出还在原处（0/0 = 还没拖过，自动贴右）。
        """
        host = self._host
        if host is None:
            return {"ok": False, "error": msg("panel.not_created")}
        try:
            started = host.drag_move()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": msg("panel.drag_failed", error=exc)}
        if not started:
            return {"ok": False, "error": msg("panel.not_ready")}
        # 位置由宿主在拖动结束时通过 `on_moved` 回写（见组合根的接线）。
        return {"ok": True, "dragging": True}

    def ack_intro(self) -> dict[str, Any]:
        """首次使用提示页点「知道了」：记下已读（只写一次，之后不再弹）。"""
        try:
            self._config.panel_intro_seen = True
            self._config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": msg("panel.save_failed", error=exc)}
        self._log("统一面板：首次使用说明已确认")
        return {"ok": True}

    def rescan(self) -> dict[str, Any]:
        """动作清单变了（刚铺完 Mod）后让面板重新读一次。"""
        try:
            self._load_views(force=True)
        except _views.PanelDataError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True}

    def bind_host(self, host: Any) -> None:
        """把窗口宿主接进来（组合根组装时调用；缺省时 close() 会如实报不可用）。"""
        self._host = host

    def close(self) -> dict[str, Any]:
        """收起面板（面板上的「收起」按钮 / Esc）。"""
        host = self._host
        if host is None:
            return {"ok": False, "error": msg("panel.host_not_ready")}
        try:
            host.hide()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": msg("panel.hide_failed", error=exc)}
        return {"ok": True}

    def shutdown(self) -> None:
        self._reload.stop()
