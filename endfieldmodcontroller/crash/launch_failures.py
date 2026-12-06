# SPDX-License-Identifier: AGPL-3.0-only
"""连续启动失败台账的**读写原语**（「算不算失败」的判定在 usecases/crash/launch_failures.py）。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import json
import time

from typing import Any, Callable
from ..config import AppConfig

from . import constants as _constants
from . import paths as _paths



def read_launch_failures(config: AppConfig) -> dict[str, Any]:
    """读计数（文件缺失/写坏一律当"没有记录" —— 绝不因为读不出来影响启动）。"""
    import json

    blank = {"streak": 0, "prompted_streak": 0, "history": []}
    path = _paths.launch_failure_path(config)
    if not path.is_file():
        return dict(blank)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return dict(blank)
    if not isinstance(data, dict):
        return dict(blank)
    try:
        streak = int(data.get("streak") or 0)
        prompted = int(data.get("prompted_streak") or 0)
    except (TypeError, ValueError):
        streak, prompted = 0, 0
    return {
        "streak": max(0, streak),
        "prompted_streak": max(0, prompted),
        "history": list(data.get("history") or [])[-_constants._LAUNCH_FAILURE_HISTORY:],
    }




def _write_launch_failures(config: AppConfig, state: dict[str, Any]) -> bool:
    import json

    path = _paths.launch_failure_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
        return True
    except OSError:
        return False
