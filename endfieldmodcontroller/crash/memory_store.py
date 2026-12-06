# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃记忆的**读写原语**（记什么、留几条、怎么比对，判定在 usecases/crash/memory.py）。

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


def write_crash_memory(config: AppConfig, entries: list[dict[str, Any]]) -> None:
    """把整份记忆写回去（写失败只当没写成，绝不影响崩溃包）。"""
    import json

    path = _paths.crash_memory_path(config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"entries": entries}, ensure_ascii=False, indent=2),
                        encoding="utf-8", newline="\n")
    except OSError:
        pass
