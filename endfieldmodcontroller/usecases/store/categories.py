# SPDX-License-Identifier: AGPL-3.0-only
"""分类树（根分类 + 角色名单）+ 一周缓存 + 失败静默回退。

役色的取法（照 JASM 的启发式）：顶级 → 取条目最多的那个（Skins）→ 它的子分类里再挑还有下层的
（Operators）→ 再下一层就是角色（实测 32 个，带 `_nItemCount`）。不硬编码任何角色 id：
新角色是站点数据增长出来的，硬编码必然过期。

⚠️ 分类端点的两个坑（都实测踩过）：① 必须带 `_sSort` 与 `_nPerpage`，只传 `_idGameRow` 会回
`INPUT_ERRORS`；② 返回的是**裸数组**，不是列表端点那种 `{_aMetadata,_aRecords}` 壳。
"""
from __future__ import annotations

import time
from typing import Any, Callable

from ...store.constants import (CATEGORIES_TTL_SECONDS, ENDFIELD_GAME_ID,
                                OPERATORS_CATEGORY_ID, PAGE_MAX, REQUEST_TIMEOUT,
                                ROOT_NAMES_ZH, SKINS_CATEGORY_ID, STORE_SCHEMA)
from ...store.paths import categories_path
from . import names, records
from .ports import Cancel


def _category_row(row: dict, *, with_sub: bool = False) -> dict:
    """分类记录 → 界面用的形状（`Mod/Categories` 的字段与列表端点**完全不同**）。"""
    item = {
        "id": records._int(row.get("_idRow")),
        "name": records._name_of(row),
        "count": records._int(row.get("_nItemCount")),
    }
    if with_sub:
        item["sub"] = records._int(row.get("_nCategoryCount"))
    return item


def _category_page(ports: Any, params: dict, *, timeout: int, cancel: Cancel) -> list[dict]:
    """拉一页分类（不够 50 条就说明到底了）。

    ⚠️ 实测（第一版就踩到、探针一跑现形）：`Mod/Categories` **必须带 `_sSort` 与
    `_nPerpage`** —— 只传 `_idGameRow` 会回 `INPUT_ERRORS`。`_nPerpage` 同样受 50 上限，
    所以这里按"返回条数不足一页"判结束，而不是依赖站点给总数（它返回的是裸数组，没有 `_aMetadata`）。
    """
    rows: list[dict] = []
    for page in range(1, 4):        # 实测角色 32 个（50/页够）；留 3 页余量，不硬编码条数
        data = ports.http.get(
            "Mod/Categories",
            {**params, "_sSort": "a_to_z", "_nPerpage": PAGE_MAX, "_nPage": page},
            timeout=timeout, cancel=cancel)
        batch = records.raw_records(data)
        rows.extend(batch)
        if len(batch) < PAGE_MAX:
            break
    return rows


def categories(ports: Any, *, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> dict:
    """根分类 + 角色名单（商城的两个下拉框）。"""
    roots = [{**_category_row(row), "name_zh": ROOT_NAMES_ZH.get(records._name_of(row),
                                                                  records._name_of(row))}
             for row in _category_page(ports, {"_idGameRow": ENDFIELD_GAME_ID},
                                       timeout=timeout, cancel=cancel)]
    children = [_category_row(row, with_sub=True)
                for row in _category_page(ports,
                                          {"_idCategoryRow": SKINS_CATEGORY_ID,
                                           "_bShowEmpty": "true"},
                                          timeout=timeout, cancel=cancel)]
    group_id = next((row["id"] for row in children
                     if row["sub"] > 0 and row["id"] == OPERATORS_CATEGORY_ID),
                    next((row["id"] for row in sorted(children, key=lambda r: r["count"],
                                                      reverse=True)
                          if row["sub"] > 0), 0))
    characters: list[dict] = []
    if group_id:
        characters = [
            # `name` 保留香蕉网原文（后端筛选用的就是它），`name_zh` 给界面显示
            {**_category_row(row), "id": records._int(row.get("_idRow")),
             "name_zh": names.chinese_character(ports, records._name_of(row))}
            for row in _category_page(ports, {"_idCategoryRow": group_id, "_bShowEmpty": "true"},
                                      timeout=timeout, cancel=cancel)
            if records._int(row.get("_nItemCount")) > 0
        ]
    return {
        "schema": STORE_SCHEMA,
        "roots": roots,
        # 排序仍按**英文名**（站点原文）：中文名要另查拼音表，而英文名本身稳定，
        # 排出来对用户一样是有序的。
        "characters": sorted(characters, key=lambda row: row["name"].lower()),
        "fetched_at": time.time(),
    }


def load_categories(ports: Any, config: Any, *, ttl: int = CATEGORIES_TTL_SECONDS,
                    force: bool = False, timeout: int = REQUEST_TIMEOUT,
                    cancel: Cancel = None, log: Callable[[str], None] | None = None) -> dict:
    """分类树（带缓存 + 失败静默回退，与 `alerts.load_document` 同一惯例）。

    ⚠️ 缓存**也要比 `STORE_SCHEMA`**：分类树有自己的缓存文件，字段口径同样会变
    （2026-10-07 给角色加 `name_zh` 中文名时就漏了它 —— 索引那边改了、界面却还是英文，
    因为读的是分类树的旧缓存）。
    """
    cached = ports.files.read_json(categories_path(config))
    fresh = (bool(cached.get("roots"))
             and int(cached.get("schema") or 0) == STORE_SCHEMA
             and (time.time() - float(cached.get("fetched_at") or 0)) < ttl)
    if fresh and not force:
        return cached
    try:
        data = categories(ports, timeout=timeout, cancel=cancel)
    except Exception as exc:  # noqa: BLE001 —— 拿不到分类不该让整个商城不可用
        if cached.get("roots") and int(cached.get("schema") or 0) == STORE_SCHEMA:
            _log(log, f"商城：分类树拉取失败，先用上次缓存（{exc}）")
            return cached
        raise
    try:
        ports.files.write_json(categories_path(config), data)
    except OSError as exc:  # noqa: BLE001 —— 缓存写不进去不影响本次使用
        _log(log, f"商城：分类树缓存写入失败（{exc}）")
    return data


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        try:
            log(message)
        except Exception:  # noqa: BLE001 —— 日志函数不该影响主流程
            pass
