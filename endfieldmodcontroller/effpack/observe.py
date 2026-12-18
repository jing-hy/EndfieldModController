# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 日志出口（只转调日志回调）。"""
from __future__ import annotations

from typing import Callable

Log = Callable[[str], None] | None


def log(callback: Log, message: str) -> None:
    if callback:
        callback(message)
