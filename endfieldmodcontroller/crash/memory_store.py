# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃记忆：记住「这套组合崩过」，一键启动前预警。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import json
import re
import time

from pathlib import Path
from typing import Any, Callable
from ..config import AppConfig

from . import constants as _constants
from . import paths as _paths
from . import staging as _staging



def read_crash_memory(config: AppConfig) -> list[dict[str, Any]]:
    import json

    try:
        data = json.loads(_paths.crash_memory_path(config).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    entries = data.get("entries") if isinstance(data, dict) else data
    return [e for e in (entries or []) if isinstance(e, dict)]




def _current_nrstyle(config: AppConfig) -> str:
    """崩溃那一刻 `ReShade.ini` 里的 `NRStyle`（读不到就返回空串）。

    为什么要记它（用户 2026-10-02 要求）：`NRStyle=2` = 预发布字段 `DLSSNR.Style` 选的
    「神经渲染模型 C」，**它会在这个人的机器上让启动崩掉**，但用户说"那个我还要用、
    不要一刀切" —— 所以只在**崩溃记忆命中的那套 Mod 组合**被再次勾选时才自动改回 0。
    崩溃时把当时的值记下来，是这条链路唯一的判据来源。
    """
    ini = Path(str(getattr(config, "dlss5_ini_path", "")))
    if not ini.is_file():
        return ""
    try:
        text = ini.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    block = re.search(r"\[RenoDX\.DLSS5\](.*?)(?=\n\s*\[|\Z)", text, re.S | re.I)
    if not block:
        return ""
    found = re.search(r"^\s*NRStyle\s*=\s*(\S+)\s*$", block.group(1), re.M | re.I)
    return found.group(1).strip() if found else ""




def remember_crash(config: AppConfig, *, kind: str, detail: str = "",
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
        "mods": sorted({str(m) for m in (_staging.staging_mods(config) if mods is None else mods)}),
        "nrstyle": _current_nrstyle(config),
    }
    entries = [e for e in read_crash_memory(config)
               if sorted(str(x) for x in (e.get("mods") or [])) != entry["mods"]]
    entries.insert(0, entry)
    entries = entries[:_constants.CRASH_MEMORY_LIMIT]
    path = _paths.crash_memory_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"entries": entries}, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
    except OSError:
        pass
    return entry
