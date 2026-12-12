# SPDX-License-Identifier: AGPL-3.0-only
"""三个列表端点的**顺序与参数**（浏览 / 最新 / 搜索）。

三条硬约束都是 2026-10-07 实测出来的，错了就是整页 400（见 `store/constants.py` 模块头）：
`Mod/Index` 能翻大页但**完全不支持排序**；`Subfeed` 是**唯一能排序**的（每页固定 15）；
`Search` 限定游戏只能用 `_idGameRow`、搜索词不能为空。

这里只决定"打哪个端点、带哪些参数、结果怎么归一化"；真正发请求走 `Http` 端口。
"""
from __future__ import annotations

from typing import Any

from ...messages import msg
from ...store.constants import (ENDFIELD_GAME_ID, PAGE_MAX, REQUEST_TIMEOUT,
                                SUBFEED_PER_PAGE)
from ...store.errors import StoreBadRequest
from . import names, records
from .ports import Cancel


def list_mods(ports: Any, page: int = 1, per_page: int = PAGE_MAX, category: int = 0,
              *, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> dict:
    """按游戏（可再按分类）翻页 —— 商城的"浏览全部"。

    ⚠️ **不支持排序**：实测 `_sSort` 传任何值都 400、`_sOrder` 被静默忽略
    （返回顺序与不加时逐字节相同）。所以排序一律在本地做（见 `records.sort_items`）。
    """
    per_page = max(1, min(int(per_page or PAGE_MAX), PAGE_MAX))
    params: dict[str, Any] = {
        "_nPage": max(1, int(page or 1)),
        "_nPerpage": per_page,
        "_aFilters[Generic_Game]": ENDFIELD_GAME_ID,
    }
    if category:
        params["_aFilters[Generic_Category]"] = int(category)
    data = ports.http.get("Mod/Index", params, timeout=timeout, cancel=cancel)
    character_zh = names.resolver(ports)
    return {
        "items": [records.normalize(row, character_zh=character_zh)
                  for row in records.raw_records(data)],
        "total": records.meta_count(data),
        "page": max(1, int(page or 1)),
        "per_page": per_page,
        "source": "index",
    }


def list_recent(ports: Any, page: int = 1, sort: str = "new",
                *, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> dict:
    """最新 / 最近更新 —— **唯一能排序**的端点（每页固定 15，传什么都改不了）。"""
    sort = sort if sort in ("new", "updated", "default") else "new"
    data = ports.http.get(
        f"Game/{ENDFIELD_GAME_ID}/Subfeed",
        {
            "_nPage": max(1, int(page or 1)),
            "_csvModelInclusions": "Mod",   # 不加这句会混进 Question / Tool（实测 1165 vs 707）
            "_sSort": sort,
        },
        timeout=timeout, cancel=cancel)
    character_zh = names.resolver(ports)
    return {
        "items": [records.normalize(row, character_zh=character_zh)
                  for row in records.raw_records(data)],
        "total": records.meta_count(data),
        "page": max(1, int(page or 1)),
        "per_page": SUBFEED_PER_PAGE,
        "source": f"subfeed:{sort}",
    }


def search(ports: Any, query: str, order: str = "best_match", page: int = 1,
           *, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> dict:
    """关键词搜索。

    * 限定游戏**只能用 `_idGameRow`**（实测 `_aFilters[Generic_Game]` 在这儿无效，结果不变）；
    * `_sOrder` 只认 best_match / popularity / date / udate，别的值直接 400；
    * `_sSearchString` 必填（空值 400）—— 所以这里先判空，别把无效请求发出去。
    """
    text = str(query or "").strip()
    if not text:
        raise StoreBadRequest(msg("store.search_query_empty"))
    order = order if order in ("best_match", "popularity", "date", "udate") else "best_match"
    data = ports.http.get(
        "Util/Search/Results",
        {
            "_sSearchString": text,
            "_sModelName": "Mod",
            "_sOrder": order,
            "_nPage": max(1, int(page or 1)),
            "_idGameRow": ENDFIELD_GAME_ID,
            # 实测：`_csvFields` 决定"在哪些字段里匹配"（传 name 时命中数 41→34），
            # 所以照抄社区实现（pybanana）的默认值，否则会漏结果。
            "_csvFields": "name,description,article,attribs,studio,owner,credits",
        },
        timeout=timeout, cancel=cancel)
    character_zh = names.resolver(ports)
    return {
        "items": [records.normalize(row, character_zh=character_zh)
                  for row in records.raw_records(data)],
        "total": records.meta_count(data),
        "page": max(1, int(page or 1)),
        "per_page": SUBFEED_PER_PAGE,
        "source": f"search:{order}",
    }
