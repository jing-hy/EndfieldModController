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




def gpu_driver_vulkan_crash(config: AppConfig) -> str:
    """这次崩溃是不是落在 **NVIDIA 驱动的 Vulkan 初始化**上？命中返回一句人话。

    2026-11-28 实测栈（诊断包 diagnostics-20261128-225854，三次崩溃一字不差）：

        nvoglv64!vk_gr2608GetInstanceProcAddr   ← NVIDIA 驱动的 GL/Vulkan 驱动 DLL
        NvPresent64!NVP_Init_Vulkan             ← NVIDIA Present 的 Vulkan 初始化
        vulkan-1!vkResetEvent
        unityplayer → 0xC0000005

    为什么要单认这条：`-force-d3d11` 起游戏（走 EFMI 必定 DX11）**正常不该出现 Vulkan 初始化**，
    所以这既不是"注入 DLL 缺依赖"、也不是"组件配套坏了" —— 重装依赖治不了它；
    而 WER 把故障模块记成 `unityplayer.dll`，既有的按模块名判据完全不命中、弹窗给不出建议。
    """
    for path in _crash_player_logs(config):
        try:
            if path.stat().st_size > 4 * 1024 * 1024:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        hits = [mark for mark in _constants._GPU_DRIVER_VULKAN_MARKERS if mark in text]
        if len(hits) >= 2:
            return ("崩溃栈命中 " + " / ".join(hits)
                    + "（NVIDIA 驱动的 Vulkan 初始化，日志 " + path.name + "）")
    return ""
