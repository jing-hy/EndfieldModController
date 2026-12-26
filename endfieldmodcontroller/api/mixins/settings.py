# SPDX-License-Identifier: AGPL-3.0-only
"""设置页的开关/路径/下载设置与备份目录。"""
from __future__ import annotations


import base64
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from ... import activation, core, dependencies, diagnostics, dlss5_fetcher, downloads, edition, fsutil, hot_reload, integrity, launcher, moddl, modstore, reshade, reshade_integration, runtime_assets, runtime_deps, selfupdate
from ...config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect

from ...messages import msg
from ...usecases.session import components as uc_components
from ...usecases.session import settings as uc_settings


class SettingsMixin:
    """设置页的开关/路径/下载设置与备份目录。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def _backup_new_mods(self, *, log: Any = None, background: bool = False) -> dict[str, Any]:
        """把"库里还没备份过"的 Mod **整份复制**进备份目录（纯备份、只增不减）。

        用户原话：「在根目录下放一个文件夹做 mod 备份，这个文件夹**只增不减**，只要见到新
        mod 就放进去」→ 随后改成「**改成不要打包，纯备份**」。所以：只往里加、从不删、
        已有备份跳过。

        "这次该不该跑"的判据（关着 / 目录重叠 / 已有任务在跑）在 usecases/session/settings.py
        的 backup_gate 里，这里只负责按判据走。
        """
        from ... import modbackup

        def _note(message: str) -> None:
            self.session_ports.observe.log(message)
            if callable(log):
                log(message)

        enabled = modbackup.enabled(self.config)
        status = modbackup.status(self.config) if enabled else {}
        gate = uc_settings.backup_gate(enabled, status, self._modbackup_running)
        if gate == "disabled":
            # 总开关关着：不复制、不建目录，也不写日志 —— 关掉是用户的明确选择，不是故障。
            return {"ok": True, "skipped": True, "reason": "disabled"}
        if gate == "overlap":
            _note(uc_settings.backup_overlap_message(status))
            return {"ok": False, "reason": "backup_dir_overlaps_library", **status}
        if gate == "running":
            return {"ok": True, "skipped": True, "reason": msg("settings.backup_task_running")}
        if background:
            def worker() -> None:
                try:
                    self._backup_new_mods()
                except Exception:  # noqa: BLE001
                    pass

            threading.Thread(target=worker, name="mc-mod-backup", daemon=True).start()
            return {"ok": True, "queued": True}

        with self._modbackup_lock:
            self._modbackup_running = True
        try:
            result = modbackup.backup_all(self.config, self._mods(), log=_note)
            total_bytes = 0
            for p in result["created"]:
                pp = Path(p)
                if pp.is_file():
                    total_bytes += pp.stat().st_size
                elif pp.is_dir():
                    total_bytes += sum(f.stat().st_size for f in pp.rglob("*") if f.is_file())
            total_mb = total_bytes / 1048576
            if result.get("created"):
                _note(uc_settings.backup_done_message(result, total_mb))
            if result.get("failed"):
                _note(uc_settings.backup_failed_message(result))
            return {"ok": not result.get("failed"), **result}
        finally:
            with self._modbackup_lock:
                self._modbackup_running = False

    def mod_backup_status(self) -> dict[str, Any]:
        """备份仓现状（设置页显示）。"""
        from ... import modbackup

        data = modbackup.status(self.config)
        data["configured"] = modbackup.configured_dir(self.config)
        data["running"] = self._modbackup_running
        try:
            data["pending"] = len(modbackup.pending(self.config, self._mods()))
        except Exception:  # noqa: BLE001
            data["pending"] = 0
        return data

    def set_mod_backup_dir(self, value: str = "") -> dict[str, Any]:
        """设置页「Mod 备份目录」（用户 2026-10-02 要求：备份目录能自行选择）。

        留空 = 回到默认（数据根下的 `mod-backup\\`）。校验、落盘、重叠拒绝都在
        `modbackup.set_backup_dir` 里做，这里只负责写日志并把最新状态回给界面。
        """
        from ... import modbackup

        result = modbackup.set_backup_dir(self.config, value)
        if result.get("ok"):
            if result.get("changed"):
                launcher._append_log(
                    self.config,
                    f"Mod 备份目录已改为 {result['dir']}"
                    "（新目录里还没有备份，下次扫描后会把库里每个 Mod 整份复制过去；"
                    f"旧目录 {result.get('previous')} 里的备份原样留着）",
                )
            else:
                launcher._append_log(self.config, f"Mod 备份目录未变：{result['dir']}")
        elif result.get("message"):
            launcher._append_log(self.config, f"WARN Mod 备份目录未改：{result['message']}")
        return {**self.mod_backup_status(), **result}

    def set_mod_backup_enabled(self, enabled: bool = True) -> dict[str, Any]:
        """设置页「Mod 备份」总开关（用户 2026-10-02：「默认开，关了就不备份」）。

        关掉只影响"以后还备不备份"：**已有备份一个都不动**（只增不减是红线），
        重新打开后库里还没备份过的 Mod 会在下次扫描/一键启动时补上。
        切换时写一行日志 —— "关了以后什么都没发生"事后不好判断是不是开关的缘故。
        """
        from ... import modbackup

        result = modbackup.set_enabled(self.config, bool(enabled))
        if result.get("ok"):
            if result.get("changed"):
                if enabled:
                    launcher._append_log(
                        self.config,
                        "Mod 备份已开启：库里新见到的 Mod 会整份复制到 "
                        f"{result.get('dir')}（只增不减，程序不会删那里的文件）",
                    )
                else:
                    launcher._append_log(
                        self.config,
                        "Mod 备份已关闭：不再复制任何 Mod（已有备份原样保留在 "
                        f"{result.get('dir')}，一个都不删）",
                    )
        elif result.get("message"):
            launcher._append_log(self.config, f"WARN Mod 备份开关未改：{result['message']}")
        return {**self.mod_backup_status(), **result}

    def choose_mod_backup_dir(self) -> dict[str, Any]:
        """弹系统「选择文件夹」对话框挑备份目录，挑完立即生效。

        用户 2026-10-02 要求「在设置里能自行选择备份目录」—— 手填路径与点按钮挑都支持。
        没有窗口 / 没有 pywebview 时如实返回失败，让用户改用手填（不做静默兜底）。
        """
        from ... import modbackup

        try:
            import webview  # type: ignore
        except Exception:  # noqa: BLE001
            return {"ok": False, "message": msg("dialog.pywebview_missing_manual_path")}
        # 统一走原生 helper（原来这里自己实现了一套，与 choose_path 重复）
        current = modbackup.backup_dir(self.config)
        native = self._native_file_dialog(True, "选择 Mod 备份目录", initial_dir=str(current))
        if native.get("cancelled"):
            return {"ok": False, "cancelled": True, "message": msg("common.cancelled")}
        if not native.get("ok"):
            return native
        try:
            current.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        return self.set_mod_backup_dir(str(native["path"]))

    def open_mod_backup_dir(self) -> dict[str, Any]:
        """打开备份文件夹（不存在就先建出来，免得点了没反应）。"""
        from ... import modbackup

        target = modbackup.backup_dir(self.config)
        try:
            target.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return {"ok": False, "message": msg("settings.backup_mkdir_failed", error=exc)}
        return self.open_path_in_explorer(str(target))

    def set_component_addon(self, component: str, enabled: bool) -> dict[str, Any]:
        """单独启停 DLSS5 / 第一人称插件，并同步 XXMI 注入库。

        四道闸门（未知组件 / Lite / 总闸 / 显卡支持）与它们**谁先谁后**都在用例层
        addon_gate 里 —— 2026-10-06 白名单写死漏改 mfg、2026-10-09 总闸要排在显卡判据
        之前，两次教训都收敛到那儿了。
        """
        from ... import deviceinfo, launcher

        gpu = None
        if component == "dlss5":
            try:
                gpu = deviceinfo.dlss5_supported()
            except Exception:  # noqa: BLE001 - 探测失败不拦人
                gpu = None
        gate = uc_components.addon_gate(
            self.config, component, bool(enabled),
            known=launcher.COMPONENT_ADDON_GLOBS,
            is_lite=edition.is_lite(), gpu=gpu)
        if not gate.ok:
            self.session_ports.observe.log(
                f"{uc_components.addon_label(component)} 启用被拒绝：{gate.rejected or '未知原因'}")
            return gate.payload()
        setattr(self.config, uc_components.addon_config_key(component), bool(enabled))
        self.config.save()
        result = launcher.set_component_addons(self.config, component, bool(enabled))
        # ⚠️ **必须把落盘后的配置回传给前端**（前端 toggleSwitch 是"乐观更新 + 后台刷新"，
        #    它判断"后端到底存了什么"的唯一依据就是返回值里的 config）。
        result["config"] = uc_components.addon_config_echo(self.config)
        try:
            launcher.configure_dlss5_injection(self.config, enabled=True)
        except Exception as exc:  # noqa: BLE001
            result["warning"] = f"重写注入库失败: {exc}"
        self.session_ports.observe.log(uc_components.addon_message(
            component, bool(enabled), len(result.get("moved") or [])))
        return result

    def set_minimal_injection(self, enabled: bool = True) -> dict[str, Any]:
        """「**统一管理器**」开关的后端。

        用户 2026-10-06 原话：「那个开关就要叫统一管理器，不要讲那么多，默认开，如果这个
        不开，锁快捷键强制关，如果开锁快捷键，这个强制开」。关掉时
        launcher.apply_minimal_injection() 会顺带把「Mod 快捷键锁定」强制关掉。
        闸门（Lite / 总闸）在用例层 minimal_gate。
        """
        from ... import launcher

        gate = uc_components.minimal_gate(self.config, bool(enabled), is_lite=edition.is_lite())
        if not gate.ok:
            return gate.payload()
        self.config.minimal_injection = bool(enabled)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("settings.config_save_failed", error=exc)}
        result = launcher.apply_minimal_injection(
            self.config, log=self.session_ports.observe.log)
        # 注入库要跟着重写：统一管理器开着 ⇒ 底座一定列；关掉后按其它插件开关重算
        try:
            launcher.configure_dlss5_injection(self.config, enabled=True)
        except Exception as exc:  # noqa: BLE001
            result.setdefault("warnings", []).append(f"重写注入库失败: {exc}")
        self.session_ports.observe.log(uc_components.minimal_message(
            bool(enabled), len(result.get("moved") or [])))
        result["config"] = uc_components.minimal_config_echo(self.config, bool(enabled))
        return result

    def set_reshade_disabled(self, enabled: bool = True) -> dict[str, Any]:
        """启动页最上面那道**总闸**：「禁用所有 ReShade 注入」。

        用户 2026-10-09 原话：「…这个开了之后就像现在 dlss4 的那个一样阻止所有 reshade
        注入，要加一层保险，就算之前有 reshade 注入，也能清理出终末地」。

        **开**：落盘 → 关掉依赖它的开关 → 保险（把游戏目录里已有的 ReShade 痕迹搬出去）。
        **关**：只落盘，不自动把那些功能开回来（要不要开由用户自己决定）。
        要关哪几个、要不要清理，由用例层 reshade_disable_plan 决定；这里只执行。
        """
        from ... import game_clean, launcher

        plan = uc_components.reshade_disable_plan(
            self.config, bool(enabled), is_lite=edition.is_lite())
        if not plan.gate.ok:
            return plan.gate.payload()
        closed: list[str] = []
        warnings: list[str] = []
        for key, label in plan.close:
            setattr(self.config, key, False)
            try:
                self._close_reshade_dependent(key)
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"关闭「{label}」时出错: {exc}")
            closed.append(label)
        self.config.reshade_disabled = bool(enabled)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("settings.config_save_failed", error=exc)}
        # 注入库跟着重写：底座不再列（关掉总闸时按其它开关重算）
        try:
            launcher.configure_dlss5_injection(self.config, enabled=True)
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"重写注入库失败: {exc}")
        result: dict[str, Any] = {"ok": True, "closed": closed, "moved": [], "backup_dir": ""}
        if plan.clean_game_dir:
            try:
                cleaned = game_clean.backup_and_clean(self.config, log=self.session_ports.observe.log)
                result["moved"] = cleaned.get("moved") or []
                result["backup_dir"] = cleaned.get("backup_dir") or ""
                if cleaned.get("ok", True) is False:
                    warnings.append(str(cleaned.get("message") or "清理游戏目录注入未完成"))
            except Exception as exc:  # noqa: BLE001 —— 清理失败不该让这个开关本身失败
                warnings.append(f"清理游戏目录注入失败: {exc}")
        if warnings:
            result["warnings"] = warnings
        self.session_ports.observe.log(uc_components.reshade_disable_message(
            bool(enabled), closed, len(result["moved"])))
        result["config"] = uc_components.reshade_config_echo(self.config, bool(enabled))
        return result

    def _close_reshade_dependent(self, key: str) -> None:
        """把依赖 ReShade 的某个开关**真的关掉**（不只改配置：还要动注入库里的文件）。"""
        from ... import launcher

        if key == "dlss5_addon_enabled":
            launcher.set_component_addons(self.config, "dlss5", False)
        elif key == "firstperson_addon_enabled":
            launcher.set_component_addons(self.config, "firstperson", False)
        else:
            launcher.apply_minimal_injection(self.config, log=self.session_ports.observe.log)

    def set_panel_enabled(self, enabled: bool = True) -> dict[str, Any]:
        """「统一面板」开关的后端（2026-11-29，**两版都有，与 ReShade 无关**）。"""
        self.config.panel_enabled = bool(enabled)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("settings.config_save_failed", error=exc)}
        instant = False
        controller = getattr(self, "_overlay_controller", None)
        if controller is not None:
            running = False
            try:
                running = bool(self.game_running().get("running"))
            except Exception:  # noqa: BLE001
                running = False
            if not running:
                instant = bool(controller.sync(bool(enabled)))
        note = "已立即生效" if instant else "重启管理器后生效"
        self.session_ports.observe.log(
            f"统一面板开关{'开启' if enabled else '关闭'}（{note}）")
        return uc_components.panel_enabled_result(bool(enabled), instant=instant)

    def _current_eff_hotkey(self) -> str:
        """优先读取游戏目录 eff.ini 中实际生效的 gui 键，不存在时退回配置。"""
        from ...effpack import constants as _eff_kd
        from ...usecases.eff import hotkey as uc_eff_hotkey

        game_exe = getattr(self.config, "game_exe_path", None)
        if game_exe is not None:
            ini_path = Path(game_exe).parent / _eff_kd.PLUGIN_DIR_NAME / _eff_kd.CONFIG_INI
            if ini_path.is_file():
                try:
                    found = uc_eff_hotkey.read_gui_hotkey(ini_path.read_text(encoding="utf-8", errors="ignore"))
                    if found:
                        return found
                except OSError:
                    pass
        return str(getattr(self.config, "eff_hotkey", "") or uc_eff_hotkey.DEFAULT_EFF_HOTKEY)

    def set_panel_hotkey(self, hotkey: str = "") -> dict[str, Any]:
        """自定义「统一面板」呼出/收起快捷键，校验通过后落盘并热更新。"""
        from ...usecases.overlay import hotkey as uc_hotkey

        raw = str(hotkey or "").strip()
        parsed = uc_hotkey.parse_hotkey(raw)
        if parsed is None:
            return {
                "ok": False,
                "message": msg("settings.panel_hotkey_invalid"),
            }
        normalized = uc_hotkey.format_hotkey(*parsed)
        eff_current = uc_hotkey.canonical_hotkey(self._current_eff_hotkey())
        if eff_current and eff_current == normalized:
            return {
                "ok": False,
                "message": msg("settings.panel_hotkey_conflict_eff", hotkey=normalized),
            }
        self.config.panel_hotkey = normalized
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("settings.config_save_failed", error=exc)}
        active = ""
        controller = getattr(self, "_overlay_controller", None)
        if controller is not None and hasattr(controller, "set_hotkey"):
            try:
                active = str(controller.set_hotkey(normalized) or "")
            except Exception:  # noqa: BLE001
                active = ""
        if active and active != normalized:
            message = f"「{normalized}」已被占用，当前先用「{active}」"
        elif active:
            message = f"统一面板快捷键已改为 {active}（已生效）"
        else:
            message = f"统一面板快捷键已保存为 {normalized}"
        self.session_ports.observe.log(message)
        return {
            "ok": True,
            "hotkey": normalized,
            "active": active or normalized,
            "instant": bool(active),
            "message": message,
        }

    # ── Tauri 原生覆盖层桥接（复用现有门禁与 PanelApi，不碰 pywebview）──────────

    _OVERLAY_CALL_ALLOWLIST = frozenset({
        "bootstrap",
        "apply_action",
        "reload",
        "status",
        "ack_intro",
        "rescan",
        "note_panel_shown",
    })

    def _ensure_tauri_panel_api(self):
        panel = getattr(self, "_tauri_panel_api", None)
        if panel is None:
            from ... import overlay_api

            panel = overlay_api.OverlayApi(api=self)
            self._tauri_panel_api = panel
        return panel

    def overlay_panel_state(self) -> dict[str, Any]:
        """供 Tauri 覆盖层协调线程轮询：是否启用、热键、以及门禁是否允许显示。"""
        import time as _time
        from ... import launcher, overlay_host

        backend = str(getattr(self.config, "panel_backend", "overlay") or "overlay").strip().lower()
        enabled = backend == "overlay" and bool(getattr(self.config, "panel_enabled", True))
        hotkey = str(getattr(self.config, "panel_hotkey", "") or overlay_host.DEFAULT_HOTKEY)
        if not enabled:
            self._tauri_overlay_since = 0.0
            self._tauri_overlay_xxmi = False
            self._tauri_overlay_injected = False
            return {"enabled": False, "hotkey": hotkey, "game_running": False, "should_show": False, "reason": "已关闭"}

        state = self.game_running()
        running = bool(state.get("running"))
        pids = [int(pid) for pid in (state.get("pids") or [])]
        now = _time.monotonic()
        if running:
            if not getattr(self, "_tauri_overlay_since", 0.0):
                self._tauri_overlay_since = now
            if not getattr(self, "_tauri_overlay_xxmi", False):
                if float(getattr(self, "_xxmi_launched_at", 0.0) or 0.0) > 0.0:
                    self._tauri_overlay_xxmi = True
                else:
                    try:
                        self._tauri_overlay_xxmi = bool(launcher.xxmi_process_running(self.config))
                    except Exception:  # noqa: BLE001
                        self._tauri_overlay_xxmi = False
            if not getattr(self, "_tauri_overlay_injected", False):
                for pid in pids:
                    try:
                        if overlay_host.injected_in_process(pid):
                            self._tauri_overlay_injected = True
                            break
                    except Exception:  # noqa: BLE001
                        pass
            decision = overlay_host.evaluate_overlay_gate(
                running=True,
                running_since=float(self._tauri_overlay_since),
                now=now,
                launch_intent_at=float(getattr(self, "_launch_intent_at", 0.0) or 0.0),
                xxmi_seen=bool(getattr(self, "_tauri_overlay_xxmi", False)),
                injected=bool(getattr(self, "_tauri_overlay_injected", False)),
                injected_unreadable=False,
                delay=overlay_host.OVERLAY_READY_DELAY,
                injected_grace=overlay_host.INJECTION_GRACE,
            )
            return {
                "enabled": True,
                "hotkey": hotkey,
                "game_running": True,
                "should_show": bool(decision.get("show")),
                "reason": str(decision.get("reason") or ""),
            }
        self._tauri_overlay_since = 0.0
        self._tauri_overlay_xxmi = False
        self._tauri_overlay_injected = False
        return {"enabled": True, "hotkey": hotkey, "game_running": False, "should_show": False, "reason": ""}

    def overlay_call(self, method: str = "", *args: Any) -> Any:
        """供 Tauri 原生覆盖层前端调用现有面板 API（白名单转发）。"""
        name = str(method or "").strip()
        if name not in self._OVERLAY_CALL_ALLOWLIST:
            return {"ok": False, "message": f"不支持的覆盖层方法: {name}"}
        panel = self._ensure_tauri_panel_api()
        fn = getattr(panel, name, None)
        if not callable(fn):
            return {"ok": False, "message": f"覆盖层方法不可用: {name}"}
        return fn(*args)

    def set_eff_hotkey(self, hotkey: str = "") -> dict[str, Any]:
        """自定义「EFF 菜单」呼出快捷键，拒绝与统一面板冲突并写回 plugin/eff.ini。"""
        from ...effpack import constants as _eff_kd
        from ...usecases.eff import hotkey as uc_eff_hotkey
        from ...usecases.overlay import hotkey as uc_hotkey

        raw = str(hotkey or "").strip()
        parsed = uc_hotkey.parse_hotkey(raw)
        if parsed is None:
            return {
                "ok": False,
                "message": msg("settings.eff_hotkey_invalid"),
            }
        normalized = uc_hotkey.format_hotkey(*parsed)
        panel_current = uc_hotkey.canonical_hotkey(
            str(getattr(self.config, "panel_hotkey", "") or uc_hotkey.DEFAULT_HOTKEY)
        )
        if panel_current and panel_current == normalized:
            return {
                "ok": False,
                "message": msg("settings.eff_hotkey_conflict_panel", hotkey=normalized),
            }
        self.config.eff_hotkey = normalized
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("settings.config_save_failed", error=exc)}

        applied_ini = False
        game_exe = getattr(self.config, "game_exe_path", None)
        if game_exe is not None:
            ini_path = Path(game_exe).parent / _eff_kd.PLUGIN_DIR_NAME / _eff_kd.CONFIG_INI
            if ini_path.is_file():
                try:
                    content = ini_path.read_text(encoding="utf-8", errors="ignore")
                    updated = uc_eff_hotkey.apply_gui_hotkey(content, normalized)
                    if updated != content:
                        ini_path.write_text(updated, encoding="utf-8")
                    applied_ini = True
                except OSError as exc:
                    return {
                        "ok": False,
                        "message": msg("settings.eff_hotkey_write_failed", error=exc),
                    }
        if applied_ini:
            message = f"EFF 唤起快捷键已改为 {normalized}（游戏内按一次热重载键或重启游戏后生效）"
        else:
            message = f"EFF 唤起快捷键已保存为 {normalized}（安装并部署 EFF 后自动写入）"
        self.session_ports.observe.log(message)
        return {
            "ok": True,
            "hotkey": normalized,
            "applied_ini": applied_ini,
            "message": message,
        }

    def set_hotkey_takeover(self, enabled: bool) -> dict[str, Any]:
        """「Mod 快捷键锁定」的后端（2026-11-29 起**与 ReShade 解绑**）。

        锁键做的事没变：把 staging 里每个 Mod 的 [Key*] 改写成内部键，避免多个 Mod 抢同一个
        真实键。变的是前提 —— 替代入口是**统一面板**（外部覆盖层，两版都有），所以这里不再
        要求 ReShade 底座、也不再被总闸拦住。判据与文案在用例层 hotkey_takeover_result。
        """
        from ... import launcher

        self.config.hotkey_takeover = bool(enabled)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("settings.config_save_failed", error=exc)}
        panel_ok = launcher.panel_available(self.config)
        running = False
        try:
            running = bool(self.game_running().get("running"))
        except Exception:  # noqa: BLE001
            running = False
        # 锁键写在 staging 副本上 ⇒ 必须重铺一次才会落到下次启动使用的文件里（只重铺、
        # 不跑 prepare_launch：那会展开 100MB 资产，见 hot_reload 的教训）。
        reprepared = not running
        if reprepared:
            self._run_background(self._reprepare_in_background)
        self.session_ports.observe.log(uc_components.hotkey_takeover_message(
            bool(enabled), panel_ok=panel_ok,
            possible=bool(panel_ok and core.HOTKEY_LOCK_ENABLED)))
        return uc_components.hotkey_takeover_result(
            self.config, bool(enabled), panel_ok=panel_ok,
            lock_enabled=bool(core.HOTKEY_LOCK_ENABLED), running=running, reprepared=reprepared)

    def choose_path(self, directory: bool = False, title: str = "选择路径",
                    file_types: tuple = (), initial_dir: str = "") -> dict[str, Any]:
        """弹出**系统原生的**选择框，返回用户选中的路径。

        ⚠️ **为什么不用 tkinter**（2026-10-03 用户报「mod 库的浏览点了没反应」）：
        这里原来用 `tkinter.filedialog`，而 `scripts/build_exe.py` 把
        **`tkinter` 放进了排除名单**（`for skip in ("tkinter", "matplotlib", ...)`）
        ⇒ **exe 里没有 tkinter**（实测：二进制里 `tkinter` / `_tkinter` 各出现 0 次）
        ⇒ 这个函数**永远返回 `tkinter unavailable`** ⇒ 界面上就是"点了没反应"。

        现在**优先用 pywebview 自带的原生选择框**（`window.create_file_dialog`）：
        它是系统对话框、不依赖 tkinter、也不用新增任何依赖。
        拿不到 window（源码模式/异常）时**退回 tkinter**；两条都不行才如实报错
        —— 而且这次前端**会把原因弹出来**，不再静默。
        """
        # ── 首选：pywebview 原生对话框（统一走 helper）──────────────────────
        native = self._native_file_dialog(directory, title, file_types, initial_dir=initial_dir)
        if native.get("ok") or native.get("cancelled"):
            return native
        # 原生这条路走不通（比如源码模式下没有窗口）→ 记一条日志再退回 tkinter
        launcher._append_log(
            self.config, f"原生选择框不可用（改用 tkinter 兜底）：{native.get('message')}")

        # ── 退回：tkinter（源码模式通常可用）────────────────────────────────
        try:
            import tkinter as tk
            from tkinter import filedialog
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"选择路径失败：tkinter 也不可用（{exc}）")
            return {"ok": False,
                    "message": msg("dialog.no_file_dialog_available")}
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            resolved_dir = self._resolve_dialog_dir(initial_dir, is_dir=directory)
            dialog_kwargs: dict[str, Any] = {"title": title}
            if resolved_dir:
                dialog_kwargs["initialdir"] = resolved_dir
            if directory:
                selected = filedialog.askdirectory(**dialog_kwargs)
            else:
                selected = filedialog.askopenfilename(**dialog_kwargs)
            root.destroy()
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"选择路径失败：{exc}")
            return {"ok": False, "message": msg("dialog.open_failed", error=exc)}
        if not selected:
            return {"ok": False, "cancelled": True, "message": "cancelled"}
        return {"ok": True, "path": selected}

    def choose_background_image(self) -> dict[str, Any]:
        """界面背景图：系统文件框选一张图片，存进配置（留空 = 不显示）。"""
        picked = self.choose_path(
            directory=False,
            title="选择界面背景图片",
            file_types=("图片 (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.gif)",),
            initial_dir=str(getattr(self.config, "ui_background_image", "") or ""),
        )
        if not picked.get("ok"):
            return picked
        path = Path(str(picked.get("path") or ""))
        rejected = uc_settings.background_image_gate(path, path.is_file())
        if rejected:
            return {"ok": False, "message": rejected}
        self.config.ui_background_image = self.config.store_path(path)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("settings.background_config_save_failed", error=exc)}
        self.session_ports.observe.log(f"界面背景图：{path}")
        return {"ok": True, "path": str(path), "stored": self.config.ui_background_image}

    def clear_background_image(self) -> dict[str, Any]:
        """清除界面背景图（恢复成纯色底）。"""
        self.config.ui_background_image = ""
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("settings.background_config_save_failed", error=exc)}
        launcher._append_log(self.config, "界面背景图：已清除")
        return {"ok": True}

    def clear_run_logs(self) -> dict[str, Any]:
        """「立即清理运行日志」：按保留天数清理一次（忽略自动清理开关）。"""
        from ... import diagnostics

        result = diagnostics.auto_clear_logs(self.config, force=True)
        result["message"] = uc_settings.clear_logs_message(result)
        return result

    def get_download_settings(self) -> dict[str, Any]:
        from ... import fastnet

        return {
            "policy": fastnet.get_policy(),
            "line_mode": fastnet.get_line_mode(),
            # GitHub 镜像源：""=自动 / "direct"=仅直连 / 某域名=优先用它
            "mirror": fastnet.get_mirror(),
            # 界面直接照这个列表渲染单选（每项已带"最后实测速度/失败次数"）
            "mirrors": fastnet.mirror_table(),
            "lines": fastnet.line_status(),
            "status": fastnet.status(),
        }

    def set_download_settings(self, policy: str = "", line_mode: str = "",
                              mirror: str | None = None) -> dict[str, Any]:
        """改下载设置。mirror 传 None = 不改（空字符串是**有效值**，代表"自动"）。

        要改哪几项由用例层 download_settings_updates 决定（镜像源的空值语义踩过坑）。
        """
        from ... import fastnet

        for key, value in uc_settings.download_settings_updates(policy, line_mode, mirror):
            if key == "policy":
                fastnet.set_policy(value)
                self.config.download_boost = fastnet.get_policy()
            elif key == "line_mode":
                fastnet.set_line_mode(value)
                self.config.download_line = fastnet.get_line_mode()
            else:
                fastnet.set_mirror(value)
                self.config.download_mirror = fastnet.get_mirror()
        try:
            self.config.save()
        except OSError:
            pass
        self.session_ports.observe.log(uc_settings.download_settings_message(
            fastnet.get_policy(), fastnet.get_line_mode(), fastnet.get_mirror()))
        return self.get_download_settings()

    def set_download_mirror(self, name: str = "") -> dict[str, Any]:
        """界面单选「GitHub 镜像源」：直接落配置并立即生效（不用重启）。"""
        return self.set_download_settings(mirror=str(name or ""))

    def clear_download_lines(self) -> dict[str, Any]:
        from ... import fastnet

        fastnet.clear_line_cache()
        launcher._append_log(self.config, "已清除下载线路记录")
        return self.get_download_settings()
