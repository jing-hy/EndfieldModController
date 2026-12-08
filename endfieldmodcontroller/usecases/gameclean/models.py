# SPDX-License-Identifier: AGPL-3.0-only
"""审计的**领域模型**：一条"原版不会有"的发现。

为什么单独一个文件：它是审计与净化之间唯一的交接物 —— 审计产出它、净化按它搬文件、
清单把它原样落盘，并由 `restore()` 按其中的 `relative` 放回。字段与序列化形状
必须**逐字保持**（旧备份清单里就是这个形状）。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ...gameclean.constants import CATEGORY_LABELS


@dataclass
class Finding:
    """游戏目录里一条"原版不会有"的东西。"""

    category: str
    relative: str            # 相对游戏目录（用 / 分隔）—— 备份落点与还原落点的唯一依据
    absolute: str
    is_dir: bool = False
    size: int = 0
    sha256: str = ""
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "label": CATEGORY_LABELS.get(self.category, self.category),
            "relative": self.relative,
            "absolute": self.absolute,
            "path": self.absolute,
            "is_dir": self.is_dir,
            "size": self.size,
            "sha256": self.sha256,
            "detail": self.detail,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Finding":
        """从审计结果（或旧清单条目）还原成一条发现 —— 只取自己认识的字段。

        ⚠️ 用 `__dataclass_fields__` 过滤而不是直接 `cls(**payload)`：审计结果里带了
        `label` / `path` 这些展示用字段，直接展开会 TypeError。
        """
        return cls(**{key: value for key, value in payload.items()
                      if key in cls.__dataclass_fields__})
