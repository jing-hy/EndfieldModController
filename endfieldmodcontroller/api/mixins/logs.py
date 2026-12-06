# SPDX-License-Identifier: AGPL-3.0-only
"""日志与诊断包。"""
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


class LogsMixin:
    """日志与诊断包。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def log_frontend_error(self, message: str) -> dict[str, Any]:
        """接收前端 JS 错误，写进控制器日志（前端崩了也能在后端看到原因）。"""
        from ... import diagnostics

        recent = list(getattr(self, "_recent_calls", []) or [])
        context = f"（最近调用：{' → '.join(recent[-4:])}）" if recent else ""
        diagnostics.log_event(self.config, f"前端错误: {message}{context}"[:2000], category="ui")
        return {"ok": True}

    def open_logs_dir(self) -> dict[str, Any]:
        from ... import diagnostics

        return diagnostics.open_path(self.config, self.config.runtime_path / "logs")

    def read_launch_log(self, tail: int = 300) -> dict[str, Any]:
        paths = [self.config.runtime_path / "launch.log"]
        loader = self.config.migoto_loader_path
        if loader is not None:
            paths.append(Path(loader).parent / "endfieldmodcontroller.addon.log")
        game_dir = reshade_integration.detect_game_dir(self.config)
        if game_dir is not None:
            paths.append(game_dir / "endfieldmodcontroller.addon.log")
        lines: list[str] = []
        for path in paths:
            if not path.is_file():
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            if path.name != "launch.log":
                lines.append(f"===== {path} =====")
            lines.extend(content)
        # tail 直接来自前端：传 None/字符串会让 int() 抛异常、日志页整个打不开。
        try:
            count = max(1, min(int(tail or 300), 5000))
        except (TypeError, ValueError):
            count = 300
        return {"ok": True, "text": "\n".join(lines[-count:])}

    def clear_launch_log(self) -> dict[str, Any]:
        removed = diagnostics.clear_logs(self.config)
        loader = self.config.migoto_loader_path
        if loader is not None:
            addon_log = Path(loader).parent / "endfieldmodcontroller.addon.log"
            try:
                if addon_log.is_file():
                    addon_log.unlink()
                    removed.append(str(addon_log))
            except OSError:
                pass
        game_dir = reshade_integration.detect_game_dir(self.config)
        if game_dir is not None:
            addon_log = game_dir / "endfieldmodcontroller.addon.log"
            try:
                if addon_log.is_file():
                    addon_log.unlink()
                    removed.append(str(addon_log))
            except OSError:
                pass
        return {"ok": True, "removed": removed}

    def read_diagnostic_log(self, tail: int = 800) -> dict[str, Any]:
        return {"ok": True, "text": diagnostics.read_diagnostic_log(self.config, tail)}

    def export_diagnostics(self) -> dict[str, Any]:
        try:
            path = diagnostics.create_diagnostic_bundle(self.config, game_dir=reshade_integration.detect_game_dir(self.config))
            launcher._append_log(self.config, f"诊断包已导出: {path}")
            return {"ok": True, "path": str(path)}
        except Exception as exc:  # noqa: BLE001
            diagnostics.log_exception(self.config, "导出诊断包失败", exc, category="diag")
            return {"ok": False, "message": str(exc)}

    def clear_all_logs(self) -> dict[str, Any]:
        removed = diagnostics.clear_logs(self.config)
        return {"ok": True, "removed": removed}

    # ------------------------------------------------------------------
    # launch
    # ------------------------------------------------------------------
