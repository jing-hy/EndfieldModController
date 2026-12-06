# SPDX-License-Identifier: AGPL-3.0-only
"""把报告写成 runtime/logs/crash-<时间戳>.log。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import time

from pathlib import Path
from typing import Any, Callable
from ..config import AppConfig

from . import log as _log
from . import report_text as _report_text



# ---------------------------------------------------------------------------
# 写日志
# ---------------------------------------------------------------------------
def write_report(config: AppConfig, evidence: dict[str, Any]) -> Path:
    logs = config.runtime_path / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    path = logs / f"crash-{time.strftime('%Y%m%d-%H%M%S')}.log"
    path.write_text(_report_text._render_report(evidence), encoding="utf-8")
    _log._log(config, f"已写出崩溃/退出报告: {path.name}")
    return path
