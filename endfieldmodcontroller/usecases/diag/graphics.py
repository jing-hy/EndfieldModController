# SPDX-License-Identifier: AGPL-3.0-only
"""图形栈事实：游戏目录的系统模块、显卡驱动模块、进程里的 NVIDIA 组件。

2026-11-28 加（诊断包 diagnostics-20261128-225854）：那台机器的崩溃栈固定落在
§nvoglv64!vk_gr2608GetInstanceProcAddr → NvPresent64!NVP_Init_Vulkan → vulkan-1!vkResetEvent§，
而游戏是 §-force-d3d11§ 起来的 —— 判"是驱动问题还是我们的文件问题"需要三样东西：
① 游戏目录里 §d3dcompiler_47.dll§ / §vulkan-1.dll§ 与**游戏原版**的大小对照；
② 驱动目录里 §NvPresent64.dll§ / §nvoglv64.dll§ 的路径与版本；
③ 崩溃/运行进程里实际加载了哪些 NVIDIA 模块。缺了这些只能靠问用户。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...diag.constants import GAME_ORIGINAL_MODULE_SIZES
from ...messages import msg
from . import clocks
from .ports import Ports


def file_facts_text(ports: Ports, path: Path) -> str:
    """一个文件的大小 / mtime / sha256 前 16（不存在返回 "不在"）。"""
    if not ports.files.is_file(path):
        return msg("diag.graphics.missing")
    try:
        size = ports.files.size(path)
        digest = ports.files.sha256_prefix(path, 16)
        stamp = clocks.minute_text(ports.files.mtime(path))
        return f"{size:,} B  sha256:{digest}…  mtime={stamp}"
    except OSError as exc:
        return msg("diag.graphics.unreadable", error=exc)


def graphics_stack_report(ports: Ports, config: Any) -> list[str]:
    """图形栈事实（见模块头）。"""
    lines = ["-- 图形栈事实（用来判断是驱动问题还是文件问题）--"]
    try:
        game_dir = ports.observe.detect_game_dir(config)
    except Exception:  # noqa: BLE001
        game_dir = None
    if game_dir is None:
        lines.append("游戏目录: 未定位到")
    else:
        lines.append(f"游戏目录: {game_dir}")
        for name, original in GAME_ORIGINAL_MODULE_SIZES.items():
            path = Path(game_dir) / name
            facts = file_facts_text(ports, path)
            mark = ""
            if ports.files.is_file(path):
                size = ports.files.size(path)
                if size == original:
                    mark = "  ← 与游戏原版一致"
                else:
                    mark = f"  ← **与游戏原版不同**（原版 {original:,} B）"
            lines.append(f"  {name}: {facts}{mark}")
            lines.append(f"  {name}.bak: {file_facts_text(ports, Path(game_dir) / (name + '.bak'))}")
    # 显卡驱动模块：NvPresent64 / nvoglv64 就在驱动目录里（崩溃栈会点名它们）
    lines.append("")
    lines.append("驱动模块（System32 与 DriverStore 里的同名文件）：")
    system32 = ports.paths.system32()
    for name in ("NvPresent64.dll", "nvoglv64.dll", "nvapi64.dll", "vulkan-1.dll"):
        lines.append(f"  System32\\{name}: {file_facts_text(ports, system32 / name)}")
    driver_store = ports.paths.driver_store()
    try:
        hits = sorted(ports.files.glob_files(driver_store, "nv*/*NvPresent64.dll"))[:3]
    except OSError:
        hits = []
    for path in hits:
        lines.append(f"  DriverStore: {path}  {file_facts_text(ports, path)}")
    if not hits:
        lines.append("  DriverStore: 没有找到 NvPresent64.dll（可能没装 NVIDIA 驱动）")
    # 正在跑的进程里有哪些 NVIDIA 模块（崩溃那一刻的现场最好，但采不到就采当下的）
    lines.append("")
    lines.append("当前进程里的 NVIDIA / Vulkan 模块：")
    modules = ports.processes.running_modules(("Endfield", "XXMI"))
    if modules:
        for row in modules:
            lines.append(f"  {row}")
    else:
        lines.append("  （游戏 / XXMI 没在跑，采不到进程模块）")
    return lines
