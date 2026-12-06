# SPDX-License-Identifier: AGPL-3.0-only
"""一次崩溃现场的装配：按固定顺序把各路证据收进同一个 dict。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import time

from typing import Any, Callable
from ..config import AppConfig

from . import classify as _classify
from . import constants as _constants
from . import crashsight as _crashsight
from . import dlss5_record as _dlss5_record
from . import game_errors as _game_errors
from . import paths as _paths
from . import player_log as _player_log
from . import snapshot as _snapshot
from . import wer as _wer



def collect_evidence(config: AppConfig, *, started_at: float | None = None,
                     exit_time: float | None = None,
                     alive_seconds: float | None = None) -> dict[str, Any]:
    """收集一次完整的崩溃现场。"""
    # WER 故障模块要取两次（`wer_crash` 判"崩没崩"、`wer_modules` 给归因/自动降级用），
    # 算一次共享（读的是同一批文件，别重复 IO）。
    wer_modules = _wer.wer_crash_modules(started_at)
    evidence: dict[str, Any] = {
        "collected_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "process": {"name": _constants.GAME_PROCESS, "started_at": None, "exit_time": None, "alive_seconds": alive_seconds},
        "injections": _snapshot.injection_snapshot(config),
        "xxmi_inject": _snapshot._xxmi_inject_lines(config),
        "crash_sight": _crashsight._crash_sight_lines(config, since=started_at),
        "crash_upload": _crashsight._crash_sight_upload_lines(config, since=started_at),
        "normal_exit": _player_log._normal_exit_marker(),
        # 两张"是谁崩的"硬证据（2026-10-05 加）：DLSS5 插件自己写的崩溃记录，
        # 以及 Windows 的 WER 报告。`is_crash` 与"注入链自动降级"都要用。
        "dlss5_crash": _dlss5_record.dlss5_crash_record(config, started_at),
        "wer_modules": wer_modules,
        "wer_crash": bool(wer_modules),
        "crashes": [],
        "player_log_tail": [],
        "game_errors": _game_errors._extract_game_errors(config),
    }
    evidence["_started_at"] = started_at
    evidence["cause"] = _classify.classify_cause(config, evidence, started_at=started_at)
    if started_at:
        evidence["process"]["started_at"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(started_at))
    if exit_time:
        evidence["process"]["exit_time"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(exit_time))

    root = _paths._crash_root()
    if root.is_dir():
        dirs = sorted([d for d in root.iterdir() if d.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)[:2]
        for d in dirs:
            section = _player_log._player_log_crash_section(d)
            if section:
                evidence["crashes"].append(section)

    # 运行时采样时间线（每 5 秒一次）—— "跑几十秒就闪退"最需要的证据
    try:
        from .. import watchsample

        evidence["watch_samples"] = watchsample.read_all(config)
    except Exception:  # noqa: BLE001
        evidence["watch_samples"] = []

    # 注入现场时间线（五个时机各一张照片）—— 2026-10-05 用户要求：
    # 「在一键启动最开始和 xxmi 拉起后和终末地启动后和终末地关闭和崩溃后都要收注入列表」。
    # 与上面那条的分工：那条只有**进程层**（每 5 秒的模块/内存/句柄），这条多了
    # **配置层**（注入库逐条内容 + 游戏目录注入物 + `runtime\dlss5` 文件状态），
    # 而且**贴着关键时刻**。两条一起看，才能回答"注入库是何时被改的、
    # 进程里到底进了哪几个 DLL"。
    try:
        from .. import injecttrace

        evidence["injection_trace"] = injecttrace.read_all(config)
    except Exception:  # noqa: BLE001
        evidence["injection_trace"] = []

    low = _paths._endfield_local_low() / "Player.log"
    if low.is_file():
        try:
            evidence["player_log_tail"] = [ln.strip() for ln in low.read_text(encoding="utf-8", errors="replace").splitlines()[-15:] if ln.strip()]
        except OSError:
            pass
    return evidence
