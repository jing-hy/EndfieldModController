# SPDX-License-Identifier: AGPL-3.0-only
"""日志出口：领域说"发生了什么"，这里决定"写到哪"。

用标准库 `logging`（GUI 程序的主日志已挂在 root logger 上），不自己开文件、
不吞异常 —— `Observe` 端口的两个方法就转发到这两个函数。
"""
from __future__ import annotations

import logging

_LOGGER = logging.getLogger("endfieldmodcontroller.library")


def note(message: str) -> None:
    """一般信息（做了什么、跳过了什么）。"""
    _LOGGER.info(message)


def warn(message: str) -> None:
    """警告（本该做但没做、被拦下了）。"""
    _LOGGER.warning(message)
