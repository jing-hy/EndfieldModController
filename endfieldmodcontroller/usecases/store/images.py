# SPDX-License-Identifier: AGPL-3.0-only
"""图片准备的**顺序与判断**：哪些已缓存、哪些丢后台、同一张图不重复起任务。

⚠️ **`background=True` 是给界面用的那条路**（2026-10-07 用户：「拉到下面也慢」）：
同步模式要等**这一批全部下完**才返回 ⇒ 一页 24 张的话，最后一张到位前**一张都不显示**，
等待全落在观感上。而 JASM 是"**下好一张显一张**"。所以界面走这条路：
**只返回已经在本地的那些**，缺的丢给后台线程，调用方过一会儿再问一次
（返回里的 `pending` 就是"还在下"的清单），于是图片会**逐张出现**。

并发的三次实测（见 `store/constants.py` 的 `IMAGE_CONCURRENCY`）与"失败不留半张图"
都在接口层（`store/images.py`）实现；这里只决定"起几个后台任务、谁还算在飞"。
"""
from __future__ import annotations

import threading
import time
from typing import Any, Iterable

from .ports import Logger

#: 后台正在下载的图片（同一个 URL 不重复起任务）。
_INFLIGHT: set[str] = set()
_FAILED_AT: dict[str, float] = {}
_FAILED_TTL_SECONDS = 60.0
_INFLIGHT_LOCK = threading.Lock()


def prepare_images(ports: Any, config: Any, urls: Iterable[str], *, timeout: int = 20,
                   workers: int = 6, background: bool = False,
                   log: Logger | None = None) -> dict:
    """确保这批图都在本地，并返回**可以直接交给 `<img src>` 的本地 URL**。"""
    wanted = [str(url).strip() for url in urls if str(url or "").strip()]
    base = ports.images.base_url(config)
    if not base:
        return {"base": "", "files": {}, "failed": wanted, "pending": []}

    now = time.monotonic()
    files: dict[str, str] = {}
    missing: list[str] = []
    cached_name_fn = getattr(ports.images, "cached_name", None)
    if callable(cached_name_fn):
        for url in wanted:
            name = cached_name_fn(config, url)
            if name:
                files[url] = name
            else:
                missing.append(url)
    else:
        for url in wanted:
            if ports.images.cached(config, url):
                files[url] = ports.images.cache_name(config, url)
            else:
                missing.append(url)

    pending: list[str] = []
    cooling: list[str] = []
    with _INFLIGHT_LOCK:
        for url in files:
            _FAILED_AT.pop(url, None)
        for url in missing:
            failed_ts = _FAILED_AT.get(url)
            if failed_ts is not None and (now - failed_ts) < _FAILED_TTL_SECONDS:
                cooling.append(url)
                continue
            pending.append(url)

    if not pending:
        return {"base": base, "files": files, "failed": cooling, "pending": []}

    if background:
        with _INFLIGHT_LOCK:
            fresh = [item for item in pending if item not in _INFLIGHT]
            _INFLIGHT.update(fresh)
        if fresh:
            ports.tasks.spawn(
                "mc-store-images",
                lambda: _drain(ports, config, fresh, timeout, workers, log))
        return {"base": base, "files": files, "failed": cooling, "pending": pending}

    failed: list[str] = list(cooling)
    results = ports.images.fetch_many(config, pending, timeout=timeout, workers=workers,
                                      log=log)
    with _INFLIGHT_LOCK:
        ts_now = time.monotonic()
        for url, ok in zip(pending, results):
            if ok:
                _FAILED_AT.pop(url, None)
                files[url] = ports.images.cache_name(config, url)
            else:
                _FAILED_AT[url] = ts_now
                failed.append(url)

    return {"base": base, "files": files, "failed": failed, "pending": []}


def _drain(ports: Any, config: Any, urls: list[str], timeout: int, workers: int,
           log: Logger | None) -> None:
    """后台把一批图下完（**不阻塞调用方**），跑完把自己从在飞集合里摘掉并记失败冷却。"""
    results: list[bool] = []
    try:
        results = list(ports.images.fetch_many(config, urls, timeout=timeout, workers=workers, log=log))
    finally:
        ts_now = time.monotonic()
        with _INFLIGHT_LOCK:
            if results:
                for url, ok in zip(urls, results):
                    if ok:
                        _FAILED_AT.pop(url, None)
                    else:
                        _FAILED_AT[url] = ts_now
            _INFLIGHT.difference_update(urls)
