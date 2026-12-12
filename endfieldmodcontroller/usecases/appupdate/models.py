# SPDX-License-Identifier: AGPL-3.0-only
"""自更新的**领域模型**：几份"判断结果"的形状（纯数据，无 IO）。

为什么单独一个文件：`pending` / `cleanup` / `apply` 都要回答"这一份包算不算过时"，
把结论收成一个值对象，三处口径才不会各写一半。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PayloadIdentity:
    """载荷的轻量身份（size + mtime，微秒级）—— 判"是不是同一份"够用且不读大文件。"""

    size: int
    mtime: int

    def as_tuple(self) -> tuple[int, int]:
        return (self.size, self.mtime)


@dataclass(frozen=True)
class StaleVerdict:
    """这份"已下载的更新包"过不过时。

    `stale=False` 表示它就是当前 latest 那一份；否则 `reason` 是给人看的一句话
    （写进界面/日志，别改口径 —— 用户就是靠这句话判断"要不要重新下"）。
    """

    stale: bool
    reason: str = ""

    def __bool__(self) -> bool:  # 允许 `if verdict:` 直接当"过时了吗"用
        return self.stale