# SPDX-License-Identifier: AGPL-3.0-only
"""已跑通组合台账：这套组合进得去，就不再报它的静态冲突。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import json

from ..config import AppConfig

from . import constants as _constants
from . import paths as _paths
from . import staging as _staging



def proven_combos(config: AppConfig) -> list[list[str]]:
    """已经成功跑通过的 Mod 组合（每条是一套 staged Mod 名，已排序去重）。"""
    import json

    try:
        data = json.loads(_paths.proven_combos_path(config).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    combos = data.get("combos") if isinstance(data, dict) else data
    out: list[list[str]] = []
    for item in combos or []:
        if isinstance(item, list) and item:
            out.append(sorted({str(x) for x in item}))
    return out




def record_proven_combo(config: AppConfig, mods: list[str] | None = None) -> list[str]:
    """这套组合跑通了 ⇒ 记进"已证实无害"台账（返回记下的那套名字）。"""
    import json

    current = sorted({str(m) for m in (_staging.staging_mods(config) if mods is None else mods)})
    if len(current) < 2:          # 单 Mod 不成"组合"（与 `_same_combo` 同一口径）
        return []
    combos = [c for c in proven_combos(config) if c != current]
    combos.insert(0, current)
    combos = combos[:_constants.PROVEN_COMBOS_LIMIT]
    path = _paths.proven_combos_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"combos": combos}, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
    except OSError:
        return []
    return current




def conflict_pair_proven(config: AppConfig, a: str, b: str) -> bool:
    """`a` 与 `b` 是否**同处某个已跑通过的组合**里。

    是 ⇒ 它们之间那条"独享标识相交"的静态推测已经被实测否掉，不该再报（用户原话：
    「报了独享标识可能冲突的，**只要能进，都记忆不再报**」）。
    """
    a, b = str(a or ""), str(b or "")
    if not a or not b:
        return False
    for combo in proven_combos(config):
        if a in combo and b in combo:
            return True
    return False
