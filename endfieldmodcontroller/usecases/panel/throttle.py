# SPDX-License-Identifier: AGPL-3.0-only
"""点击节流：同一个动作的最小间隔（纯时间判定，零 IO）。
"""
from __future__ import annotations

import time
from typing import Any

# 同一个动作连点时的最小间隔：d3dx_user.ini 是"读全文-改一行-整份替换"，
# 连点会放大"游戏自己也在写"的撞车概率，也会让界面上的档位显示来回跳。
#: 同一个动作的最短重复间隔。原来 0.4 秒 —— 配合每次 0.5 秒的 F10 去抖，
#: 连着点两下会被判成"点太快了"（2026-11-29 用户：「切换有点慢」）。
#: 现在 F10 由 `ReloadScheduler` 合并，这里只防"手抖连点同一下"，0.15 秒足够。
MIN_ACTION_INTERVAL_SECONDS = 0.15


class ActionThrottle:
    """同一个动作的最小点击间隔。

    连点会让"读全文-改一行-整份替换"反复和游戏抢写，也会让界面档位显示抖动；
    这里只做时间判定，返回值让调用方决定是忽略还是回一句"点太快"。
    """

    def __init__(self, interval: float = MIN_ACTION_INTERVAL_SECONDS, now: Any = None) -> None:
        self._interval = max(0.0, float(interval))
        self._now = now or time.monotonic
        self._last: dict[str, float] = {}

    def allow(self, action_id: str) -> bool:
        stamp = self._now()
        previous = self._last.get(action_id)
        if previous is not None and stamp - previous < self._interval:
            return False
        self._last[action_id] = stamp
        return True
