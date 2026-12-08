# SPDX-License-Identifier: AGPL-3.0-only
"""时间：把 `time` 的三种用法收敛成一处（用例层通过端口取值，不自己摸系统时钟）。"""
from __future__ import annotations

import time


class Clock:
    def now(self) -> int:
        """纪元秒（marker 与"24 小时内试过"的戳都用它）。"""
        return int(time.time())

    def stamp(self) -> str:
        """`20261001-093058` 形态，用于备份/退役时的去重后缀。"""
        return time.strftime("%Y%m%d-%H%M%S")

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)
