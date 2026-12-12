# SPDX-License-Identifier: AGPL-3.0-only
"""一键启动前的风险检查：结论必须对着现在这批 Mod。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

import json

from typing import Any, Callable
from ...config import AppConfig
from ...messages import msg

from .ports import Logger, Ports

from . import verdict as _verdict
from . import memory as _memory
from . import memory as _memory
from . import memory as _memory
from . import memory as _memory
from . import verdict as _verdict


def prelaunch_risks(ports: Ports, config: AppConfig) -> dict[str, Any]:
    """一键启动前的风险检查：这套 Mod 会不会崩（静态冲突 + 崩溃记忆）。

    两个数据来源都是**已经算好的事实**，不是猜：
      * 静态冲突 = 本次自检落盘的 `runtime\\_state\\mod_conflicts.json`（initialize 写）；
      * 崩溃记忆 = 过去真的崩过的 Mod 组合（`crash_memory.json`）。

    ⚠ 判据必须以**这次真的会被加载的那批 Mod** 为准（2026-10-01 修 bug）：
    用户手动删掉库里的文件后，界面上已经是"选中 0 个"，可那份冲突 json 还留着上一次的
    结论，于是启动时照样弹"崩溃风险"。所以这里两处收紧：
      ① 当前 staging 里一个 Mod 都没有 → 直接没有风险（没有任何东西会被加载）；
      ② 落盘结论**不是对着现在这批 staged Mod 算的** → 视为过期，不报。
    """

    mods = ports.memory.staging_mods(config)
    if not mods:
        return {
            "blocking": False,
            "conflicts": [],
            "groups": [],
            "memories": [],
            "mods": [],
            "checked_at": "",
            "note": msg("crash.risks.no_staging"),
        }

    state = ports.diagnostics.mod_conflict_state(config)
    fresh = state.get("ok") is False
    recorded_mods = state.get("mods")
    if fresh and isinstance(recorded_mods, list) and recorded_mods:
        if sorted(str(x) for x in recorded_mods) != sorted(mods):
            # 结论过期：那批 Mod 和现在这批不一样了（多半是库里的文件被删/换了）
            fresh = False
    conflicts = [str(x) for x in (state.get("conflicts") or [])] if fresh else []
    # 结构化冲突组（2026-10-01）：前端「选择要保留的 Mod」弹窗按"每组一个下拉框"渲染，
    # 选完调 `api.resolve_mod_conflicts()` 自动取消勾选其余的那些。
    groups = [g for g in (state.get("groups") or []) if isinstance(g, dict)] if fresh else []
    memories = [e for e in ports.memory.read_crash_memory(config)
                if _verdict._same_combo(list(e.get("mods") or []), mods)]
    return {
        "blocking": bool(conflicts or memories),
        # ⚠️ 别名（2026-10-04 修前后端不匹配）：前端 `LaunchPage.riskGate()` 读的是
        # `risks.risky` / `risks.crashed`，而后端给的是 `blocking` / `memories` ——
        # `!risks.risky` 恒为真 ⇒ **启动前风险弹窗一条都不再提示**（连同"以前崩过"
        # 的提示与那条自动撤回通道的用户可见效果一起失效）。
        # 按"以补齐为主"补别名，原字段保留（自检报告与测试都在用）。
        "risky": bool(conflicts or memories),
        "crashed": memories[:3],
        "conflicts": conflicts,
        "groups": groups,
        "memories": memories[:3],
        "mods": mods,
        "checked_at": str(state.get("at_text") or "") if fresh else "",
    }
