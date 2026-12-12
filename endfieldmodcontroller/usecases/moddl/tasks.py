# SPDX-License-Identifier: AGPL-3.0-only
"""任务计数与汇总口径：**界面上的四个数字只算一次**。

⚠️ 台账本身的推进（排队、去重、暂停/终止判定、卡死收尾）**不在这里** ——
那是 `usecases/session/tasks.py`（那里管队列状态机），这里只管"把列表数成几个数"。
两处各写一套计数就会出现"卡片说 3 个、汇总说 2 个"。
"""
from __future__ import annotations

from typing import Sequence

from .models import COUNT_BUCKETS


def summarize(items: Sequence[dict]) -> dict:
    """把任务列表汇总成给前端的计数块（total / downloading / imported / manual / failed）。"""
    counts = {"total": len(items), "downloading": 0, "imported": 0, "manual": 0, "failed": 0}
    for item in items:
        bucket = COUNT_BUCKETS.get(str(item.get("status") or ""))
        if bucket:
            counts[bucket] += 1
    return counts

