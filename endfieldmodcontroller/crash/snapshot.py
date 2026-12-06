# SPDX-License-Identifier: AGPL-3.0-only
"""注入快照：游戏目录 dll、XXMI 注入库、乳摇状态，以及最近的注入记录。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from typing import Any, Callable
from ..config import AppConfig



# ---------------------------------------------------------------------------
# 现场快照
# ---------------------------------------------------------------------------
def injection_snapshot(config: AppConfig) -> dict[str, Any]:
    """当前注入物快照（游戏目录 dll、XXMI 注入库、乳摇状态）。"""
    from .. import launcher, reshade_integration, secondary_motion

    snap: dict[str, Any] = {"game_dir": None, "files": {}, "extra_libraries": "", "sbm": {}}
    game_dir = reshade_integration.detect_game_dir(config)
    if game_dir is not None:
        snap["game_dir"] = str(game_dir)
        for name in ("nvngx_dlss.dll", "nvngx_dlssnr.dll", "d3dcompiler_47.dll", "vulkan-1.dll", "d3d12.dll", "dxgi.dll"):
            path = game_dir / name
            snap["files"][name] = path.stat().st_size if path.is_file() else 0
        plugin = game_dir / "plugin" / "sbm.dll"
        snap["files"]["plugin\\sbm.dll"] = plugin.stat().st_size if plugin.is_file() else 0
    try:
        status = launcher.dlss5_injection_status(config)
        snap["extra_libraries"] = status.get("extra_libraries") or ""
        snap["injection_enabled"] = status.get("enabled")
    except Exception as exc:  # noqa: BLE001
        snap["extra_libraries"] = f"(读取失败: {exc})"
    try:
        sbm = secondary_motion.status(config)
        snap["sbm"] = {"injected": sbm.get("injected"), "plugin": sbm.get("plugin_exists"),
                       "version": sbm.get("tool_version")}
    except Exception as exc:  # noqa: BLE001
        snap["sbm"] = {"error": str(exc)}
    return snap




def _xxmi_inject_lines(config: AppConfig, limit: int = 6) -> list[str]:
    launcher_path = config.xxmi_launcher_path
    if launcher_path is None:
        return []
    log_path = launcher_path.parent.parent.parent / "XXMI Launcher Log.txt"
    if not log_path.is_file():
        return []
    try:
        lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    hits = [ln.strip() for ln in lines if "ApplicationEvents.Inject(" in ln or "Successfully injected DLL" in ln
            or "StartAndInject(" in ln]
    return hits[-limit:]
