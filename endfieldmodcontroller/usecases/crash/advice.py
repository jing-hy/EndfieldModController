# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃后的下一步建议：只在崩在图形/注入链那层时才给。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
from ...config import AppConfig
from ...crash import constants as _constants

from .ports import Logger, Ports

from . import verdict as _verdict
from . import verdict as _verdict


def fault_modules(ports: Ports, config: AppConfig, evidence: dict[str, Any]) -> list[str]:
    """这次崩溃的故障模块（小写 basename，去重）—— 只用实测证据，不猜。

    两个来源：① DLSS5 插件自己写在 `dlss5-feed.log` 里的 `### CRASH RECORDED ###`
    （它就在游戏进程里，记下了 faulting module）；② Windows 的 WER 报告
    （`Sig[3]` = 故障模块名称）。都没有就返回空 —— 空 ≠ 没崩，只是**没拿到是谁崩的**。
    """
    out: list[str] = []
    record = evidence.get("dlss5_crash")
    if not isinstance(record, dict):
        record = ports.evidence.dlss5_crash_record(config, evidence.get("_started_at")) or {}
    module = str(record.get("module") or "").strip()
    if module:
        out.append(Path(module).name.lower())
    for name in (evidence.get("wer_modules") or []):
        name = Path(str(name)).name.lower()
        if name and name not in out:
            out.append(name)
    return out


def crash_advice(ports: Ports, config: AppConfig, evidence: dict[str, Any]) -> dict[str, Any]:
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
    _driver_hint = ports.evidence.gpu_driver_vulkan_crash(config)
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
    hit = [m for m in fault_modules(ports, config, evidence) if m in _constants.GRAPHICS_FAULT_MODULES]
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
