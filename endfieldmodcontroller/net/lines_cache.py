# SPDX-License-Identifier: AGPL-3.0-only
"""线路成绩缓存（`runtime/_net/lines.json`）：记哪条快、哪条被封。

只读 / 只写文件，不做排序判断 —— 选哪条线路是 `usecases/net/lines.py` 的事。"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

from .constants import LINE_CACHE, LINE_FAIL_THRESHOLD

_CACHE_LOCK = threading.Lock()
_CACHE_MEM: dict[str, Any] | None = None
_CACHE_SIG: tuple[str, int, int] | None = None


def _file_sig(path: Path) -> tuple[str, int, int] | None:
    try:
        st = path.stat()
        return (str(path), st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def _cache_path() -> Path:
    from ..config import PROJECT_ROOT

    return PROJECT_ROOT / "runtime" / LINE_CACHE


def _load_lines_cache() -> dict[str, Any]:
    global _CACHE_MEM, _CACHE_SIG
    path = _cache_path()
    sig = _file_sig(path)
    with _CACHE_LOCK:
        if _CACHE_MEM is not None and sig == _CACHE_SIG:
            return dict(_CACHE_MEM)
    if sig is None:
        with _CACHE_LOCK:
            _CACHE_MEM = {}
            _CACHE_SIG = None
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        parsed = data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        parsed = {}
    with _CACHE_LOCK:
        _CACHE_MEM = parsed
        _CACHE_SIG = _file_sig(path)
        return dict(_CACHE_MEM)


def _persist_cache(cache: dict[str, Any]) -> None:
    global _CACHE_MEM, _CACHE_SIG
    path = _cache_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        from .. import fsutil

        fsutil.write_text_atomic(path, json.dumps(cache, ensure_ascii=False, indent=2), newline="\n")
        _CACHE_MEM = dict(cache)
        _CACHE_SIG = _file_sig(path)
    except OSError:
        pass


def _remember_line(name: str, ok: bool, mbps: float, *, cert_error: bool = False,
                  rate_limited: bool = False) -> None:
    """记一条线路的成绩（几 KB 的 JSON，不常驻、可随时删）。"""
    with _CACHE_LOCK:
        cache = dict(_CACHE_MEM) if _CACHE_MEM is not None else {}
        if not cache:
            path = _cache_path()
            if _file_sig(path) is not None:
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        cache = data
                except (OSError, json.JSONDecodeError):
                    cache = {}
        entry = dict(cache.get(name)) if isinstance(cache.get(name), dict) else {}
        # 已有健康记录且这次只是小请求成功（不带速度采样），避免高频原子写盘。
        if ok and mbps <= 0 and entry.get("ok") is True and not entry.get("fails") and not entry.get("cert") and not entry.get("rate"):
            return
        if mbps > 0:
            entry["mbps"] = round(float(mbps), 3)
        entry["at"] = int(time.time())
        if ok:
            entry["ok"] = True
            entry.pop("fail_at", None)
            entry.pop("cert", None)
            entry.pop("rate", None)
            entry["fails"] = 0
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
        _persist_cache(cache)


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
    with _CACHE_LOCK:
        cache = dict(_CACHE_MEM) if _CACHE_MEM is not None else _load_lines_cache()
        cache[f"tune:{clean}"] = {
            "best_threads": int(threads),
            "best_mbps": round(max(0.0, float(mbps or 0.0)), 3),
            "at": int(time.time()),
        }
        _persist_cache(cache)


def clear_line_cache() -> None:
    global _CACHE_MEM, _CACHE_SIG
    with _CACHE_LOCK:
        _CACHE_MEM = None
        _CACHE_SIG = None
    try:
        _cache_path().unlink()
    except OSError:
        pass


# 语义别名（领域层按 `load` / `clear` 取用；门面沿用拆包前的旧名）。
load = _load_lines_cache
clear = clear_line_cache
