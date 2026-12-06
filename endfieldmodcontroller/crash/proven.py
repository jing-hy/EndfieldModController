# SPDX-License-Identifier: AGPL-3.0-only
"""已跑通组合台账的**读写原语**（是否同一套、记不记，判定在 usecases/crash/memory.py）。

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


def write_proven_combos(config: AppConfig, combos: list[list[str]]) -> None:
    """把整份台账写回去（写失败只当没写成）。"""
    import json

    path = _paths.proven_combos_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"combos": combos}, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
    except OSError:
        pass
