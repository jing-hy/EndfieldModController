# SPDX-License-Identifier: AGPL-3.0-only
"""用例层的日志出口：`log` 是调用方给的回调，没给就静默。

为什么不在用例层 import `net/log.py`：用例层只允许 import 纯数据 `net.constants`（结构守护
测试钉住）。这里只有一个三行转发，重复的成本远低于"用例层悄悄认识接口层"的代价。
"""
from __future__ import annotations

from typing import Callable


def emit(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)
