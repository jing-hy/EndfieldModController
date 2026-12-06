# SPDX-License-Identifier: AGPL-3.0-only
"""连续启动失败计数 → 界面「强力修复」提示。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import json
import time

from typing import Any, Callable
from ..config import AppConfig

from . import constants as _constants
from . import log as _log
from . import paths as _paths
from . import verdict as _verdict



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




def record_launch_result(config: AppConfig, evidence: dict[str, Any], *,
                         log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """游戏退出后记一笔：**跑通就清零、失败就 +1**。

    ⚠️ 成功判据必须用 `combo_succeeded`，**不能**拿"没检测到崩溃"当成功 ——
    那一档也可能是静默闪退（本函数存在的理由就是这个）。
    """
    state = read_launch_failures(config)
    if _verdict.combo_succeeded(evidence):
        if state["streak"]:
            _log._log(config, f"启动结果: 这次跑通了 → 连续失败计数清零（原为 {state['streak']} 次）")
        cleared = {"streak": 0, "prompted_streak": 0, "history": state["history"]}
        _write_launch_failures(config, cleared)
        return {**cleared, "ok": True, "failed": False}

    try:
        alive = int(float((evidence.get("process") or {}).get("alive_seconds") or 0))
    except (TypeError, ValueError):
        alive = 0
    streak = int(state.get("streak") or 0) + 1
    history = (list(state.get("history") or []) + [{
        "at": int(time.time()),
        "alive_seconds": alive,
        "crash": bool(_verdict.is_crash(evidence)),
        "modules": [str(m) for m in (evidence.get("wer_modules") or [])][:3],
    }])[-_constants._LAUNCH_FAILURE_HISTORY:]
    state = {"streak": streak, "prompted_streak": int(state.get("prompted_streak") or 0),
             "history": history}
    _write_launch_failures(config, state)
    _log._log(config, f"启动结果: 第 {streak} 次连续失败（存活 {alive} 秒）"
                 + ("—— 已达阈值，界面会提示「强力修复」" if streak >= _constants.STRONG_REPAIR_THRESHOLD else ""))
    return {**state, "ok": True, "failed": True}




def strong_repair_status(config: AppConfig) -> dict[str, Any]:
    """前端轮询用：连续失败够阈值、且**这一档还没提示过**时 `ready=True`。

    为什么要有 `prompted_streak`：这是防骚扰判据 —— 弹过一次之后同一档不再弹；
    等用户修好、计数清零，**再**攒到 3 次才会重新提示（而不是每次启动都弹）。
    """
    state = read_launch_failures(config)
    streak = int(state.get("streak") or 0)
    prompted = int(state.get("prompted_streak") or 0)
    return {
        "streak": streak,
        "threshold": _constants.STRONG_REPAIR_THRESHOLD,
        "ready": streak >= _constants.STRONG_REPAIR_THRESHOLD and streak > prompted,
        "prompted_streak": prompted,
        "history": state.get("history") or [],
    }




def mark_strong_repair_prompted(config: AppConfig) -> dict[str, Any]:
    """把"已提示过"钉在当前这一档上（前端弹窗后立刻调，保证只弹一次）。"""
    state = read_launch_failures(config)
    state["prompted_streak"] = int(state.get("streak") or 0)
    _write_launch_failures(config, state)
    return state




def reset_launch_failures(config: AppConfig) -> dict[str, Any]:
    """清零（"强力修复"成功后调：已经重头来过了，旧的失败计数不该继续压着用户）。"""
    cleared = {"streak": 0, "prompted_streak": 0,
               "history": (read_launch_failures(config).get("history") or [])}
    _write_launch_failures(config, cleared)
    return cleared
