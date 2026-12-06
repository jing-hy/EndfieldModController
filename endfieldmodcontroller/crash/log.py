# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃类日志：薄转发到 diagnostics.log_event（失败也不打断取证）。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from ..config import AppConfig



# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
def _log(config: AppConfig, message: str, category: str = "crash") -> None:
    try:
        from .. import diagnostics

        diagnostics.log_event(config, message, category=category)
    except Exception:  # noqa: BLE001
        pass
