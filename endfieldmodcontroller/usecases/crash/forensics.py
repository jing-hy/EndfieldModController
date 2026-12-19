# SPDX-License-Identifier: AGPL-3.0-only
"""归因取证汇总：把各路判据汇成一组行。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

from typing import Any, Callable
from ...config import AppConfig
from ... import edition

from .ports import Logger, Ports


def crash_forensics(ports: Ports, config: AppConfig, evidence: dict[str, Any] | None = None) -> list[str]:
    """一次崩溃的**一页结论**（每条都只有一个问题、一个答案，且只陈述证据）。

    用户 2026-10-06：「你加判据，**多加一点**」。这几条正好各回答一个原本要人肉翻的问题：
    空指针还是别的？自己退还是被强杀？崩在 addon 之前还是之后？故障模块定位到了吗？
    以及（连着"打不开 NR"那类反馈一起看）NR 有没有被开了又关掉？
    """
    evidence = evidence or {}
    started = evidence.get("_started_at")
    lines: list[str] = []
    detail = ports.evidence.wer_exception_detail(started)
    if detail.get("text"):
        lines.append(f"异常：{detail['text']}")
    else:
        lines.append("异常：本次时段内没有 WER 报告"
                     "（被 TerminateProcess 结束不会留事件，见 `environment.txt` 的说明）")
    # Lite 不含 ReShade / DLSS5 ⇒ 这一组判据（退出方式 / 日志进展 / NR 档位 / 引擎版本 / provider 冲突 /
    # 运行库崩点 / 开关抖动）在 Lite 里没有对象可判，跳过 —— 否则会给出"DLSS5 有问题"的错结论。
    if not edition.is_lite():
        lines.append(f"退出方式：{ports.evidence.addon_exit_kind(config)}")
        lines.append(f"ReShade 日志：{ports.evidence.reshade_log_verdict(config)}")
        snapshot = ports.evidence.nr_settings_snapshot(config)
        if snapshot:
            lines.append(f"当时的 NR 档位（**只记录、不归因**）：{snapshot}")
        mismatch = ports.evidence.nr_engine_driver_mismatch(config)
        if mismatch:
            lines.append(f"NR 版本：{mismatch}")
        conflict = ports.evidence.nr_provider_conflict(config)
        if conflict:
            lines.append(f"NR 冲突：{conflict}")
        crashed = ports.evidence.nr_evaluate_crash(config)
        if crashed:
            lines.append(f"NR 运行库：{crashed}")
        flap = ports.evidence.nr_toggle_flap(config)
        if flap:
            lines.append(f"NR 开关：{flap}")
    stuck = ports.evidence.stuck_on_crt_dialog()
    if stuck:
        lines.append(f"当前状态：{stuck}")
    streamline = ports.evidence.streamline_manifest_broken(config)
    if streamline:
        lines.append(f"Streamline：{streamline}")
    return lines
