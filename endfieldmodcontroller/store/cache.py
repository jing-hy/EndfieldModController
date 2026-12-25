# SPDX-License-Identifier: AGPL-3.0-only
"""商城索引、分类计数与兼容标记的进程内缓存（按文件 mtime_ns + size 失效）。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import fsutil, modstore
from . import paths as store_paths


def file_sig(path: Path) -> tuple[str, int, int] | None:
    try:
        st = path.stat()
        return (str(path), st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def load_index_cached(owner: Any) -> dict[str, Any]:
    path = modstore.index_path(owner.config)
    sig = file_sig(path)
    cached = getattr(owner, "_store_index_mem", None)
    if cached is not None and cached[0] == sig and sig is not None:
        return cached[1]
    data = modstore.load_index(owner.config)
    owner._store_index_mem = (file_sig(path), data)
    owner._store_counts_mem = {}
    return data


def store_counts_cached(owner: Any, index: dict[str, Any], *, nsfw: str = "blur") -> dict[str, Any]:
    mem = getattr(owner, "_store_counts_mem", None)
    if not isinstance(mem, dict):
        mem = {}
        owner._store_counts_mem = mem
    if nsfw not in mem:
        mem[nsfw] = modstore.category_counts(index.get("items") or [], nsfw=nsfw)
    return mem[nsfw]


def load_compat_cached(owner: Any) -> dict[str, Any]:
    path = store_paths.compat_path(owner.config)
    sig = file_sig(path)
    cached = getattr(owner, "_store_compat_mem", None)
    if cached is not None and cached[0] == sig and sig is not None:
        return cached[1]
    data = fsutil.read_json(path)
    if not isinstance(data, dict):
        data = {}
    owner._store_compat_mem = (sig, data)
    return data


def invalidate_index(owner: Any) -> None:
    owner._store_index_mem = None
    owner._store_counts_mem = {}


def invalidate_compat(owner: Any) -> None:
    owner._store_compat_mem = None
