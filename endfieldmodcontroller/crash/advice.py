# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃现场的驱动层证据：从 Player.log 里认驱动侧的 Vulkan 初始化失败。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
from ..config import AppConfig

from . import constants as _constants
from . import dlss5_record as _dlss5_record
from . import paths as _paths




def _crash_player_logs(config: AppConfig) -> list[Path]:
    """崩溃现场最可能带栈的那几份 `Player.log`：崩溃转储目录里最新的几份 + 当前那份。"""
    out: list[Path] = []
    try:
        root = _paths._crash_root()
    except Exception:  # noqa: BLE001
        root = None
    if root is not None and Path(root).is_dir():
        try:
            subs = sorted((p for p in Path(root).iterdir() if p.is_dir()),
                          key=lambda p: p.stat().st_mtime, reverse=True)[:5]
        except OSError:
            subs = []
        for sub in subs:
            log = sub / "Player.log"
            if log.is_file():
                out.append(log)
    try:
        from .. import diagnostics

        out.extend(diagnostics.player_log_candidates(limit=2))
    except Exception:  # noqa: BLE001
        pass
    return out




def gpu_driver_vulkan_crash(config: AppConfig, *, since: float | None = None) -> str:
    """这次崩溃是不是落在 **NVIDIA 驱动的 Vulkan 初始化**上？命中返回一句人话。"""
    for path in _crash_player_logs(config):
        try:
            st = path.stat()
            if st.st_size > 4 * 1024 * 1024:
                continue
            if since and st.st_mtime < float(since):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        hits = [mark for mark in _constants._GPU_DRIVER_VULKAN_MARKERS if mark in text]
        if len(hits) >= 2:
            return ("崩溃栈命中 " + " / ".join(hits)
                    + "（NVIDIA 驱动的 Vulkan 初始化，日志 " + path.name + "）")
    return ""
