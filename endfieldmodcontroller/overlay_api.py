# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层窗口的专属 js_api：只做面板需要的四件事。

为什么不把 `EndfieldModControllerApi` 整个挂到覆盖层窗口上：

* 它有一百多个方法（下载、卸载、铺装、清理…），覆盖层是"游戏上的一层浮窗"，
  不该具备整机管理权限 —— 一旦前端被注入脚本，攻击面完全不同；
* 覆盖层要的只有：**给我动作清单**、**切一档**、**重载**、**状态**。

## 重载为什么不在调用里同步做

`hot_reload.send_f10` 要先把游戏拉前台、再 `SendInput`、还要按住 180ms
（见 `hot_reload.py` 的两条硬约束），一次 0.4~0.6 秒。js_api 调用跑在 GUI 线程上，
同步做会让面板点一下卡半秒。所以这里改成：**立即写值并返回，重载交给后台合并器**，
连续点多个动作只发一次 F10。
"""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any, Callable

from . import hot_reload, launcher, panel_model

#: **只用于合并连点**的窗口，不是"每次点击都要等的延迟"。
#: 2026-11-29 用户：「感觉切换有点慢，直接 F10 只要 0.2 秒」——原来这里是 0.5 秒，
#: 而且是"先等 0.5 秒再发 F10"，单次点击硬生生多出半秒。现在改成**领先触发**：
#: 第一下立刻发，只有"重载还没结束又点了第二下"才会用到这个窗口去合并。
RELOAD_DEBOUNCE_SECONDS = 0.12


class ReloadScheduler:
    """把短时间内的多次 F10 合并成一次；结果能被 `status()` 读到。"""

    def __init__(
        self,
        send: Callable[[], dict[str, Any]],
        *,
        debounce: float = RELOAD_DEBOUNCE_SECONDS,
    ) -> None:
        self._send = send
        self._debounce = max(0.0, float(debounce))
        self._lock = threading.Lock()
        self._event = threading.Event()
        self._thread: threading.Thread | None = None
        self._stopping = False
        self._pending = False
        self._running = False
        self._last_result: dict[str, Any] | None = None

    def schedule(self) -> None:
        with self._lock:
            self._pending = True
            if self._thread is None or not self._thread.is_alive():
                self._stopping = False
                self._thread = threading.Thread(
                    target=self._loop, name="mc-overlay-reload", daemon=True,
                )
                self._thread.start()
        self._event.set()

    def _loop(self) -> None:
        while True:
            self._event.wait()
            with self._lock:
                if self._stopping:
                    return
                self._pending = False
                self._running = True
                self._event.clear()
            # ★ **领先触发**（2026-11-29 用户：「切换有点慢，直接 F10 只要 0.2 秒」）：
            #   第一下点击立刻发 F10，不再先等去抖窗口 —— 否则单次点击白等半秒。
            #   去抖只用来处理"重载进行中又点了好几下"：那一轮结束后合并成一次。
            try:
                result = self._send()
            except Exception as exc:  # noqa: BLE001 - 重载失败要如实回给界面
                result = {"ok": False, "message": f"重载失败：{exc}"}
            with self._lock:
                self._last_result = result
                self._running = False
                if not self._pending:
                    return
            # 还有排队的点击 ⇒ 等一个很短的合并窗口，把它们收成一次重载
            if self._debounce:
                time.sleep(self._debounce)

    @property
    def busy(self) -> bool:
        with self._lock:
            return bool(self._pending or self._running)

    @property
    def last_result(self) -> dict[str, Any] | None:
        with self._lock:
            return dict(self._last_result) if self._last_result else None

    def stop(self) -> None:
        with self._lock:
            self._stopping = True
        self._event.set()


class OverlayApi:
    """挂在覆盖层窗口上的 js_api。"""

    def __init__(
        self,
        api: Any,
        *,
        hotkey: str = "",
        scale: float = 1.0,
        reload_debounce: float = RELOAD_DEBOUNCE_SECONDS,
        throttle_interval: float = panel_model.MIN_ACTION_INTERVAL_SECONDS,
    ) -> None:
        self._api = api
        self._host: Any = None
        self._hotkey = hotkey
        self._scale = scale
        self._throttle = panel_model.ActionThrottle(interval=throttle_interval)
        self._lock = threading.Lock()
        self._views_cache: list[panel_model.ActionView] = []
        self._reload = ReloadScheduler(self._send_f10, debounce=reload_debounce)
        #: 面板「呼出」次数。每次 show 递增，前端据此重读档位（2026-12-06 用户要求：
        #  「每次开面板的时候就记录一次」）。
        self._open_seq = 0

    # -- 内部 ----------------------------------------------------------------

    @property
    def _config(self) -> Any:
        return self._api.config

    def _log(self, message: str) -> None:
        try:
            launcher._append_log(self._config, message)
        except Exception:  # noqa: BLE001 - 记日志失败不能挡面板
            pass

    def _load_views(self, *, force: bool = False) -> list[panel_model.ActionView]:
        with self._lock:
            if self._views_cache and not force:
                return self._views_cache
        _, views = panel_model.load_views(self._config.controller_dir)
        with self._lock:
            self._views_cache = views
        return views

    def _views_with_state(self) -> list[dict[str, Any]]:
        views = self._load_views()
        user_ini = Path(self._config.user_ini_path)
        targets = [key for view in views for key in view.targets]
        current = panel_model.read_current(user_ini, targets)
        payload: list[dict[str, Any]] = []
        for view in views:
            entry = view.to_dict()
            index = panel_model.current_index(view, current)
            entry["index"] = index
            entry["current"] = (
                view.values[index] if 0 <= index < len(view.values) else ""
            )
            payload.append(entry)
        return payload

    def _send_f10(self) -> dict[str, Any]:
        try:
            result = hot_reload.send_f10(self._config, log=self._log)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"发 F10 失败：{exc}"}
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
        current = panel_model.read_current(user_ini, targets)
        written = 0
        for view in views:
            written += panel_model.record_missing(view, user_ini, current)
        with self._lock:
            self._views_cache = list(self._views_cache or views)
        return written

    def note_panel_shown(self) -> dict[str, Any]:
        """面板**每次呼出**都记一次：补记没落盘的动作当前档位，并推进 `open_seq`。

        由 `overlay_host.OverlayHost.show()` 的 `on_shown` 回调触发（app.py 接线）。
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
        except panel_model.PanelDataError as exc:
            return {"ok": False, "error": str(exc), "actions": [], "groups": [], "status": self.status()}
        groups = panel_model.group_views(self._load_views())
        return {"ok": True, "actions": actions, "groups": groups, "status": self.status()}

    def apply_action(self, wire_id: Any) -> dict[str, Any]:
        """把某个动作切到下一档；写值后排队一次 F10。"""
        try:
            target_wire = int(wire_id)
        except (TypeError, ValueError):
            return {"ok": False, "error": f"动作号不合法：{wire_id!r}"}
        try:
            views = self._load_views()
        except panel_model.PanelDataError as exc:
            return {"ok": False, "error": str(exc)}
        view = next((item for item in views if item.wire_id == target_wire), None)
        if view is None:
            return {"ok": False, "error": f"没有这个动作：{target_wire}"}
        if not self._throttle.allow(view.action_id):
            return {"ok": False, "wire_id": target_wire, "error": "点太快了，稍等一下"}

        result = panel_model.apply_action(view, Path(self._config.user_ini_path))
        if not result.get("ok"):
            return result

        game_running = False
        try:
            game_running = bool(self._api.game_running().get("running"))
        except Exception:  # noqa: BLE001
            game_running = False
        if game_running:
            self._reload.schedule()
            result["reload"] = "queued"
        else:
            result["reload"] = "skipped"
            result["message"] = "已保存；终末地没在运行，下次启动时生效"
        self._log(
            f"面板动作 #{target_wire} {view.label}：{result.get('from')!r} → {result.get('to')!r}"
            f"（{'已排队重载' if game_running else '游戏未运行'}）"
        )
        return result

    def reload(self) -> dict[str, Any]:
        """手动重载（面板上的「重载」按钮）。"""
        try:
            running = bool(self._api.game_running().get("running"))
        except Exception:  # noqa: BLE001
            running = False
        if not running:
            return {"ok": False, "message": "终末地当前没有运行，无法重载"}
        self._reload.schedule()
        return {"ok": True, "message": "已排队重载", "queued": True}

    def status(self) -> dict[str, Any]:
        """面板底部状态行 / 首屏判断用。"""
        game_running = False
        game_window = ""
        try:
            state = self._api.game_running()
            game_running = bool(state.get("running"))
            game_window = str(state.get("window") or "")
        except Exception:  # noqa: BLE001
            pass
        controller_dir = Path(self._config.controller_dir)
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
            "actions_ready": (controller_dir / panel_model.MANIFEST_NAME).is_file(),
            "controller_dir": str(controller_dir),
            "user_ini": str(self._config.user_ini_path),
            "hotkey": self._hotkey,
            "scale": self._scale,
            "reload_busy": self._reload.busy,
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
            return {"ok": False, "error": "面板还没创建"}
        try:
            started = host.drag_move()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": f"拖动失败：{exc}"}
        if not started:
            return {"ok": False, "error": "面板还没就绪"}
        # 位置由 OverlayHost 在拖动结束时通过 `on_moved` 回写（见 app.py 的接线）。
        return {"ok": True, "dragging": True}

    def ack_intro(self) -> dict[str, Any]:
        """首次使用提示页点「知道了」：记下已读（只写一次，之后不再弹）。"""
        try:
            self._config.panel_intro_seen = True
            self._config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": f"保存失败：{exc}"}
        self._log("统一面板：首次使用说明已确认")
        return {"ok": True}

    def rescan(self) -> dict[str, Any]:
        """动作清单变了（刚铺完 Mod）后让面板重新读一次。"""
        try:
            self._load_views(force=True)
        except panel_model.PanelDataError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True}

    def bind_host(self, host: Any) -> None:
        """把窗口宿主接进来（app 组装时调用；缺省时 close() 会如实报不可用）。"""
        self._host = host

    def close(self) -> dict[str, Any]:
        """收起面板（面板上的「收起」按钮 / Esc）。"""
        host = self._host
        if host is None:
            return {"ok": False, "error": "面板宿主还没就绪"}
        try:
            host.hide()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": f"收起面板失败：{exc}"}
        return {"ok": True}

    def shutdown(self) -> None:
        self._reload.stop()
