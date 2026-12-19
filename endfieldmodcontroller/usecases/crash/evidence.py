# SPDX-License-Identifier: AGPL-3.0-only
"""一次崩溃现场的装配：顺序只写这一处，数据全部来自端口。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

import time

from typing import Any, Callable
from ...config import AppConfig
from ...crash import constants as _constants

from .ports import Logger, Ports

from . import classify as _classify


def collect_evidence(ports: Ports, config: AppConfig, *, started_at: float | None = None,
                     exit_time: float | None = None,
                     alive_seconds: float | None = None) -> dict[str, Any]:
    """收集一次完整的崩溃现场。"""
    # WER 故障模块要取两次（`wer_crash` 判"崩没崩"、`wer_modules` 给归因/自动降级用），
    # 算一次共享（读的是同一批文件，别重复 IO）。
    wer_modules = ports.evidence.wer_crash_modules(started_at)
    evidence: dict[str, Any] = {
        "collected_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "process": {"name": _constants.GAME_PROCESS, "started_at": None, "exit_time": None, "alive_seconds": alive_seconds},
        "injections": ports.evidence.injection_snapshot(config),
        "xxmi_inject": ports.evidence.xxmi_inject_lines(config),
        "crash_sight": ports.evidence.crash_sight_lines(config, since=started_at),
        "crash_upload": ports.evidence.crash_sight_upload_lines(config, since=started_at),
        "normal_exit": ports.evidence.normal_exit_marker(),
        # 两张"是谁崩的"硬证据（2026-10-05 加）：DLSS5 插件自己写的崩溃记录，
        # 以及 Windows 的 WER 报告。`is_crash` 与"注入链自动降级"都要用。
        "dlss5_crash": ports.evidence.dlss5_crash_record(config, started_at),
        "wer_modules": wer_modules,
        "wer_crash": bool(wer_modules),
        "crashes": [],
        "player_log_tail": [],
        "game_errors": ports.evidence.game_errors(config),
    }
    evidence["_started_at"] = started_at
    evidence["cause"] = _classify.classify_cause(ports, config, evidence, started_at=started_at)
    if started_at:
        evidence["process"]["started_at"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(started_at))
    if exit_time:
        evidence["process"]["exit_time"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(exit_time))

    for d in ports.evidence.recent_crash_dirs(limit=2):
        section = ports.evidence.crash_player_log_section(d)
        if section:
            evidence["crashes"].append(section)
    # Player.log 崩溃标记：只认本次会话（started_at 为空时不猜测旧报告）
    evidence["player_log_crash"] = bool(
        started_at
        and any(item.get("at") is not None for item in evidence["crashes"])
        and bool(ports.evidence.wer_crash_modules(started_at) or "Crash!!!" in str(ports.evidence.player_log_text()))
    )

    # 运行时采样时间线（每 5 秒一次）—— "跑几十秒就闪退"最需要的证据
    try:

        evidence["watch_samples"] = ports.samples.read_samples(config)
    except Exception:  # noqa: BLE001
        evidence["watch_samples"] = []

    # 注入现场时间线（五个时机各一张照片）—— 2026-10-05 用户要求：
    # 「在一键启动最开始和 xxmi 拉起后和终末地启动后和终末地关闭和崩溃后都要收注入列表」。
    # 与上面那条的分工：那条只有**进程层**（每 5 秒的模块/内存/句柄），这条多了
    # **配置层**（注入库逐条内容 + 游戏目录注入物 + `runtime\dlss5` 文件状态），
    # 而且**贴着关键时刻**。两条一起看，才能回答"注入库是何时被改的、
    # 进程里到底进了哪几个 DLL"。
    try:

        evidence["injection_trace"] = ports.samples.read_injection_trace(config)
    except Exception:  # noqa: BLE001
        evidence["injection_trace"] = []

    text = ports.evidence.player_log_text()
    if text:
        evidence["player_log_tail"] = [ln.strip() for ln in text.splitlines()[-15:] if ln.strip()]
    return evidence
