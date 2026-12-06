# SPDX-License-Identifier: AGPL-3.0-only
"""子插件状态与装卸（DLSS5 / 乳摇 / Poser / 组件更新）。"""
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


class PluginsMixin:
    """子插件状态与装卸（DLSS5 / 乳摇 / Poser / 组件更新）。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def component_addon_status(self) -> dict[str, Any]:
        """两个插件（DLSS5 / 第一人称）的 addon 启停状态。"""
        from ... import launcher

        return {
            "status": launcher.component_addon_status(self.config),
            "config": {
                "dlss5_addon_enabled": bool(getattr(self.config, "dlss5_addon_enabled", True)),
                "firstperson_addon_enabled": bool(getattr(self.config, "firstperson_addon_enabled", True)),
            },
        }

    def download_reshade(self, version: str = reshade.DEFAULT_VERSION) -> dict[str, Any]:
        # Lite 不含 ReShade：连下载都不做（本版本没有这个能力，也不写配置）。
        if edition.is_lite():
            return {"ok": False, "message": "轻量版不含 ReShade 相关功能"}
        result = reshade.download_reshade(self.config.reshade_runtime_path, version)
        if not self.config.reshade_dll:
            self.config.reshade_dll = self.config.store_path(result["dll"])
            self.config.save()
        return result

    def dlss5_status(self) -> dict[str, Any]:
        """当前 XXMI 注入库状态：是否已开、内容是什么、底座文件在不在。"""
        return launcher.dlss5_injection_status(self.config)

    def set_dlss5_injection(self, enabled: bool = True) -> dict[str, Any]:
        """快捷切换：开=注入 d3d12.dll（DLSS5+第一人称+Mod），关=只跑服装 Mod。"""
        launcher._append_log(self.config, f"set_dlss5_injection(enabled={enabled}) requested from UI")
        try:
            return launcher.configure_dlss5_injection(self.config, enabled=bool(enabled))
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"注入库开关失败: {exc}")
            raise

    # ------------------------------------------------------------------
    # 乳摇插件（SecondaryMotion，第三方工具，本程序只做集成与启动）
    # ------------------------------------------------------------------

    def secondary_motion_status(self) -> dict[str, Any]:
        from ... import secondary_motion

        return secondary_motion.status(self.config)

    def secondary_motion_install(self) -> dict[str, Any]:
        from ... import secondary_motion

        launcher._append_log(self.config, "补齐乳摇注入 requested from UI")
        result = secondary_motion.ensure_injection(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )
        return self._persist_injection_switch("secondary_motion_injection", True, result)

    def secondary_motion_uninstall(self) -> dict[str, Any]:
        from ... import secondary_motion

        launcher._append_log(self.config, "卸载乳摇注入 requested from UI")
        result = secondary_motion.remove_injection(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )
        return self._persist_injection_switch("secondary_motion_injection", False, result)

    def jiggle_efmi_status(self) -> dict[str, Any]:
        from ... import efmi_jiggle

        return efmi_jiggle.status(self.config)

    def jiggle_update(self) -> dict[str, Any]:
        """把 EndfieldJiggle 更新到上游最新版（装进 Mod 库）。

        入口：辅助 Mod 卡片「⋯ → 更新到最新版」。先比一遍上游最新版本与本地版本，
        已经是最新就**一个字节都不下**；要更新时才走 `install_to_library(force=True)`。
        """
        from ... import efmi_jiggle

        launcher._append_log(self.config, "更新 EndfieldJiggle requested from UI")
        current = efmi_jiggle.installed_version(self.config)
        try:
            from ... import github

            release = github.releases_latest(efmi_jiggle.REPO)
            picked = efmi_jiggle.pick_asset(release)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"查上游 Release 失败: {exc}"}
        if picked is None:
            return {"ok": False,
                    "message": f"上游 {efmi_jiggle.REPO} 的 Release 里没有可用的纯 Mod 包"}
        latest, _asset = picked
        try:
            from ...version import parse_version

            up_to_date = bool(current) and parse_version(latest) <= parse_version(current)
        except Exception:  # noqa: BLE001
            up_to_date = False
        if up_to_date:
            return {"ok": True, "changed": False, "version": current,
                    "message": f"EndfieldJiggle 已是最新（v{current}）"}
        result = efmi_jiggle.install_to_library(
            self.config, force=True,
            log=lambda message: launcher._append_log(self.config, message),
        )
        result.setdefault("latest", latest)
        self._invalidate_mods()
        return result

    def open_jiggle_efmi_upstream(self) -> dict[str, Any]:
        """设置页入口：打开上游仓库（安装说明 / 兼容范围 / 诊断提示词都在那边）。"""
        from ... import efmi_jiggle

        return efmi_jiggle.open_upstream()

    # ------------------------------------------------------------------
    # Endfield Poser（摆姿 / MMD 播放插件，第三方工具，本程序只做集成）
    #   上游 AGPL-3.0：我们只下载它的官方安装包并调用它自己的安装向导，
    #   不随包分发其二进制；摆姿与播放仍然用它自己的面板 / 摆姿页。
    # ------------------------------------------------------------------

    def poser_status(self) -> dict[str, Any]:
        from ... import poser

        return poser.status(self.config)

    def poser_install(self) -> dict[str, Any]:
        """装/修：安装包不在位才去取，然后在位就交给它自己的向导补游戏目录里的文件。

        ⚠️ **2026-10-03 第二次修（用户：「mmd 的 Mod 的开关关了之后再点就打不开了」）**：

        * 第一次修的是"开关守卫拦住显式指令" —— `runtime_deps.ensure_poser` 有一道
          「开关关着就跳过」的守卫（那是给**一键启动**用的，免得用户关掉后下次启动又装回来），
          而用户**亲手点**开关打开时也被它拦住，只回一句「用户已关闭「摆姿 / MMD 播放」开关」。
        * 但当时改成了无条件 `force=True`，**副作用是每点一次"开"都要重新下载整个安装包**
          （`ensure_poser` 的 `up_to_date` 短路带 `not force`）—— 网络一慢/一断，开关就还是
          "打不开"，而用户其实**本地早就装好了**。

        所以正确的语义是分开的：
          * **本地安装包已在位** ⇒ 一个字节都不下，直接进 `ensure_injection`（它会自己按
            `_payload_present` 判断、缺文件才跑上游向导）；
          * **本地没有** ⇒ 才去下载，这时必须 `force=True` 绕开开关守卫（用户是显式点击）。
        "要不要**更新**到最新版"是依赖页那个入口的事（那里才是 force 全量检查）。
        """
        from ... import poser

        launcher._append_log(self.config, "安装/修复 Endfield Poser requested from UI")
        log = lambda message: launcher._append_log(self.config, message)  # noqa: E731
        pack: dict[str, Any] | None = None
        if not poser.status(self.config, include_web=False).get("pack_ready"):
            pack = poser.ensure_pack(self.config, log=log, force=True)
        else:
            launcher._append_log(self.config, "Poser 安装包已在位 → 不下载，直接补游戏目录里的文件")
        if pack is not None and not pack.get("ok") and not pack.get("status"):
            return pack            # 本地没有、下载也失败 ⇒ 如实报错，别再往下走
        result = poser.ensure_injection(self.config, log=log)
        if pack is not None:
            result["pack"] = pack
        return result

    def poser_uninstall(self) -> dict[str, Any]:
        from ... import poser

        launcher._append_log(self.config, "卸载 Endfield Poser requested from UI")
        return poser.remove_injection(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )

    def set_poser_enabled(self, enabled: bool = True) -> dict[str, Any]:
        """开关落地：重命名 `plugin\\poser.dll`（可逆、不动 proxy、不动其它插件）。

        ⚠️ 用户 2026-10-03：「这两个按钮关不掉」—— 与乳摇同一根因：动作做了但
        `poser_injection` 没写，前端 `loadSettings()` 一重灌就弹回「已开启」。
        统一走 `_persist_injection_switch` 落配置。
        """
        from ... import poser

        launcher._append_log(self.config, f"Endfield Poser 开关 → {bool(enabled)} requested from UI")
        result = poser.set_enabled(
            self.config, bool(enabled), log=lambda message: launcher._append_log(self.config, message)
        )
        return self._persist_injection_switch("poser_injection", bool(enabled), result)

    def open_poser_web_ui(self) -> dict[str, Any]:
        """打开它自带的摆姿页（http://127.0.0.1:18923）——只读状态，不代它下写操作。"""
        from ... import poser

        launcher._append_log(self.config, "打开 Poser 摆姿页 requested from UI")
        return poser.open_web_ui(self.config)

    def poser_log_tail(self, lines: int = 40) -> dict[str, Any]:
        """给界面的「打开 Poser 日志」用：读游戏目录里的 plugin\\poser_log.txt。"""
        from ... import poser

        game = poser.game_dir(self.config)
        if game is None:
            return {"ok": False, "message": "未定位到游戏目录", "lines": [], "path": ""}
        path = game / "plugin" / poser.LOG_NAME
        if not path.is_file():
            # 「功能还没用过」不是错误（用户 2026-11-29：「有些功能没用过，只提示」）：
            # 返回 ok=True + missing=True，前端按普通提示展示 —— 以前这里回 ok=False，
            # 设置页的 run() 每次都弹一条**红色** toast，连点几次就把界面糊满一屏。
            return {"ok": True, "missing": True,
                    "message": "还没有 Poser 日志（进过一次游戏才会有）",
                    "lines": [], "path": str(path)}
        try:
            content = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError as exc:
            return {"ok": False, "message": f"读取失败: {exc}", "lines": [], "path": str(path)}
        return {"ok": True, "path": str(path), "lines": content[-max(1, int(lines)):], "message": ""}

    # ------------------------------------------------------------------
    # Mod 移出库（删除 ≠ 真删：只移到 runtime\backups\mod-trash，可手动找回）
    #   2026-11-27：原先的「损坏 Mod 修复（ps-t+1）/ 回滚」已按用户要求完全移除。
    # ------------------------------------------------------------------

    def _component_rows(self, report: dict[str, Any]) -> list[dict[str, Any]]:
        """把 `updates.check_updates()` 的分段结果压成一张**列表**（前端直接渲染）。

        ⚠️ 2026-10-18 补（接 RabbitFX 时发现）：接口一直返回分段 dict
        （`reshade` / `secondary_motion` / `poser` / `jiggle_efmi` / `builtin` / `rabbitfx`），
        而设置页与依赖页都在找 `r.components` —— 找不到就当成"没有可检查的组件"
        ⇒ 用户点「检查组件更新」**什么都看不到**。接进来的组件等于白接。
        """
        rows: list[dict[str, Any]] = []

        def _row(key: str, row: dict[str, Any], default: str = "") -> dict[str, Any]:
            return {
                "key": key,
                "display": str(row.get("display") or default or key),
                "current": str(row.get("current") or ""),
                "latest": str(row.get("latest") or ""),
                "update_available": bool(row.get("update_available")),
                "installed": bool(row.get("installed") or row.get("current")),
            }

        for key, label in self._COMPONENT_DISPLAY.items():
            row = report.get(key)
            if isinstance(row, dict):
                rows.append(_row(key, row, label))
        builtin = report.get("builtin")
        if isinstance(builtin, dict):
            for key, row in builtin.items():
                if isinstance(row, dict):
                    # ⚠️ 2026-11-28：这里原来写的是 `label=str(key)`，而 `_row` 的第三个形参叫
                    #   `default` ⇒ 只要有内置组件段就必抛 TypeError，依赖页「检查状态（不下载）」
                    #   每次都弹 `_row() got an unexpected keyword argument 'label'`（用户实测报障）。
                    rows.append(_row(key, row, str(key)))
        return rows

    def check_component_updates(self) -> dict[str, Any]:
        from ... import updates

        launcher._append_log(self.config, "检查组件更新 requested from UI")
        report = updates.check_updates(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )
        # DLSS5 组件（ReShade 底座 / DLSS5-Feeder / iMMERSE）也一并检查
        try:
            report["dlss5"] = dlss5_fetcher.check_updates(
                self.config, log=lambda message: launcher._append_log(self.config, message)
            )
        except Exception as exc:  # noqa: BLE001
            report.setdefault("errors", []).append(f"DLSS5 组件检查失败: {exc}")
        # 同时给一份**列表**（前端"检查组件更新"/"检查状态"都按 `components` 渲染）
        report["components"] = self._component_rows(report)
        return report

    def _sync_firstperson_ini_after_install(self) -> dict[str, Any]:
        """组件装完后**立刻**把第一人称的设置写进"生效那份" ReShade.ini。

        用户 2026-10-04 原话：「这个要加进一键下载流程里，**每次下载第一人称 mod 时都要改**」。

        为什么不能只靠一键启动：依赖页点「一键安装/更新全部组件」之后，用户完全可能
        **直接进游戏**（不走一键启动）—— 而那时生效那份（`runtime\\reshade\\ReShade.ini`，
        由 `RESHADE_BASE_PATH_OVERRIDE` 决定）里还可能是插件写的出厂值
        （`Language=0` 英文、`Font=` 空 ⇒ 中文画方块），第一人称就成了英文。
        下载/安装完组件就写一次，等于"装好即中文"。

        幂等：只补差异（缺段补段、缺键补键），改前留 `.bak-before-enhancer-sync`，
        已设过的非空字体不会被覆盖。
        """
        try:
            result = launcher.sync_effective_reshade_ini(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001 —— 写 ini 失败不该让"安装成功"变成失败
            launcher._append_log(self.config, f"WARN 第一人称设置同步失败（忽略）: {exc}")
            return {}
        if result.get("enhancer") or result.get("style") or result.get("created"):
            launcher._append_log(
                self.config,
                f"第一人称设置已随组件安装写入生效那份 ReShade.ini"
                f"（第一人称 {result.get('enhancer', 0)} 项、字体 {result.get('style', 0)} 项）",
            )
        return result

    def install_dlss5_component(self, key: str, force: bool = False) -> dict[str, Any]:
        """单项安装/更新一个 DLSS5 组件（依赖页与更新页共用）。"""
        launcher._append_log(self.config, f"安装 DLSS5 组件 {key} requested from UI")
        try:
            result = dlss5_fetcher.install(
                self.config, key,
                log=lambda message: launcher._append_log(self.config, message),
                force=force,
            )
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"安装 {key} 失败: {exc}")
            return {"ok": False, "changed": False, "key": key, "message": str(exc)}
        launcher._append_log(self.config, f"安装 {key}: {result.get('message', '')}")
        # 「每次下载第一人称 mod 时都要改」（用户 2026-10-04）：装完立刻把
        # `[endfield-enhancer]`（中文 + 与 EFMI 共存必需项）写进**生效那份** ini，
        # 这样不点一键启动、直接进游戏也是中文。幂等，且失败不影响安装结果。
        self._sync_firstperson_ini_after_install()
        return result

    def install_all_new_components(self) -> list[dict[str, Any]]:
        """把"不随包分发"的在线组件一次装齐（缺什么装什么）。"""
        launcher._append_log(self.config, "一键安装全部在线组件 requested from UI")
        results = dlss5_fetcher.ensure_all(
            self.config,
            log=lambda message: launcher._append_log(self.config, message),
            only_missing=False,
        )
        if self.config.use_builtin_runtime:
            try:
                for item in runtime_deps.ensure_all(self.config):
                    results.append({"key": item.key, "status": item.status, "message": item.message})
            except Exception as exc:  # noqa: BLE001
                results.append({"key": "builtin", "status": "失败", "message": str(exc)})
        self._sync_firstperson_ini_after_install()
        return results

    def update_component(self, name: str, url: str = "") -> dict[str, Any]:
        from ... import updates

        launcher._append_log(self.config, f"更新组件 {name} requested from UI")
        try:
            if name == "reshade":
                # 走 dlss5_fetcher（纯标准库解包，不再依赖系统 7z.exe；
                # 旧的 updates.update_reshade_base 在没有 7z 的机器上直接失败）
                result = dlss5_fetcher.install(
                    self.config, "reshade_base",
                    log=lambda message: launcher._append_log(self.config, message),
                )
                return {
                    "ok": bool(result.get("ok")),
                    "version": result.get("version", ""),
                    "message": result.get("message", ""),
                    "note": result.get("note", ""),
                    "changed": bool(result.get("changed")),
                }
            if name == "secondary_motion":
                return updates.update_secondary_motion(
                    self.config, url=url, log=lambda message: launcher._append_log(self.config, message)
                )
            if name == "jiggle_efmi":
                # EndfieldJiggle：只下纯 Mod 包并铺进 EFMI 的 Mods（不碰游戏目录）
                return updates.update_jiggle_efmi(
                    self.config, url=url, log=lambda message: launcher._append_log(self.config, message)
                )
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"更新 {name} 失败: {exc}")
            return {"ok": False, "message": str(exc)}
        return {"ok": False, "message": f"未知组件: {name}"}
