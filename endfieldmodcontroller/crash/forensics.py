# SPDX-License-Identifier: AGPL-3.0-only
"""归因取证汇总：把 WER / addon / ReShade / NR / CRT / Streamline 各条判据汇成一组行。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from typing import Any, Callable
from .. import edition
from ..config import AppConfig

from . import addon_log as _addon_log
from . import crt_dialog as _crt_dialog
from . import nr as _nr
from . import streamline as _streamline
from . import wer as _wer



def crash_forensics(config: AppConfig, evidence: dict[str, Any] | None = None) -> list[str]:
    """一次崩溃的**一页结论**（每条都只有一个问题、一个答案，且只陈述证据）。

    用户 2026-10-06：「你加判据，**多加一点**」。这几条正好各回答一个原本要人肉翻的问题：
    空指针还是别的？自己退还是被强杀？崩在 addon 之前还是之后？故障模块定位到了吗？
    以及（连着"打不开 NR"那类反馈一起看）NR 有没有被开了又关掉？
    """
    evidence = evidence or {}
    started = evidence.get("_started_at")
    lines: list[str] = []
    detail = _wer.wer_exception_detail(started)
    if detail.get("text"):
        lines.append(f"异常：{detail['text']}")
    else:
        lines.append("异常：本次时段内没有 WER 报告"
                     "（被 TerminateProcess 结束不会留事件，见 `environment.txt` 的说明）")
    lines.append(f"退出方式：{_addon_log.addon_exit_kind(config)}")
    # Lite 不含 ReShade / DLSS5 ⇒ 这一组判据（日志进展 / NR 档位 / 引擎版本 / provider 冲突 /
    # 运行库崩点 / 开关抖动）在 Lite 里没有对象可判，跳过 —— 否则会给出"DLSS5 有问题"的错结论。
    if not edition.is_lite():
        lines.append(f"ReShade 日志：{_addon_log.reshade_log_verdict(config)}")
        snapshot = _nr.nr_settings_snapshot(config)
        if snapshot:
            lines.append(f"当时的 NR 档位（**只记录、不归因**）：{snapshot}")
        mismatch = _nr.nr_engine_driver_mismatch(config)
        if mismatch:
            lines.append(f"NR 版本：{mismatch}")
        conflict = _nr.nr_provider_conflict(config)
        if conflict:
            lines.append(f"NR 冲突：{conflict}")
        crashed = _nr.nr_evaluate_crash(config)
        if crashed:
            lines.append(f"NR 运行库：{crashed}")
        flap = _nr.nr_toggle_flap(config)
        if flap:
            lines.append(f"NR 开关：{flap}")
    stuck = _crt_dialog.stuck_on_crt_dialog()
    if stuck:
        lines.append(f"当前状态：{stuck}")
    streamline = _streamline.streamline_manifest_broken(config)
    if streamline:
        lines.append(f"Streamline：{streamline}")
    return lines
