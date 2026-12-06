# SPDX-License-Identifier: AGPL-3.0-only
"""日志出口：一行转发（`log` 是调用方给的回调，没给就静默）。"""
from __future__ import annotations

from .constants import Log

def _log(log: Log, message: str) -> None:
    if log:
        log(message)


__all__ = ["_log"]
