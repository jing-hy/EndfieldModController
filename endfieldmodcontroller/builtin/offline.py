# SPDX-License-Identifier: AGPL-3.0-only
"""离线依赖包的**动手侧**：解析、定位、索引条目。

离线包（用户 2026-10-12：「导入依赖包……这个适用于**连不上 github** 的」）导入后
`runtime\\_offline\\` 里就有原始安装包；三条链路（XXMI 系 / Streamline / Poser）
都从这里先找一遍，找不到才联网。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import offline_deps
from ..config import AppConfig


def resolve_offline(config: AppConfig, key: str) -> tuple[str, str, str, str] | None:
    return offline_deps.resolve_offline(config, key)


def find_asset(config: AppConfig, asset_name: str) -> Path | None:
    return offline_deps.find_asset(config, asset_name)


def entry_for(config: AppConfig, key: str) -> dict[str, Any] | None:
    return offline_deps.entry_for(config, key)
