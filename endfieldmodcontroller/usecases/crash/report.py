# SPDX-License-Identifier: AGPL-3.0-only
"""把报告写进 runtime/logs（渲染在领域，落盘走端口）。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

import time

from pathlib import Path
from typing import Any, Callable
from ...config import AppConfig

from .ports import Logger, Ports

from . import report_text as _report_text


# ---------------------------------------------------------------------------
# 写日志
# ---------------------------------------------------------------------------
def write_report(ports: Ports, config: AppConfig, evidence: dict[str, Any]) -> Path:
    logs = config.runtime_path / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    path = logs / f"crash-{time.strftime('%Y%m%d-%H%M%S')}.log"
    path.write_text(_report_text._render_report(ports, evidence), encoding="utf-8")
    ports.log.log(config, f"已写出崩溃/退出报告: {path.name}")
    return path
