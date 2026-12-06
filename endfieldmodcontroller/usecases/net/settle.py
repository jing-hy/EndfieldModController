# SPDX-License-Identifier: AGPL-3.0-only
"""收尾记账：填速度、记最后一次报告（界面读它画"上一次下载"）。

不判断成败 —— `report.ok` 是调用方的结论，这里只是落账。"""
from __future__ import annotations

import time
from ...net.constants import DownloadReport, Log

from .log import emit
from .ports import Ports as _Ports
from .state import _STATE, _STATE_LOCK

def _set_speed(ports: _Ports, report: DownloadReport, started: float) -> None:
    report.seconds = time.time() - started
    report.mbps = ports.pacing.mbps(report.bytes, report.seconds)


def _finish(ports: _Ports, report: DownloadReport, started: float, log: Log) -> None:
    _set_speed(ports, report, started)
    emit(log, f"下载{'完成' if report.ok else '失败'}：{report.bytes / 1048576:.1f} MB / "
              f"{report.seconds:.1f}s = {report.mbps:.2f} MB/s"
              + (f"（并发 {report.threads}，重试 {report.retries} 次）" if report.boosted else ""))
    _emit_finish(report)


def _emit_finish(report: DownloadReport) -> None:
    with _STATE_LOCK:
        _STATE["last"] = report.to_dict()