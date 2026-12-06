# SPDX-License-Identifier: AGPL-3.0-only
"""归因：硬证据（DLSS5 插件记录）优先，其次自检冲突，再其次普通崩溃。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from typing import Any, Callable
from ..config import AppConfig

from . import dlss5_record as _dlss5_record
from . import verdict as _verdict



def classify_cause(config: AppConfig, evidence: dict[str, Any], *,
                   started_at: float | None = None) -> dict[str, Any]:
    """给这次退出定性：``mod_conflict`` / ``crash`` / ``exit``。

    「确定是 Mod 冲突」的判据：**自检明确记录过** Mods 资源冲突
    （`initialize._check_mod_conflicts` 落盘到 `runtime\\_state\\mod_conflicts.json`），
    而且这次确实崩了 —— 结论来自自检，不是我们猜的；只有"这次游戏启动前后不久"的
    那份记录才算数（默认 6 小时窗口，够覆盖一轮玩）。
    """
    from .. import diagnostics

    crashed = _verdict.is_crash(evidence)
    state = diagnostics.mod_conflict_state(config)
    conflicts = [str(item) for item in (state.get("conflicts") or [])] if state else []
    has_conflict = bool(state) and state.get("ok") is False
    fresh = True
    if started_at and state.get("at"):
        try:
            fresh = float(state["at"]) >= float(started_at) - 6 * 3600
        except (TypeError, ValueError):
            fresh = True

    # ── 硬证据优先（2026-10-02 用户反馈后加的）：DLSS5 插件**自己记下的**崩溃是实测证据
    #    （它就在进程里，记下了 faulting module 与"最后在做什么"），而"自检发现两个 Mod
    #    覆盖同一批资源"只是**静态推测**。那天用 NRStyle=2 崩的那次被归成了"Mod 资源冲突"，
    #    弹窗还催用户去清理 Mod —— 白折腾。所以：**有硬证据时，硬证据说了算**；
    #    静态冲突照旧列出来（可能同时成立），只是不再自动当结论。
    record = _dlss5_record.dlss5_crash_record(config, started_at)
    if crashed and record and record.get("gpu_compiler"):
        detail = f"DLSS5 插件记录的崩溃：{record.get('line') or ''}"
        if conflicts:
            detail += f"（另外自检还检出过 {len(conflicts)} 组资源相交，但那只是静态推测）"
        return {
            "kind": "gpu_compiler",
            "title": "这次崩溃发生在显卡着色器编译器（nvgpucomp64），不是 Mod 冲突",
            "detail": detail,
            "conflicts": conflicts,
            "checked_at": str(state.get("at_text") or "") if state else "",
            "crashed": True,
        }

    if crashed and has_conflict and fresh:
        return {
            "kind": "mod_conflict",
            "title": "这次崩溃很可能由 Mod 资源冲突引起",
            "detail": str(state.get("detail") or ""),
            "conflicts": conflicts,
            "checked_at": str(state.get("at_text") or ""),
            "crashed": True,
        }
    if crashed:
        return {
            "kind": "crash",
            "title": "检测到终末地异常退出",
            "detail": "",
            "conflicts": [],
            "checked_at": str(state.get("at_text") or "") if state else "",
            "crashed": True,
        }
    return {
        "kind": "exit",
        "title": "终末地已退出（未检测到崩溃）",
        "detail": "",
        "conflicts": [],
        "checked_at": "",
        "crashed": False,
    }
