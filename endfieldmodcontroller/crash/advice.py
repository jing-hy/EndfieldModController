# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃后的下一步建议与故障模块：只在崩在图形/注入链那层时才给。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
from ..config import AppConfig

from . import constants as _constants
from . import dlss5_record as _dlss5_record
from . import paths as _paths
from . import verdict as _verdict



def fault_modules(config: AppConfig, evidence: dict[str, Any]) -> list[str]:
    """这次崩溃的故障模块（小写 basename，去重）—— 只用实测证据，不猜。

    两个来源：① DLSS5 插件自己写在 `dlss5-feed.log` 里的 `### CRASH RECORDED ###`
    （它就在游戏进程里，记下了 faulting module）；② Windows 的 WER 报告
    （`Sig[3]` = 故障模块名称）。都没有就返回空 —— 空 ≠ 没崩，只是**没拿到是谁崩的**。
    """
    out: list[str] = []
    record = evidence.get("dlss5_crash")
    if not isinstance(record, dict):
        record = _dlss5_record.dlss5_crash_record(config, evidence.get("_started_at")) or {}
    module = str(record.get("module") or "").strip()
    if module:
        out.append(Path(module).name.lower())
    for name in (evidence.get("wer_modules") or []):
        name = Path(str(name)).name.lower()
        if name and name not in out:
            out.append(name)
    return out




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




def crash_advice(config: AppConfig, evidence: dict[str, Any]) -> dict[str, Any]:
    """崩溃后给用户的下一步建议（**空 dict = 这次给不出具体建议**）。

    只在"真崩了 + 崩在图形/注入链那层"时给：这两条都是实测判据，够格让人去重装组件；
    崩在游戏自己模块（unityplayer / GameAssembly）上时不建议重装依赖 —— 那是白折腾，
    老实让他把诊断包发出去。
    """
    if not _verdict.is_crash(evidence):
        return {}
    # ★★ 2026-11-28：**驱动层的 Vulkan 崩溃要单独说，且不要给"重装依赖"**。
    #   `-force-d3d11` 起游戏却崩在 `nvoglv64` / `NVP_Init_Vulkan`，那是显卡驱动侧的事，
    #   重装/清空依赖治不了，只会让人白折腾一轮（同一台机器三次崩溃栈完全一致）。
    _driver_hint = gpu_driver_vulkan_crash(config)
    if _driver_hint:
        return {
            "kind": "gpu_driver_vulkan",
            "title": "这次崩溃在显卡驱动的 Vulkan 初始化，不是注入或组件的问题",
            "action": "",          # 刻意不给"重装/清空"动作：重装治不了驱动
            "message": (
                _driver_hint + "\n\n"
                "游戏是 `-force-d3d11` 起来的（走 EFMI 必定 DX11），**正常不该出现 Vulkan 初始化**，"
                "所以这不是缺 DLL、也不是组件配套坏了 —— 清空依赖、重装管理器都不会修好它。\n\n"
                "可以按这个顺序试：\n"
                "① 关掉 NVIDIA App 里的「游戏内叠加层 / 游戏滤镜」（它会挂 present hook 并尝试 Vulkan）；\n"
                "② 更新或回滚一版显卡驱动；\n"
                "③ 用官方启动器「校验 / 修复游戏文件」，把游戏目录里被换过的系统模块（通常是 `d3dcompiler_47.dll`）恢复成游戏自带版本。"
            ),
        }
    hit = [m for m in fault_modules(config, evidence) if m in _constants.GRAPHICS_FAULT_MODULES]
    if not hit:
        return {}
    return {
        "kind": "rebuild_dependencies",
        "title": "建议：清空依赖并重新下载",
        "action": "reset_dependencies_and_redownload",
        "fault_modules": hit,
        "message": (
            "这次是崩在 **" + "、".join(hit) + "**（图形 / 注入链那一层），不是游戏自己的逻辑。\n\n"
            "这种情况最常见的原因是组件配套坏了、或者注入链被别的工具改过一遍。"
            "建议**清空依赖并重新下载**之后重试："
            "它会重装整套组件、重新展开随包资产，**你的 Mod 库、Mod 备份与路径设置都会保留**。"
        ),
    }
