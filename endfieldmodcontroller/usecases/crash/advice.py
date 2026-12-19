# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃后的下一步建议：只在崩在图形/注入链那层时才给。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
from ...config import AppConfig
from ...messages import msg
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
    _started = evidence.get("_started_at")
    _driver_hint = (
        ports.evidence.gpu_driver_vulkan_crash(config, since=_started)
        if _started
        else ports.evidence.gpu_driver_vulkan_crash(config)
    )
    if _driver_hint:
        return {
            "kind": "gpu_driver_vulkan",
            "title": msg("crash.advice.gpu_driver_title"),
            "action": "",          # 刻意不给"重装/清空"动作：重装治不了驱动
            "message": msg("crash.advice.gpu_driver_message", hint=_driver_hint),
        }
    hit = [m for m in fault_modules(ports, config, evidence) if m in _constants.GRAPHICS_FAULT_MODULES]
    if not hit:
        return {}
    return {
        "kind": "rebuild_dependencies",
        "title": msg("crash.advice.rebuild_title"),
        "action": "reset_dependencies_and_redownload",
        "fault_modules": hit,
        "message": msg("crash.advice.rebuild_message", modules="、".join(hit)),
    }
