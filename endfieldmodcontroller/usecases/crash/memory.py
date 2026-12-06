# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃记忆与已跑通台账：记什么、留几条、怎么算同一套。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

import json
import time

from typing import Any, Callable
from ...config import AppConfig
from ...crash import constants as _constants

from .ports import Logger, Ports

from . import verdict as _verdict
from . import memory as _memory
from . import memory as _memory
from . import memory as _memory
from . import memory as _memory
from . import verdict as _verdict


def remember_crash(ports: Ports, config: AppConfig, *, kind: str, detail: str = "",
                   mods: list[str] | None = None, at: float | None = None) -> dict[str, Any]:
    """把"这次崩溃时跑的是哪套 Mod"记下来（只记崩溃，正常退出不记）。

    同一套组合只留最近一次 —— 否则反复崩会把列表刷满、把别的组合挤掉。
    另外记下**崩溃那一刻的 `NRStyle`**（用户 2026-10-02 要求：那种崩溃要能"记一下"，
    之后只在同一套 Mod 被勾选时才自动改回 0）。
    """
    import json

    stamp = float(at or time.time())
    entry = {
        "at": int(stamp),
        "at_text": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stamp)),
        "kind": str(kind or "crash"),
        "detail": str(detail or "")[:400],
        "mods": sorted({str(m) for m in (ports.memory.staging_mods(config) if mods is None else mods)}),
        "nrstyle": ports.memory.current_nrstyle(config),
    }
    entries = [e for e in ports.memory.read_crash_memory(config)
               if sorted(str(x) for x in (e.get("mods") or [])) != entry["mods"]]
    entries.insert(0, entry)
    entries = entries[:_constants.CRASH_MEMORY_LIMIT]
    path = ports.paths.crash_memory_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"entries": entries}, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
    except OSError:
        pass
    return entry


def forget_crashes_for_combo(ports: Ports, config: AppConfig, mods: list[str] | None = None) -> list[dict[str, Any]]:
    """这套 Mod **这次成功跑通、没崩** ⇒ 把记忆里匹配它的条目移出（返回被移出的那些）。

    用户 2026-10-02 要求原话：「**如果某一组之前报崩溃的，后面终末地成功启动没崩就从记忆里移出**」。

    为什么必须要有：崩溃记忆的用途是"下次一键启动前提醒"，可一旦同一套组合后来真的跑通了，
    那条记忆就成了**噪音** —— 它会一直弹"这套组合以前崩过"，而那条记录反映的往往还是**旧版本**
    的行为（例如 0.9.2 之前那个把 shader 汇编 `endif` 删掉的 bug，害得 RabbitFX 被冤枉了一整天）。
    留着只会让人白紧张、还可能把人引去删 Mod。

    ⚠️ 调用方必须先用 `combo_succeeded(evidence)` 确认"确实成功"，别拿"没检测到崩溃"当成功。
    """
    import json

    current = sorted({str(m) for m in (ports.memory.staging_mods(config) if mods is None else mods)})
    entries = ports.memory.read_crash_memory(config)
    if not entries or len(current) < 2:      # 单 Mod 的组合不参与（与 `_same_combo` 同一口径）
        return []
    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    for entry in entries:
        history = sorted(str(x) for x in (entry.get("mods") or []))
        if history and _verdict._same_combo(history, current):
            dropped.append(entry)
        else:
            kept.append(entry)
    if not dropped:
        return []
    path = ports.paths.crash_memory_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"entries": kept}, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
    except OSError:
        return []
    return dropped


def record_proven_combo(ports: Ports, config: AppConfig, mods: list[str] | None = None) -> list[str]:
    """这套组合跑通了 ⇒ 记进"已证实无害"台账（返回记下的那套名字）。"""
    import json

    current = sorted({str(m) for m in (ports.memory.staging_mods(config) if mods is None else mods)})
    if len(current) < 2:          # 单 Mod 不成"组合"（与 `_same_combo` 同一口径）
        return []
    combos = [c for c in proven_combos(ports, config) if c != current]
    combos.insert(0, current)
    combos = combos[:_constants.PROVEN_COMBOS_LIMIT]
    path = ports.paths.proven_combos_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"combos": combos}, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
    except OSError:
        return []
    return current


def conflict_pair_proven(ports: Ports, config: AppConfig, a: str, b: str) -> bool:
    """`a` 与 `b` 是否**同处某个已跑通过的组合**里。

    是 ⇒ 它们之间那条"独享标识相交"的静态推测已经被实测否掉，不该再报（用户原话：
    「报了独享标识可能冲突的，**只要能进，都记忆不再报**」）。
    """
    a, b = str(a or ""), str(b or "")
    if not a or not b:
        return False
    for combo in proven_combos(ports, config):
        if a in combo and b in combo:
            return True
    return False


def proven_combos(ports: Ports, config: AppConfig) -> list[list[str]]:
    """已经成功跑通过的 Mod 组合（每条是一套 staged Mod 名，已排序去重）。"""
    import json

    try:
        data = json.loads(ports.paths.proven_combos_path(config).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    combos = data.get("combos") if isinstance(data, dict) else data
    out: list[list[str]] = []
    for item in combos or []:
        if isinstance(item, list) and item:
            out.append(sorted({str(x) for x in item}))
    return out
