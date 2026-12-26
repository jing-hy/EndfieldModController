# SPDX-License-Identifier: AGPL-3.0-only
"""并发分块池的可视化状态快照（轻量内存态，零 IO / 零外部依赖）。"""
from __future__ import annotations

import threading
import time

_CHUNKS_LOCK = threading.Lock()
_CHUNKS_STATE: dict[str, object] = {"states": [], "at": 0.0}
_CHUNKS_MAX_SLOTS = 96


def publish_chunks(
    spans_list: list[tuple[int, int]],
    done_set: set[tuple[int, int]],
    active_map: dict[int, dict[str, object]],
    total_size: int,
) -> None:
    """将当前分块池按字节区间映射为最多 96 格的状态数组：0=待下 1=下载中 2=已完成。"""
    if total_size <= 0 or not spans_list:
        return
    ordered = sorted(spans_list, key=lambda s: s[0])
    active_ranges = [
        (int(j["begin"]), int(j["end"]))  # type: ignore[arg-type]
        for j in active_map.values()
    ]
    raw_states: list[int] = []
    for sp in ordered:
        if sp in done_set:
            raw_states.append(2)
        elif any(a <= sp[1] and b >= sp[0] for a, b in active_ranges):
            raw_states.append(1)
        else:
            raw_states.append(0)
    if len(raw_states) > _CHUNKS_MAX_SLOTS:
        n = len(raw_states)
        packed: list[int] = []
        for i in range(_CHUNKS_MAX_SLOTS):
            lo = i * n // _CHUNKS_MAX_SLOTS
            hi = max(lo + 1, (i + 1) * n // _CHUNKS_MAX_SLOTS)
            bucket = raw_states[lo:hi]
            if 1 in bucket:
                packed.append(1)
            elif 0 in bucket:
                packed.append(0)
            else:
                packed.append(2)
        raw_states = packed
    with _CHUNKS_LOCK:
        _CHUNKS_STATE["states"] = raw_states
        _CHUNKS_STATE["at"] = time.monotonic()


def global_chunks() -> list[int]:
    """返回最近一次分块下载的格子状态列表（超过 4 秒无更新则清空）。"""
    with _CHUNKS_LOCK:
        at = float(_CHUNKS_STATE.get("at") or 0.0)
        states = list(_CHUNKS_STATE.get("states") or [])  # type: ignore[arg-type]
    if not states or (time.monotonic() - at) > 4.0:
        return []
    return states
