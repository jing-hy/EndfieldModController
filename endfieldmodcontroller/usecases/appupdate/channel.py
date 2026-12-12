# SPDX-License-Identifier: AGPL-3.0-only
"""更新通道：**合法化**（非法值一律按正式版）+ 按通道选路线。

用户 2026-12-05「设置加个项，更新正式版或预览版，预览版指向 prelatest」，默认正式版。
普通用户永远不该被自动塞测试包，所以非法值 / 缺字段全部落到 stable。
"""
from __future__ import annotations

from typing import Any

from ...appupdate.constants import CHANNELS

STABLE = "stable"
PREVIEW = "preview"


def channel_of(config: Any) -> str:
    """读配置里的更新通道；非法值一律按 stable（默认必须是正式版）。"""
    value = str(getattr(config, "update_channel", STABLE) or STABLE).strip().lower()
    return value if value in CHANNELS else STABLE


def route_of(channel: str) -> str:
    """这个通道查哪条上游路线：preview -> 列表（含预发布）；其余 -> releases/latest。"""
    return PREVIEW if channel == PREVIEW else STABLE


def channel_label(channel: str) -> str:
    """给人看的通道名（日志用）。"""
    return "预览版" if channel == PREVIEW else "正式版"
