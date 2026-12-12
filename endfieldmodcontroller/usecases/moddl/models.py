# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载的**纯数据**：任务条目的状态名、批次状态与计数口径。

放在这里而不是散落在各处，是因为前端徽章色调（`frontend/src/domain/downloads.ts`）与
界面文案都对着这几个字符串取值 —— 口径只写一份。

⚠️ 台账本身的推进（排队、去重、暂停/终止、卡死收尾）**不在这里**：
那是 `usecases/session/tasks.py` 的事，这里只描述"一条任务长什么样"。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

#: 还在排队的两种状态（都算"下载中"那一档，用户看到的是"进行中"）。
PENDING_STATUSES: tuple[str, ...] = ("等待中", "下载中")
#: 等着的任务本来就没数据往来，卡死判定只认真正在干活的那两个。
STALLABLE_STATUSES: tuple[str, ...] = ("下载中", "解压中")
#: 「继续」要放回待办队列的状态。
RESUMABLE_STATUSES: tuple[str, ...] = ("已暂停", "已终止")
#: 用户主动停下时的两种状态（**不是失败**）。
STOPPED_STATUSES: tuple[str, ...] = ("已暂停", "已终止")

#: 状态 → 计数桶（`summarize` 的唯一口径）。
COUNT_BUCKETS: dict[str, str] = {
    "等待中": "downloading",
    "下载中": "downloading",
    "已入库": "imported",
    "需手动解压": "manual",
    "失败": "failed",
}


@dataclass
class TaskEntry:
    """一条下载任务的形状（纯数据；真正的台账是 dict，见 `usecases/session/tasks.py`）。"""

    url: str = ""
    origin_url: str = ""
    name: str = ""
    status: str = ""
    percent: int = 0
    received: int = 0
    size: int = 0
    message: str = ""
    path: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "url": self.url, "origin_url": self.origin_url or self.url, "name": self.name,
            "status": self.status, "percent": self.percent, "received": self.received,
            "size": self.size, "message": self.message, "path": self.path,
        }


@dataclass
class BatchState:
    """一批任务的台账外观（计数 + 是否收尾）。"""

    counts: dict[str, int] = field(default_factory=dict)
    done: bool = True
