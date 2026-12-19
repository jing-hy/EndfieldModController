# SPDX-License-Identifier: AGPL-3.0-only
"""只读窥视：**只看磁盘缓存，绝不发网络请求**（首屏 get_state() 专用）。

2026-11-05 从「加载页卡很久」里拆出来的：以前首屏那条路直接调
check_update(use_cache=True)，而缓存有效期 6 小时 —— 一旦过期/缺失就**当场**去拉
GitHub（网页路线两个请求、各 25 秒超时，弱网时更长）。偏偏它跑在 GUI 线程上、
又是加载页等待的 get_state()，于是用户看到的就是「窗口出来了、加载页不动」。
现在首屏只问"缓存里有什么"（毫秒级），过期就交给后台线程刷新。
"""
from __future__ import annotations

import time
from typing import Any

from . import channel as _channel
from . import check as _check
from . import choose as _choose
from . import ports as _ports


def peek_cache(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    """返回结构与 check_update 同构，额外多一个 stale（缓存过期/缺失/通道不一致/上次报错）。"""
    current = _check.current_version()
    channel = _channel.channel_of(config)
    data = ports.files.read_cache(config)
    checked_at = int(float(data.get("checked_at") or 0)) if data else 0
    latest = str(data.get("latest") or "")
    same_channel = bool(data) and str(data.get("channel") or _channel.STABLE) == channel
    has_error = bool(data and data.get("error"))
    stale = (not data) or (not same_channel) or has_error or (
        time.time() - float(checked_at or 0) >= _check.cache_seconds()
    )
    if not same_channel:
        latest = ""
    return {
        "current": current,
        "latest": latest,
        "channel": channel,
        "tag": str(data.get("tag") or "") if same_channel else "",
        "checked_at": checked_at if same_channel else 0,
        "cached": True,
        "stale": stale,
        "error": str(data.get("error") or "") if same_channel else "",
        "update_available": _choose.update_available(latest, current) and bool(
            data.get("download_url") if same_channel else False
        ),
    }
