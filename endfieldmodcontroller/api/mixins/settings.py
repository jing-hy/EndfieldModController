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


class SettingsMixin:
    """设置页的开关/路径/下载设置与备份目录。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def _backup_new_mods(self, *, log: Any = None, background: bool = False) -> dict[str, Any]:
        """把"库里还没备份过"的 Mod **整份复制**进 `<数据根>\\mod-backup\\`（纯备份、不打包）。

        用户原话：「在根目录下放一个文件夹做 mod 备份，这个文件夹**只增不减**，
        **只要见到新 mod，就打包 zip 放进去**」→ 随后改成「**改成不要打包，纯备份**」。
        所以：只往里加、从不删、已有备份跳过。
        `background=True` 时另起线程（扫描之后顺带触发，不挡界面）。
        """
        from ... import modbackup

        def _note(message: str) -> None:
            launcher._append_log(self.config, message)
            if callable(log):
                log(message)

        if not modbackup.enabled(self.config):
            # 总开关关着（用户 2026-10-02 要求）：不复制、不建目录，也不写日志 ——
            # 关掉是用户的明确选择，不是故障，不该每扫一次就刷一行。
            return {"ok": True, "skipped": True, "reason": "disabled"}

        if background:
            def worker() -> None:
                try:
                    self._backup_new_mods()
                except Exception:  # noqa: BLE001
                    pass

            threading.Thread(target=worker, name="mc-mod-backup", daemon=True).start()
            return {"ok": True, "queued": True}

        with self._modbackup_lock:
            if self._modbackup_running:
                return {"ok": True, "skipped": True, "reason": "已有备份任务在跑"}
            self._modbackup_running = True
        try:
            state = modbackup.status(self.config)
            if state.get("overlaps_library"):
                _note(f"WARN Mod 备份：备份目录与 Mod 库/中转目录重叠，已跳过（{state['dir']}）")
                return {"ok": False, "reason": "backup_dir_overlaps_library", **state}
            mods = self._mods()
            result = modbackup.backup_all(self.config, mods, log=_note)
            if result.get("created"):
                total_mb = sum(Path(p).stat().st_size for p in result["created"] if Path(p).is_file()) / 1048576
                _note(f"Mod 备份：新增 {len(result['created'])} 个 Mod 备份（{total_mb:.1f} MB）→ {result['dir']}")
            if result.get("failed"):
                _note(f"WARN Mod 备份：{len(result['failed'])} 个打包失败（见上）")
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
            return {"ok": False, "message": "当前环境没有 pywebview，请直接在输入框里填路径"}
        # 统一走原生 helper（原来这里自己实现了一套，与 choose_path 重复）
        native = self._native_file_dialog(True, "选择 Mod 备份目录")
        if native.get("cancelled"):
            return {"ok": False, "cancelled": True, "message": "已取消"}
        if not native.get("ok"):
            return native
        current = modbackup.backup_dir(self.config)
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
            return {"ok": False, "message": f"创建备份目录失败：{exc}"}
        return self.open_path_in_explorer(str(target))

    def set_component_addon(self, component: str, enabled: bool) -> dict[str, Any]:
        """单独启停 DLSS5 / 第一人称插件，并同步 XXMI 注入库。"""
        from ... import launcher

        # ⚠️ **白名单必须从 `launcher` 的真源派生**（2026-10-06）：
        #    这里原先是写死的 `("dlss5", "firstperson")`，加 `mfg` 时漏改 ⇒
        #    点「DLSS4 多帧生成」被"未知组件: mfg"直接拒掉，用户看到的是"开了没反应"。
        if component not in launcher.COMPONENT_ADDON_GLOBS:
            return {"ok": False, "message": f"未知组件: {component}"}
        # Lite 不含 ReShade：DLSS5 神经渲染与第一人称都是 ReShade addon ⇒ 直接拒，
        # 且**一个字都不改配置**（两版共用同一份 config.json）。
        if edition.is_lite() and component in {"dlss5", "firstperson"}:
            return {"ok": False, "message": "轻量版不含 ReShade 相关功能"}
        # ★★ **总闸最优先**（2026-10-09 用户定：「不是 dlss4 互斥，是**禁用**，直接不能点开
        #    开关那种」）：它开着时，任何依赖 ReShade 的开关都**直接拒、且不写配置**
        #    （前端会把开关弹回去）。刻意放在显卡判据**之前** —— 总闸优先级最高，
        #    免得用户在非 40 系机器上收到"显卡不支持"这种文不对题的理由。
        if enabled and bool(getattr(self.config, "reshade_disabled", False)):
            return {
                "ok": False,
                "rejected": "reshade_disabled",
                "message": ("「禁用所有 ReShade 注入」正开着 —— 它开着的时候，任何需要 "
                            "ReShade 的功能都打不开。\n\n"
                            "要开这个功能，先到启动页最上面把那个总闸关掉。"),
            }
        # **按显卡支持范围闸门**（用户 2026-10-01 要求「开启时检测机器，不是 50 系就默认关、
        # 开启时弹窗说明拒绝」；**2026-10-05 范围扩大**：原话「去掉所有对非 50 系的锁，
        # 换成对 a 卡和 10 系及以下和核显」）。判据的唯一实现仍是 `deviceinfo.dlss5_supported()`：
        # **NVIDIA + 型号名含 RTX（= 有 tensor core）⇒ RTX 20 系及以上都支持**。
        # 不支持的机器上它一帧都出不来（NGX 回 `0xBAD00001`），与其"开着但没用"，
        # 不如明确拒绝并说明原因；**拒绝时不写配置**，前端会把开关弹回去。
        if component == "dlss5" and enabled:
            from ... import deviceinfo

            try:
                supported, gpu, reason = deviceinfo.dlss5_supported()
            except Exception:  # noqa: BLE001 - 探测失败不拦人
                supported, gpu, reason = True, "", ""
            if not supported:
                launcher._append_log(self.config, f"DLSS5 启用被拒绝（显卡不支持）: {gpu} —— {reason}")
                return {
                    "ok": False,
                    "rejected": "dlss5_unsupported_gpu",
                    "gpu": gpu,
                    "message": (
                        f"这台机器的显卡是 {gpu}，{reason}\n\n"
                        "所以这个开关不给你开 —— 开了也是白开：进游戏后面板会一直显示"
                        "「成功NR帧 0」和 `最新NR NGX结果 0xBAD00001`。\n\n"
                        "DLSS5 神经渲染必须跑在 NVIDIA 自己的运行库上，而那需要 tensor core"
                        "（RTX 20 系及以上才有）—— 这是硬件层面的前提，不是配置问题，"
                        "也不用重装或改画质档位。"
                    ),
                }
        key = {"dlss5": "dlss5_addon_enabled",
               "firstperson": "firstperson_addon_enabled"}.get(component, "dlss5_addon_enabled")
        setattr(self.config, key, bool(enabled))
        self.config.save()
        result = launcher.set_component_addons(self.config, component, bool(enabled))
        # ★★ **必须把落盘后的配置回传给前端**（2026-10-06 用户反馈「开关关掉之后过一会
        #    又自己打开了」）：
        #    前端 `toggleSwitch()` 是"**乐观更新 + 后台刷新**"——它先按你的点击画面，
        #    再 `refreshState()+loadSettings()` 整份重灌。它判断"后端到底存了什么"的
        #    唯一依据就是返回值里的 `config`（`persisted = ... && sw.k in r.config`）。
        #    ⚠️ 这里以前**不回传** ⇒ 前端只能信自己记的值 ⇒ 后台刷新一旦读到的仍是旧值
        #    （写盘时序、或 `self.config` 那次"按 mtime 重新加载"），界面就被**弹回原样**
        #    —— 用户看到的就是"关了，过一会又开了"。
        #    `set_minimal_injection()` 一直是回传的（所以那个开关没这个毛病）；这里补齐。
        #    包含**互斥时一起被改掉的另一个键**：前端据此把它们一起显示对。
        result["config"] = {
            "dlss5_addon_enabled": bool(getattr(self.config, "dlss5_addon_enabled", True)),
            "firstperson_addon_enabled": bool(getattr(self.config, "firstperson_addon_enabled", True)),
        }
        # 两个都关 → 注入库里的底座会被移除；至少一个开 → 保持注入
        try:
            launcher.configure_dlss5_injection(self.config, enabled=True)
        except Exception as exc:  # noqa: BLE001
            result["warning"] = f"重写注入库失败: {exc}"
        # ⚠️ 日志名字要**逐组件写全**（2026-10-07 修）：原来是
        #    `'DLSS5' if component == 'dlss5' else '第一人称'` ⇒ **mfg（DLSS4）被打印成"第一人称"**，
        #    于是现场日志里"DLSS4 被启用"看起来像"第一人称被停用" ⇒ 排查时**误读了自己的日志**
        #    （实测：把"开 DLSS4 ⇒ 互斥关 DLSS5 ⇒ 又开 DLSS5 ⇒ 互斥关 DLSS4"这条链读成
        #      "第一人称被停用"）。三个组件的名字一律走这张表。
        _component_label = {
            "dlss5": "DLSS5 神经渲染",
            "firstperson": "第一人称",
        }.get(component, component)
        launcher._append_log(
            self.config,
            f"{_component_label} 插件{'启用' if enabled else '停用'}"
            f"（移动 {len(result.get('moved') or [])} 个文件）",
        )
        return result

    def set_minimal_injection(self, enabled: bool = True) -> dict[str, Any]:
        """启动页「**统一管理器**」开关的后端。

        用户 2026-10-06 定的语义（原话：「**那个开关就要叫统一管理器，不要讲那么多，
        默认开，如果这个不开，锁快捷键强制关，如果开锁快捷键，这个强制开**」）：
        它管「ReShade 底座 + 统一管理器面板」在不在游戏里；关掉时
        `launcher.apply_minimal_injection()` 会**顺带把「Mod 快捷键锁定」强制关掉**
        （没有面板就没有替代换装入口）。
        """
        from ... import launcher

        # Lite 不含 ReShade：统一管理器面板住在 ReShade 里 ⇒ 直接拒，不改配置。
        if edition.is_lite():
            return {"ok": False, "message": "轻量版不含 ReShade 相关功能"}
        # ★★ 总闸开着 ⇒ 这个也"点不开"（2026-10-09，与 `set_component_addon` 同一道闸门）
        if enabled and bool(getattr(self.config, "reshade_disabled", False)):
            return {
                "ok": False,
                "rejected": "reshade_disabled",
                "message": ("「禁用所有 ReShade 注入」正开着 —— 统一管理器用的是同一个 ReShade "
                            "底座，所以它同样打不开。\n\n要开它，先到启动页最上面把那个总闸关掉。"),
            }

        self.config.minimal_injection = bool(enabled)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"写配置失败: {exc}"}
        result = launcher.apply_minimal_injection(
            self.config, log=lambda message: launcher._append_log(self.config, message))
        # 注入库要跟着重写：统一管理器开着 ⇒ 底座一定列；关掉后按其它插件开关重算
        try:
            launcher.configure_dlss5_injection(self.config, enabled=True)
        except Exception as exc:  # noqa: BLE001
            result.setdefault("warnings", []).append(f"重写注入库失败: {exc}")
        launcher._append_log(
            self.config,
            f"统一管理器{'开启' if enabled else '关闭'}"
            f"（移动 {len(result.get('moved') or [])} 个面板文件）",
        )
        result["config"] = {
            "minimal_injection": bool(enabled),
            # 关掉统一管理器时锁键会被强制关 —— 前端要照后端落盘的结果回显
            "hotkey_takeover": bool(getattr(self.config, "hotkey_takeover", False)),
        }
        return result

    def set_reshade_disabled(self, enabled: bool = True) -> dict[str, Any]:
        """启动页最上面那道**总闸**：「禁用所有 ReShade 注入」。

        用户 2026-10-09 原话：「在注入开关最上边做一个和其他不一样一点、明显一点的，写禁用
        所有 reshade 注入，详情写明阻止所有 reshade 注入，会导致…（所有需要 reshade 的）
        不可用，但能大幅提升账号安全性（风险不为零）……这个开了之后**就像现在 dlss4 的那个
        一样阻止所有 reshade 注入**，要加一层保险，就算之前有 reshade 注入，也能清理出终末地」。

        **开**：
        1. 落盘 `reshade_disabled=True` ⇒ `reshade_base_wanted()` 直接返回 False：注入库里
           **不会再列任何 ReShade 底座**，面板 / addon 也不会被铺回去；
        2. **关掉四个依赖 ReShade 的开关**（DLSS5 / 第一人称 / 统一管理器）——
           总闸开着时它们本来就"点不开"了，留着"开着"只会让人以为还在生效；
        3. **保险**：把游戏目录里**已经存在**的 ReShade 痕迹与第三方注入搬出去
           （`game_clean.backup_and_clean`，只移动、写清单、可一键还原）——
           专门覆盖"以前装过、这次才想起来要禁"的场景。

        **关**：只落盘，**不会**自动把那些功能开回来（要不要开由用户自己决定）。
        """
        from ... import game_clean, launcher

        # Lite 不含 ReShade：这道总闸本身就是 ReShade 的东西（它还会写 4 个配置键）
        # ⇒ 直接拒，什么都不改。
        if edition.is_lite():
            return {"ok": False, "message": "轻量版不含 ReShade 相关功能"}
        enabled = bool(enabled)
        closed: list[str] = []
        warnings: list[str] = []
        if enabled:
            # ② 三个依赖 ReShade 的开关一律关掉（在"真正执行动作的这一层"做，不只改配置）
            # （2026-11-29：原来这里要先记下锁键状态，因为 `apply_minimal_injection()` 会顺手
            #  把它关掉；现在锁键与 ReShade 解绑、不再被那次调用影响，故删掉。
            for key, label, closer in (
                ("dlss5_addon_enabled", "DLSS5 神经渲染",
                 lambda: launcher.set_component_addons(self.config, "dlss5", False)),
                ("firstperson_addon_enabled", "第一人称视角",
                 lambda: launcher.set_component_addons(self.config, "firstperson", False)),
                ("minimal_injection", "统一管理器",
                 lambda: launcher.apply_minimal_injection(
                     self.config, log=lambda m: launcher._append_log(self.config, m))),
            ):
                if not bool(getattr(self.config, key, False)):
                    continue
                setattr(self.config, key, False)
                try:
                    closer()
                except Exception as exc:  # noqa: BLE001
                    warnings.append(f"关闭「{label}」时出错: {exc}")
                closed.append(label)
            # ★ 2026-11-29：**不再关「Mod 快捷键锁定」**。用户要求「全量中 reshade 不应该在组织
            #   统一管理器和 mod 锁定」—— 锁键的替代入口是外部覆盖层面板，与 ReShade 无关，
            #   总闸没有理由碰它（关掉它会让用户手按失效、面板却只是"没开 ReShade"而已）。
        self.config.reshade_disabled = enabled
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"写配置失败: {exc}"}

        # 注入库跟着重写：底座不再列（关掉总闸时按其它开关重算）
        try:
            launcher.configure_dlss5_injection(self.config, enabled=True)
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"重写注入库失败: {exc}")

        result: dict[str, Any] = {"ok": True, "closed": closed, "moved": [], "backup_dir": ""}
        if enabled:
            # ③ 保险：把游戏目录里已有的 ReShade 痕迹 / 第三方注入清出去（只移动、可还原）
            try:
                cleaned = game_clean.backup_and_clean(
                    self.config, log=lambda m: launcher._append_log(self.config, m))
                result["moved"] = cleaned.get("moved") or []
                result["backup_dir"] = cleaned.get("backup_dir") or ""
            except Exception as exc:  # noqa: BLE001 —— 清理失败不该让这个开关本身失败
                warnings.append(f"清理游戏目录注入失败: {exc}")
        if warnings:
            result["warnings"] = warnings
        launcher._append_log(
            self.config,
            f"「禁用所有 ReShade 注入」{'开启' if enabled else '关闭'}"
            + (f"（已关闭 {'、'.join(closed)}；清理 {len(result['moved'])} 项）" if closed else ""),
        )
        # 前端要照后端落盘的结果回显（这几个键都可能被这次操作改掉）
        result["config"] = {
            "reshade_disabled": enabled,
            "dlss5_addon_enabled": bool(getattr(self.config, "dlss5_addon_enabled", False)),
            "firstperson_addon_enabled": bool(getattr(self.config, "firstperson_addon_enabled", False)),
            "minimal_injection": bool(getattr(self.config, "minimal_injection", False)),
            "hotkey_takeover": bool(getattr(self.config, "hotkey_takeover", False)),
        }
        return result

    def set_panel_enabled(self, enabled: bool = True) -> dict[str, Any]:
        """启动页「统一面板」开关的后端（2026-11-29，**两版都有，与 ReShade 无关**）。

        面板是外部覆盖层窗口，窗口在管理器启动时创建 ⇒ 这里只能改配置，
        要**重启管理器**才真正生效，返回值里如实带上 `restart_required`。
        """
        self.config.panel_enabled = bool(enabled)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"写配置失败: {exc}"}
        launcher._append_log(
            self.config,
            f"统一面板开关{'开启' if enabled else '关闭'}（重启管理器后生效）",
        )
        # 用 ok=False + config 的组合：前端据此"保持开关状态不动 + 弹窗说明"，
        # 而不是把开关弹回去（配置确实已经落盘，回滚反而骗人）。
        return {
            "ok": False,
            "config": {"panel_enabled": bool(enabled)},
            "enabled": bool(enabled),
            "restart_required": True,
            "message": (
                "已保存：面板窗口在管理器启动时创建 —— 重启管理器后才会出现/消失。\n\n"
                "重启后：游戏里按热键呼出统一面板。"
                if enabled
                else "已保存：面板窗口在管理器启动时创建 —— 重启管理器后不再创建游戏内面板。"
            ),
        }

    def set_hotkey_takeover(self, enabled: bool) -> dict[str, Any]:
        """启动页「Mod 快捷键锁定」的后端（2026-11-29 起**与 ReShade 解绑**）。

        锁键做的事没变：把 staging 里每个 Mod 的 [Key*] 改写成内部键，避免多个 Mod
        抢同一个真实键。变的是它的前提 —— 替代入口不再是铺在 ReShade 里的 addon，
        而是**统一面板**（外部覆盖层，两版都有）。所以这里：
          * 不再要求 ReShade 底座可用；
          * 不再往 ReShade 目录里写 addon / actions.tsv / 字体；
          * 不再被「禁用所有 ReShade 注入」总闸拦住（锁键与 ReShade 无关）。
        """
        from ... import launcher

        self.config.hotkey_takeover = bool(enabled)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"写配置失败: {exc}"}

        # 锁键能不能真的生效，只取决于两件事：面板可用（替代入口）+ 锁键动作没被模块开关停用。
        panel_ok = launcher.panel_available(self.config)
        lock_possible = bool(panel_ok and core.HOTKEY_LOCK_ENABLED)

        running = False
        try:
            running = bool(self.game_running().get("running"))
        except Exception:  # noqa: BLE001
            running = False

        reprepared = False
        if not running:
            # 锁键写在 staging 副本上 ⇒ 必须重铺一次才会落到下次启动使用的文件里。
            # 只重铺、不跑 prepare_launch（那会展开 100MB 资产，见 hot_reload 的教训）。
            reprepared = True
            self._run_background(self._reprepare_in_background)

        launcher._append_log(
            self.config,
            f"Mod 快捷键锁定{'开启' if enabled else '关闭'}"
            f"（锁键{'会' if lock_possible else '不会'}生效；统一面板{'可用' if panel_ok else '不可用'}）",
        )

        if not enabled:
            message = "已关闭：Mod 自带按键照常生效"
        elif not panel_ok:
            message = (
                "已记录，但统一面板当前不可用（面板开关关着 / 载体为 off / 产物缺失）—— "
                "这时不会锁键，Mod 自带按键继续有效"
            )
        elif not core.HOTKEY_LOCK_ENABLED:
            message = "已记录，但锁键动作已在 core.HOTKEY_LOCK_ENABLED 里停用"
        elif running:
            message = "已打开：退出游戏后点「一键启动」才会把锁键写进 staging"
        else:
            message = "已打开：正在后台重铺 Mod（几秒），下次进游戏生效；操作改到统一面板"

        return {
            "ok": True,
            "config": {"hotkey_takeover": bool(enabled)},
            "enabled": bool(enabled),
            "possible": panel_ok,
            "ready": lock_possible,
            "reason": "" if panel_ok else "统一面板不可用",
            "panel": {
                "backend": str(getattr(self.config, "panel_backend", "overlay") or "overlay"),
                "enabled": bool(getattr(self.config, "panel_enabled", True)),
                "available": panel_ok,
            },
            "warnings": [],
            "reprepared": reprepared,
            "game_running": running,
            "message": message,
        }

    def choose_path(self, directory: bool = False, title: str = "选择路径",
                    file_types: tuple = ()) -> dict[str, Any]:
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
        native = self._native_file_dialog(directory, title, file_types)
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
                    "message": ("这个版本里没有可用的文件选择框。"
                                "请直接把路径粘贴到输入框里，或者用「设置」页的"
                                "「打开文件夹」按钮找到目录后复制路径。")}
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            if directory:
                selected = filedialog.askdirectory(title=title)
            else:
                selected = filedialog.askopenfilename(title=title)
            root.destroy()
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"选择路径失败：{exc}")
            return {"ok": False, "message": f"打开选择框失败：{exc}"}
        if not selected:
            return {"ok": False, "message": "cancelled"}
        return {"ok": True, "path": selected}

    def choose_background_image(self) -> dict[str, Any]:
        """界面背景图：系统文件框选一张图片，存进配置（留空 = 不显示）。"""
        picked = self.choose_path(
            directory=False,
            title="选择界面背景图片",
            file_types=("图片 (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.gif)",),
        )
        if not picked.get("ok"):
            return picked
        path = Path(str(picked.get("path") or ""))
        allowed = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
        if path.suffix.lower() not in allowed:
            return {"ok": False, "message": f"不是支持的图片格式：{path.suffix or '（无扩展名）'}"}
        if not path.is_file():
            return {"ok": False, "message": f"找不到这个文件：{path}"}
        self.config.ui_background_image = self.config.store_path(path)
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"写配置失败：{exc}"}
        launcher._append_log(self.config, f"界面背景图：{path}")
        return {"ok": True, "path": str(path), "stored": self.config.ui_background_image}

    def clear_background_image(self) -> dict[str, Any]:
        """清除界面背景图（恢复成纯色底）。"""
        self.config.ui_background_image = ""
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"写配置失败：{exc}"}
        launcher._append_log(self.config, "界面背景图：已清除")
        return {"ok": True}

    def clear_run_logs(self) -> dict[str, Any]:
        """「立即清理运行日志」：按保留天数清理一次（忽略自动清理开关）。"""
        from ... import diagnostics

        result = diagnostics.auto_clear_logs(self.config, force=True)
        removed = result.get("removed") or []
        result["message"] = (
            f"已清理 {len(removed)} 个超过 {result.get('kept_days')} 天的日志"
            if removed else "没有需要清理的旧日志"
        )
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
        """改下载设置。`mirror` 传 `None` = 不改（空字符串是**有效值**，代表"自动"）。

        ⚠️ `mirror` 不能像 policy/line_mode 那样写成"空就跳过"：镜像源里 `""` 本身就是
        「自动」，用"空就跳过"会让用户**永远切不回自动**（选了某条镜像之后卡在那儿）。
        """
        from ... import fastnet

        if policy:
            fastnet.set_policy(policy)
            self.config.download_boost = fastnet.get_policy()
        if line_mode:
            fastnet.set_line_mode(line_mode)
            self.config.download_line = fastnet.get_line_mode()
        if mirror is not None:
            fastnet.set_mirror(mirror)
            self.config.download_mirror = fastnet.get_mirror()
        try:
            self.config.save()
        except OSError:
            pass
        launcher._append_log(
            self.config,
            f"下载设置: 加速={fastnet.get_policy()} 线路={fastnet.get_line_mode()}"
            f" 镜像源={fastnet.get_mirror() or '自动'}",
        )
        return self.get_download_settings()

    def set_download_mirror(self, name: str = "") -> dict[str, Any]:
        """界面单选「GitHub 镜像源」：直接落配置并立即生效（不用重启）。"""
        return self.set_download_settings(mirror=str(name or ""))

    def clear_download_lines(self) -> dict[str, Any]:
        from ... import fastnet

        fastnet.clear_line_cache()
        launcher._append_log(self.config, "已清除下载线路记录")
        return self.get_download_settings()
