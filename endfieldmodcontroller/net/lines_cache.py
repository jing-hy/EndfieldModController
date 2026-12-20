# SPDX-License-Identifier: AGPL-3.0-only
"""线路成绩缓存（`runtime/_net/lines.json`）：记哪条快、哪条被封。

只读 / 只写文件，不做排序判断 —— 选哪条线路是 `usecases/net/lines.py` 的事。"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .constants import LINE_CACHE, LINE_FAIL_THRESHOLD

# ---------------------------------------------------------------------------
# 线路选择（直连优先；慢/断才切镜像；成绩缓存起来，下次先试快的）
# ---------------------------------------------------------------------------
def _cache_path() -> Path:
    from ..config import PROJECT_ROOT

    return PROJECT_ROOT / "runtime" / LINE_CACHE


def _load_lines_cache() -> dict[str, Any]:
    try:
        data = json.loads(_cache_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _remember_line(name: str, ok: bool, mbps: float, *, cert_error: bool = False,
                  rate_limited: bool = False) -> None:
    """记一条线路的成绩（几 KB 的 JSON，不常驻、可随时删）。

    cert_error=True 表示这次失败是 **HTTPS 证书不匹配**（不是超时/抖动）：那种失败是
    确定性的，所以直接把失败计数顶到阈值，配合更长的冷却一次就跳过它。

    rate_limited=True 表示被 **403/429 拒绝**：同样是确定性失败（一次就该跳过），
    ⚠️ 但冷却要短得多（`LINE_RATE_LIMIT_TTL` = 5 分钟）—— 限流本来就会自己恢复，
    套用证书错误那个 30 分钟的冷却会让一条好线路白停半小时（2026-10-04 修：
    原先这里把 403/429 **当成证书错误**记进 `entry["cert"]`，于是共用 30 分钟冷却，
    而 `LINE_RATE_LIMIT_TTL` 这个常量、`rate_limited` 这个形参**从来没有被用过**）。
    """
    cache = _load_lines_cache()
    entry = cache.get(name) if isinstance(cache.get(name), dict) else {}
    if mbps > 0:
        entry["mbps"] = round(float(mbps), 3)
    entry["at"] = int(time.time())
    if ok:
        entry["ok"] = True
        entry.pop("fail_at", None)
        entry.pop("cert", None)
        entry.pop("rate", None)
        entry["fails"] = 0        # 成功一次就把失败计数清零，避免历史失败累积成"永久封禁"
    else:
        entry["ok"] = False
        entry["fail_at"] = int(time.time())
        if cert_error:
            entry["cert"] = True
            entry.pop("rate", None)
            entry["fails"] = max(int(entry.get("fails") or 0) + 1, LINE_FAIL_THRESHOLD)
        elif rate_limited:
            entry["rate"] = True
            entry.pop("cert", None)
            entry["fails"] = max(int(entry.get("fails") or 0) + 1, LINE_FAIL_THRESHOLD)
        else:
            entry.pop("cert", None)
            entry.pop("rate", None)
            entry["fails"] = int(entry.get("fails") or 0) + 1
    cache[name] = entry
    try:
        path = _cache_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        # 原子写（2026-10-04）：线路成绩是"哪条快"的唯一记忆，写坏半截就白测一场；
        # 且多线程下载会并发读写它（原来直接 write_text）。
        from .. import fsutil

        fsutil.write_text_atomic(path, json.dumps(cache, ensure_ascii=False, indent=2), newline="\n")
    except OSError:
        pass


def load_tuning(key: str) -> dict[str, Any]:
    """读取某个主机/线路记忆的自适应并发调优结果（`best_threads` / `best_mbps`）。"""
    clean = str(key or "").strip().lower()
    if not clean:
        return {}
    entry = _load_lines_cache().get(f"tune:{clean}")
    return dict(entry) if isinstance(entry, dict) else {}


def remember_tuning(key: str, threads: int, mbps: float) -> None:
    """记住某个主机/线路调优后的最佳并发数与实测速度（原子写进 `lines.json`）。"""
    clean = str(key or "").strip().lower()
    if not clean or int(threads or 0) < 1:
        return
    cache = _load_lines_cache()
    cache[f"tune:{clean}"] = {
        "best_threads": int(threads),
        "best_mbps": round(max(0.0, float(mbps or 0.0)), 3),
        "at": int(time.time()),
    }
    try:
        path = _cache_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        from .. import fsutil

        fsutil.write_text_atomic(path, json.dumps(cache, ensure_ascii=False, indent=2), newline="\n")
    except OSError:
        pass


def clear_line_cache() -> None:
    try:
        _cache_path().unlink()
    except OSError:
        pass


# 语义别名（领域层按 `load` / `clear` 取用；门面沿用拆包前的旧名）。
load = _load_lines_cache
clear = clear_line_cache
