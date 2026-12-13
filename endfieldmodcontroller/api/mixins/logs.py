# SPDX-License-Identifier: AGPL-3.0-only
"""日志页与诊断包。"""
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

from ...usecases.session import diagnostics_ui as uc_diag


class LogsMixin:
    """日志页与诊断包。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def log_frontend_error(self, message: str) -> dict[str, Any]:
        """接收前端 JS 错误，写进控制器日志（前端崩了也能在后端看到原因）。

        正文里带"最近调过哪几个接口"（判据与截断在用例层），否则只看到一句
        "undefined is not a function"，根本不知道用户点的是哪个按钮。
        """
        from ... import diagnostics

        recent = list(getattr(self, "_recent_calls", []) or [])
        diagnostics.log_event(
            self.config, uc_diag.frontend_error_text(message, recent), category="ui")
        return {"ok": True}

    def open_logs_dir(self) -> dict[str, Any]:
        from ... import diagnostics

        return diagnostics.open_path(self.config, self.config.runtime_path / "logs")

    def _addon_log_candidates(self) -> list[str]:
        """两份 addon 日志的位置（loader 目录 / 游戏目录；loader 装在游戏目录里时两者相同）。"""
        candidates: list[str] = []
        loader = self.config.migoto_loader_path
        if loader is not None:
            candidates.append(str(Path(loader).parent / "endfieldmodcontroller.addon.log"))
        game_dir = reshade_integration.detect_game_dir(self.config)
        if game_dir is not None:
            candidates.append(str(game_dir / "endfieldmodcontroller.addon.log"))
        return candidates

    def read_launch_log(self, tail: int = 300) -> dict[str, Any]:
        """日志页：把 launch.log 与两份 addon 日志并成一条时间线（顺序与去重在用例层）。

        为什么要并：addon 那侧记的是"游戏里 ReShade 加了什么"，
        launch.log 记的是"管理器做了什么"，排查时缺一半就看不出因果。
        """
        blocks: list[tuple[str, bool, list[str]]] = []
        for label, is_primary in uc_diag.log_sources(
                str(self.config.runtime_path / "launch.log"), self._addon_log_candidates()):
            try:
                content = Path(label).read_text(
                    encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            blocks.append((label, is_primary, content))
        return {"ok": True, "text": uc_diag.log_timeline(blocks, uc_diag.tail_count(tail))}

    def clear_launch_log(self) -> dict[str, Any]:
        """清空日志：launch.log 走 diagnostics.clear_logs，额外那几份按用例层给的清单删。"""
        removed = diagnostics.clear_logs(self.config)
        for target in uc_diag.clear_extra_targets(self._addon_log_candidates()):
            try:
                Path(target).unlink()
                removed.append(target)
            except OSError:
                continue
        return {"ok": True, "removed": removed}

    def read_diagnostic_log(self, tail: int = 800) -> dict[str, Any]:
        return {"ok": True, "text": diagnostics.read_diagnostic_log(self.config, tail)}

    def export_diagnostics(self) -> dict[str, Any]:
        """导出诊断包（失败给**中文短句 + 下一步**；异常只进诊断日志，不丢给前端）。

        ⚠️ 界面「失败」的原因有两种，必须分开（2026-12-13 反馈「诊断包没生成」）：
          * 真出错 —— 异常写进诊断日志，回一句"导出失败 + 重试"；
          * 界面自己退出了 —— `pywebview` 只认**最后注册的那个窗口**的关闭事件，
            用户关掉管理器（或游戏解散时管理器跟着走），打包照样跑完、日志里也有
            「诊断包已导出」，但弹窗永远弹不出来，用户看到的就是"没生成"。
            这时界面已经没了，退回提示没有意义 ⇒ 把包**原地放到 logs 目录**（用户点
            「打开日志目录」就能看到），并写进 launch.log。
        """
        try:
            path = diagnostics.create_diagnostic_bundle(
                self.config, game_dir=reshade_integration.detect_game_dir(self.config))
            launcher._append_log(self.config, f"诊断包已导出: {path}")
            if uc_diag.ui_gone(self._ui_seen_at, time.monotonic()):
                launcher._append_log(
                    self.config,
                    f"诊断包已导出但界面已经关闭，弹窗没法提示 —— 包在 {path}（日志目录里也有同名一份）")
                return uc_diag.export_orphan_result(path)
            return uc_diag.export_ok_result(path)
        except Exception as exc:  # noqa: BLE001
            diagnostics.log_exception(self.config, "导出诊断包失败", exc, category="diag")
            return uc_diag.export_failed_result()

    def clear_all_logs(self) -> dict[str, Any]:
        removed = diagnostics.clear_logs(self.config)
        return {"ok": True, "removed": removed}

    # ------------------------------------------------------------------
    # launch
    # ------------------------------------------------------------------
