# SPDX-License-Identifier: AGPL-3.0-only
"""游戏日志里的错误行：按签名聚合、按最后出现位置排序。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import re

from typing import Any, Callable
from ..config import AppConfig

from . import constants as _constants
from . import paths as _paths



def _error_signature(text: str) -> str:
    """把错误行归一化成签名（抹掉时间戳/tid/微秒/数字），用于同类聚合。"""
    s = re.sub(
        r"\[\d{2}-\d{2}-\d{2}\]"      # [16-59-28]
        r"|\[tid:\d+\]"               # [tid:43844]
        r"|\[[0-9a-z:]*us\]"          # [0s:008ms:096us]
        r"|\b\d+\b",                  # 其它数字
        "#", text,
    )
    return s[:140]




def _extract_game_errors(config: AppConfig, limit: int = 20) -> list[str]:
    """从终末地 Player.log 里挑出它自己的 [Error]/[Exception] 行。

    这类行通常埋在十几万行日志里（例如
    `[Error] [Scope] [F:418][DLog]Failed to fallback to main scope : [ItemBag] Main`）。
    处理方式：① 按签名聚合同类（Streamline 那种会刷上百条）；② **按最后一次出现的位置
    降序排列** —— 越接近崩溃时刻的错误越可能是原因。
    """
    path = _paths._endfield_local_low() / "Player.log"
    if not path.is_file():
        return []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    stats: dict[str, dict[str, Any]] = {}
    for idx, line in enumerate(lines):
        m = _constants._GAME_ERR_RE.match(line)
        if not m:
            continue
        text = line.strip()[:200]
        sig = _error_signature(text)
        entry = stats.setdefault(sig, {"text": text, "count": 0, "first": idx + 1, "last": idx + 1})
        entry["count"] += 1
        entry["last"] = idx + 1
    ordered = sorted(stats.values(), key=lambda e: e["last"], reverse=True)[:limit]
    out: list[str] = []
    for e in ordered:
        times = f"（×{e['count']}，行{e['first']}~{e['last']}）" if e["count"] > 1 else f"（行{e['first']}）"
        out.append(f"{e['text']} {times}")
    return out
