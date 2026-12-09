# SPDX-License-Identifier: AGPL-3.0-only
"""时间的**排版**（纯函数）：日志行时间戳、文件名时间戳、给人看的时间。"""

from __future__ import annotations

from datetime import datetime


def line_stamp() -> str:
    """日志行前缀：`2026-10-04 22:45:01.123`。"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def file_stamp() -> str:
    """文件名用：`20261004-224501`。"""
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def day() -> str:
    """每日日志用：`20261004`。"""
    return datetime.now().strftime("%Y%m%d")


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def iso(ts: float) -> str:
    """把时间戳写成 `2026-10-04T22:45:01`。"""
    return datetime.fromtimestamp(float(ts)).isoformat(timespec="seconds")


def minute_text(ts: float) -> str:
    """`2026-10-04 22:45`（目录清单里用得最多）。"""
    return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M")


def seconds_text(ts: float) -> str:
    """`2026-10-04 22:45:01`。"""
    return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")
