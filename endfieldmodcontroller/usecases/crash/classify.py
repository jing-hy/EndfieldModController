# SPDX-License-Identifier: AGPL-3.0-only
"""归因：硬证据优先，其次自检冲突，再其次普通崩溃。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

import json

from typing import Any, Callable
from ...config import AppConfig
from ...messages import msg

from .ports import Logger, Ports

from . import verdict as _verdict
from . import verdict as _verdict


def classify_cause(ports: Ports, config: AppConfig, evidence: dict[str, Any], *,
                   started_at: float | None = None) -> dict[str, Any]:
    """给这次退出定性：``mod_conflict`` / ``crash`` / ``exit``。

    「确定是 Mod 冲突」的判据：**自检明确记录过** Mods 资源冲突
    （`initialize._check_mod_conflicts` 落盘到 `runtime\\_state\\mod_conflicts.json`），
    而且这次确实崩了 —— 结论来自自检，不是我们猜的；只有"这次游戏启动前后不久"的
    那份记录才算数（默认 6 小时窗口，够覆盖一轮玩）。
    """

    crashed = _verdict.is_crash(evidence)
    state = ports.diagnostics.mod_conflict_state(config)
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
    record = ports.evidence.dlss5_crash_record(config, started_at)
    if crashed and record and record.get("gpu_compiler"):
        detail = msg("crash.classify.gpu_compiler_detail", line=record.get("line") or "")
        if conflicts:
            detail += msg("crash.classify.gpu_compiler_conflicts", count=len(conflicts))
        return {
            "kind": "gpu_compiler",
            "title": msg("crash.classify.gpu_compiler_title"),
            "detail": detail,
            "conflicts": conflicts,
            "checked_at": str(state.get("at_text") or "") if state else "",
            "crashed": True,
        }

    if crashed and has_conflict and fresh:
        return {
            "kind": "mod_conflict",
            "title": msg("crash.classify.mod_conflict_title"),
            "detail": str(state.get("detail") or ""),
            "conflicts": conflicts,
            "checked_at": str(state.get("at_text") or ""),
            "crashed": True,
        }
    if crashed:
        return {
            "kind": "crash",
            "title": msg("crash.classify.crash_title"),
            "detail": "",
            "conflicts": [],
            "checked_at": str(state.get("at_text") or "") if state else "",
            "crashed": True,
        }
    return {
        "kind": "exit",
        "title": msg("crash.classify.exit_title"),
        "detail": "",
        "conflicts": [],
        "checked_at": "",
        "crashed": False,
    }
