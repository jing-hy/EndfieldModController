# SPDX-License-Identifier: AGPL-3.0-only
"""全量索引与增量刷新：**商城本地排序、筛选、批量扫描都吃这一份**。

三级刷新（2026-11-07 用户两次实测报障后定下来的）：

1. `ensure_index` —— 按 TTL 全量重建（完整 24h / 残缺 10min），拉失败**静默回退旧缓存**；
2. `head_refresh` —— 打开/停留在商城页时只拉最上面几页，把新 Mod 并进去，其余一条不动；
3. 强制重建 —— 界面上那个「刷新索引」按钮（`force=True`）。

两条铁律：
* **残缺结果不许覆盖完整缓存** —— 这次少拿几页时，把旧缓存里缺的条目补回来并标 `complete=False`；
  否则用户看到的是"前一小时还在的 Mod 现在消失了"，而且接下来一整天都不会再补（2026-11-07）；
* **全量与增量共用一把读写锁** —— 两个线程读-改-写同一份缓存时，后写的会把先写进去的条目吃掉。
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

from ...messages import msg
from ...store.constants import (INDEX_HEAD_PAGES, INDEX_INCOMPLETE_RETRY_SECONDS,
                                INDEX_PAGE_ATTEMPTS, INDEX_TTL_SECONDS, PAGE_MAX,
                                REQUEST_TIMEOUT, STORE_SCHEMA)
from ...store.errors import StoreUnreachable
from ...store.paths import index_path
from . import catalog, records
from .ports import Cancel, Logger, Progress

#: 索引缓存的**读-改-写锁**。全量构建（十几秒）与顶部的增量刷新（一两秒）都会读-改-写
#: 同一份缓存 —— 不互斥的话，后写的会把先写进去的条目吃掉（2026-11-07）。
_INDEX_LOCK = threading.Lock()


def index_state(index: dict | None = None, *, now: float | None = None) -> dict:
    """索引的**可信状态**（条数 / 站点总数 / 是否完整 / 多久以前拿的 / 失败页）。

    界面与接口都从这里取口径，别再各算一套 —— 2026-11-07 用户实测
    「分类显示的数字和右上角不符」「前一小时还在的 mod 现在消失了」，
    根因之一就是"列表用一份索引、数字用另一份分类缓存"，两边各说各话。
    """
    data = index or {}
    items = data.get("items") or []
    total = int(data.get("total") or len(items))
    stamp = float(now if now is not None else time.time())
    age = max(0.0, stamp - float(data.get("fetched_at") or 0))
    head_at = float(data.get("head_at") or 0)
    return {
        "items": len(items),
        "total": total,
        "complete": bool(data.get("complete", True)),
        "reused": int(data.get("reused") or 0),
        "failed_pages": list(data.get("failed_pages") or []),
        "fetched_at": float(data.get("fetched_at") or 0),
        "age": age,
        # 顶部增量刷新（只拉最新几页）的时间 —— 打开商城页就会做一次，见 head_refresh()
        "head_at": head_at,
        "head_age": max(0.0, stamp - head_at) if head_at else 0.0,
    }


def load_index(ports: Any, config: Any) -> dict:
    """读本地索引（读不到/坏了当空 —— 状态文件坏了只该导致"这次当没有"）。

    ⚠️ **还要比对字段版本号**（`STORE_SCHEMA`）：索引里存的是**归一化之后**的条目，
    口径一变旧缓存就会让新前端读到旧字段 —— 表现是"代码改了、界面没变"。
    对不上就当没有缓存，下次自动重建。
    """
    data = ports.files.read_json(index_path(config))
    if data.get("items") and int(data.get("schema") or 0) != STORE_SCHEMA:
        return {}
    return data


def index_age(ports: Any, config: Any) -> float:
    """这份索引距今多少秒（没有索引时等于"很久以前"）。"""
    return time.time() - float(load_index(ports, config).get("fetched_at") or 0)


def build_index(ports: Any, *, pages: int = 0, per_page: int = PAGE_MAX,
                timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None,
                progress: Progress = None, log: Logger | None = None) -> dict:
    """把所有 Mod 拉一遍（2026-11-07 实测站点 796 条 = 16 页 × 50）。

    **不 fail-fast**（项目既定规则）：某一页失败先**重试**（最多 `INDEX_PAGE_ATTEMPTS` 次），
    仍失败就记下来继续下一页，最后如实报"哪几页没拿到"并把自己标记成 `complete=False`。

    ⚠️ 为什么必须**重试 + 如实标记残缺**（2026-11-07 用户实测「前一小时还在的 mod
    现在消失了」）：线路抖一下少拿一页，旧实现把这份**残缺结果原样写进缓存**、界面还写着
    "索引就绪" ⇒ 用户看到的就是"Mod 凭空消失"，而且接下来一整天都不会再补。
    """
    by_id: dict[str, dict] = {}
    failed_pages: list[int] = []
    total = 0
    stalled = 0
    page = 1
    while True:
        result = None
        for attempt in range(1, INDEX_PAGE_ATTEMPTS + 1):
            try:
                result = catalog.list_mods(ports, page, per_page, timeout=timeout,
                                           cancel=cancel)
                break
            except Exception as exc:  # noqa: BLE001 —— 单页失败先重试，不中断整批
                _log(log, f"商城索引：第 {page} 页第 {attempt} 次失败（{exc}）")
                if attempt >= INDEX_PAGE_ATTEMPTS:
                    break
                time.sleep(0.6 * attempt)
        if result is None:
            failed_pages.append(page)
            if len(failed_pages) > 3:      # 连续多页都不行 ⇒ 网络确实不通，别再硬撑
                break
            page += 1
            continue
        total = result["total"] or total
        rows = result["items"]
        added = 0
        for row in rows:
            key = str(row.get("id") or "")
            if not key or key in by_id:
                continue          # 站点分页偶尔会跨页重复（记录在翻页期间被顶动）
            by_id[key] = row
            added += 1
        if progress:
            progress(f"已取 {len(by_id)}/{total or '?'} 个 Mod…")
        if not rows:
            break
        if rows and not added:
            # 一整页全是重复 ⇒ 再翻也不会有新东西（防"同一页反复返回"把循环卡死）
            stalled += 1
            if stalled >= 2:
                _log(log, f"商城索引：第 {page} 页全是重复条目，停止翻页")
                break
        else:
            stalled = 0
        if total and len(by_id) >= total:
            break
        if pages and page >= pages:
            break
        page += 1
    items = list(by_id.values())
    return {
        "items": items,
        "total": total or len(items),
        "failed_pages": failed_pages,
        # 完整 = 没有失败页、且拿到的条数不少于站点自报的总数
        "complete": not failed_pages and (not total or len(items) >= total),
        "fetched_at": time.time(),
    }


def ensure_index(ports: Any, config: Any, *, ttl: int = INDEX_TTL_SECONDS, force: bool = False,
                 cancel: Cancel = None, progress: Progress = None,
                 log: Logger | None = None) -> dict:
    """确保本地索引可用（新鲜就直接用；拉失败**静默回退旧缓存**）。

    返回的 dict 里带 `refreshed` / `reused_cache` / `reused` / `complete`，
    调用方据此告诉用户"这次到底刷新了没有"——旧实现"刷新失败也报索引就绪"，
    用户根本看不出自己看的是几天前的数据。

    ⚠️ **残缺结果不许覆盖完整缓存**（2026-11-07 修）：这次少拿了几页时，把旧缓存里
    缺的条目**补回来**（`records.merge_index_items`），并标记 `complete=False`；
    完整刷新才以这次为准（站点上真下架的条目该跟着消失）。
    """
    cached = load_index(ports, config)
    state = index_state(cached)
    # 残缺索引**缩短重试间隔**：这次少了一页，不该等一整天再补（用户正看着"少 77 个"的商城）。
    fresh_enough = ttl if state["complete"] else min(ttl, INDEX_INCOMPLETE_RETRY_SECONDS)
    if not force and cached.get("items") and state["age"] < fresh_enough:
        return {**cached, "refreshed": False, "reused_cache": False, "reused": 0}
    # 同一时刻只允许一次刷新在跑：全量构建要十几秒，期间商城页的**顶部增量刷新**必须先让开，
    # 否则两个线程读-改-写同一份缓存，后写的会把先写的条目吃掉。
    if not _INDEX_LOCK.acquire(blocking=False):
        if cached.get("items"):
            return {**cached, "refreshed": False, "reused_cache": False,
                    "reused": 0, "busy": True}
        raise StoreUnreachable(msg("store.index_refreshing"))
    try:
        try:
            fresh = build_index(ports, cancel=cancel, progress=progress, log=log)
        except Exception as exc:  # noqa: BLE001
            if cached.get("items"):
                _log(log, f"商城索引：刷新失败，先用上次缓存（{exc}）")
                return {**cached, "refreshed": False, "reused_cache": True, "reused": 0,
                        "error": str(exc)}
            raise
        fresh_items = fresh.get("items") or []
        if not fresh_items and cached.get("items"):
            _log(log, "商城索引：这次一条都没取到，保留上次缓存")
            return {**cached, "refreshed": False, "reused_cache": True, "reused": 0}
        items = fresh_items
        reused = 0
        if not fresh.get("complete") and cached.get("items"):
            items, reused = records.merge_index_items(fresh_items, cached["items"])
            if reused:
                _log(log, f"商城索引：这次只拿到 {len(fresh_items)} 条（站点 "
                          f"{fresh.get('total') or '?'} 条），已补回 {reused} 条旧索引")
        payload = {
            **fresh,
            "items": items,
            "total": max(int(fresh.get("total") or 0), len(items)),
            "complete": bool(fresh.get("complete")),
            "reused": reused,
        }
        write_index(ports, config, payload, log=log)
        return {**payload, "refreshed": True, "reused_cache": False}
    finally:
        _INDEX_LOCK.release()


def head_refresh(ports: Any, config: Any, *, pages: int = INDEX_HEAD_PAGES,
                 per_page: int = PAGE_MAX, timeout: int = REQUEST_TIMEOUT,
                 cancel: Cancel = None, log: Logger | None = None) -> dict:
    """**增量刷新**：只拉最上面几页，把新 Mod 并进本地索引，其余条目一条都不动。

    用户 2026-11-07：「刷新应该增量刷新，改成点开 mod 商城页就刷新最上面，
    停留 mod 商城页就继续刷新」。一页 50 条约 1 秒，比全量 16 页快一个数量级：
    打开商城先把"最近更新"的那批补进来；老条目不会变，没必要每次重拉
    （真正需要全量重建时仍由 ensure_index 按 TTL 负责）。

    fetched_at（全量刷新时间）**保持不动**，只写 head_at —— 顶部刷新不能把
    "这份索引该不该全量重建"的判据一起刷新掉，否则会永远不再全量核对。

    返回 ok/added/…；busy=True 表示正有一次全量刷新在跑（这次跳过即可）。
    """
    if not _INDEX_LOCK.acquire(blocking=False):
        return {"ok": False, "busy": True, "added": 0}
    try:
        cached = load_index(ports, config)
        if not cached.get("items"):
            return {"ok": False, "need_full": True, "added": 0}
        fetched: list[dict] = []
        total = int(cached.get("total") or 0)
        for page in range(1, max(1, int(pages)) + 1):
            result = catalog.list_mods(ports, page, per_page, timeout=timeout, cancel=cancel)
            total = result.get("total") or total
            fetched.extend(result.get("items") or [])
        before = {str(item.get("id") or "") for item in cached["items"]}
        merged, _ = records.merge_index_items(fetched, cached["items"])
        added = len({str(item.get("id") or "") for item in merged} - before)
        payload = {
            **cached,
            "items": merged,
            "total": max(total, len(merged)),
            "head_at": time.time(),
        }
        write_index(ports, config, payload, log=log)
        return {"ok": True, "added": added, **payload}
    finally:
        _INDEX_LOCK.release()


def write_index(ports: Any, config: Any, payload: dict, *,
                log: Logger | None = None) -> None:
    """把索引落盘（**调用方必须持 _INDEX_LOCK**）。

    只存"界面要用的字段"，不把整个 raw 塞进索引（几百条 raw 会让文件胖到几 MB）。
    写失败只记日志、不抛 —— 缓存写不进去不该让本次浏览失败。
    """
    slim = [{key: value for key, value in item.items() if key != "raw"}
            for item in (payload.get("items") or [])]
    try:
        ports.files.write_json(index_path(config), {**payload, "schema": STORE_SCHEMA,
                                                    "items": slim})
    except OSError as exc:  # noqa: BLE001
        _log(log, f"商城索引：缓存写入失败（{exc}）")


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        try:
            log(message)
        except Exception:  # noqa: BLE001 —— 日志函数不该影响主流程
            pass
