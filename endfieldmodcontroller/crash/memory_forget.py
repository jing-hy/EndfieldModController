# SPDX-License-Identifier: AGPL-3.0-only
"""跑通后清账：把匹配这套组合的旧崩溃记忆移出。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import json

from typing import Any, Callable
from ..config import AppConfig

from . import combo as _combo
from . import memory_store as _memory_store
from . import paths as _paths
from . import staging as _staging



def forget_crashes_for_combo(config: AppConfig, mods: list[str] | None = None) -> list[dict[str, Any]]:
    """这套 Mod **这次成功跑通、没崩** ⇒ 把记忆里匹配它的条目移出（返回被移出的那些）。

    用户 2026-10-02 要求原话：「**如果某一组之前报崩溃的，后面终末地成功启动没崩就从记忆里移出**」。

    为什么必须要有：崩溃记忆的用途是"下次一键启动前提醒"，可一旦同一套组合后来真的跑通了，
    那条记忆就成了**噪音** —— 它会一直弹"这套组合以前崩过"，而那条记录反映的往往还是**旧版本**
    的行为（例如 0.9.2 之前那个把 shader 汇编 `endif` 删掉的 bug，害得 RabbitFX 被冤枉了一整天）。
    留着只会让人白紧张、还可能把人引去删 Mod。

    ⚠️ 调用方必须先用 `combo_succeeded(evidence)` 确认"确实成功"，别拿"没检测到崩溃"当成功。
    """
    import json

    current = sorted({str(m) for m in (_staging.staging_mods(config) if mods is None else mods)})
    entries = _memory_store.read_crash_memory(config)
    if not entries or len(current) < 2:      # 单 Mod 的组合不参与（与 `_same_combo` 同一口径）
        return []
    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    for entry in entries:
        history = sorted(str(x) for x in (entry.get("mods") or []))
        if history and _combo._same_combo(history, current):
            dropped.append(entry)
        else:
            kept.append(entry)
    if not dropped:
        return []
    path = _paths.crash_memory_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"entries": kept}, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
    except OSError:
        return []
    return dropped
