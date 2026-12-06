# SPDX-License-Identifier: AGPL-3.0-only
"""监视器共享状态（线程、pid、最新崩溃包、建议），供前端一次性取走。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import time

from typing import Any, Callable



# ---------------------------------------------------------------------------
# 后台监控
# ---------------------------------------------------------------------------
_WATCH: dict[str, Any] = {"thread": None, "running": False, "pid": None, "started_at": None, "bundle": None}




def watch_state() -> dict[str, Any]:
    return {
        "running": bool(_WATCH.get("running")),
        "pid": _WATCH.get("pid"),
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(_WATCH["started_at"]))
        if _WATCH.get("started_at") else None,
        "bundle": _WATCH.get("bundle"),
    }




def take_bundle() -> dict[str, Any] | None:
    """取走（并清空）刚生成的崩溃包，供前端弹窗一次性提示。"""
    bundle = _WATCH.get("bundle")
    _WATCH["bundle"] = None
    return bundle
