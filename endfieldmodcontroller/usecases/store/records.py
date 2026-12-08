# SPDX-License-Identifier: AGPL-3.0-only
"""把香蕉网的原始记录**归一化成界面直接能用的形状**，以及本地的排序 / 计数 / 合并。

全是纯函数（不碰网络、不碰文件、不碰时间），所以可以直接单测；
唯一需要"问外部"的是角色中文名，由调用方注入 `character_zh`（见 `names.resolver`）。

为什么字段口径要死死钉住（2026-10-07 一天内连踩三次）：站点三个列表端点的字段**不一样**
（`Mod/Index` 有 `_tsDateUpdated`、`Subfeed`/`Search` 没有；`Mod/ProfilePage` 不回 `_bHasFiles`），
归一化一旦改口径，磁盘上的旧缓存就会让新前端读到旧字段 —— 所以改这里就要 +1 `STORE_SCHEMA`。
"""
from __future__ import annotations

import re
from typing import Any, Callable, Iterable, Sequence

from ...store.constants import NSFW_VISIBILITY, ROOT_NAMES_ZH, THUMB_KEYS


def raw_records(data: Any) -> list[dict]:
    """从列表端点响应里取记录数组（**分类端点返回裸数组**，所以两种都要认）。

    实测踩过：照列表解析器写分类端点，会得到一堆空对象（下拉框里全是空白项）。
    """
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)]
    if isinstance(data, dict):
        rows = data.get("_aRecords")
        if isinstance(rows, list):
            return [row for row in rows if isinstance(row, dict)]
    return []


def meta_count(data: Any) -> int:
    """站点自报的总条数（列表端点才有；分类端点是裸数组，返回 0）。"""
    if isinstance(data, dict):
        try:
            return int((data.get("_aMetadata") or {}).get("_nRecordCount") or 0)
        except (TypeError, ValueError):
            return 0
    return 0


def _int(value: object) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _name_of(value: object) -> str:
    return str((value or {}).get("_sName") or "").strip() if isinstance(value, dict) else ""


def preview_image(raw: dict) -> dict:
    """取第一张预览图（可能就是封面）。返回原始 dict，交给 `thumb_url()` 挑尺寸。"""
    images = ((raw or {}).get("_aPreviewMedia") or {}).get("_aImages") or []
    for image in images:
        if isinstance(image, dict) and (image.get("_sBaseUrl") or "").strip():
            return image
    return {}


def thumb_url(image: dict, prefer: Sequence[str] = THUMB_KEYS) -> str:
    """按降级链拼缩略图 URL；全都没有才回退原图（实测确有这种图）。"""
    base = str((image or {}).get("_sBaseUrl") or "").strip().rstrip("/")
    if not base:
        return ""
    for key in tuple(prefer) + ("_sFile",):
        name = str(image.get(key) or "").strip()
        if name:
            return f"{base}/{name}"
    return ""


def is_nsfw(raw: dict) -> bool:
    """内容分级判据：`_sInitialVisibility == "hide"`（JASM 用同一条）。

    `_bHasContentRatings` 作为旁证 —— 列表里两个字段都有，所以**不需要额外请求**。
    注意这是"标出来给用户看"的信息，不是"过滤掉"的依据（本程序用户的库里本来就有 18+）。
    """
    if not isinstance(raw, dict):
        return False
    if str(raw.get("_sInitialVisibility") or "").strip().lower() == NSFW_VISIBILITY:
        return True
    return bool(raw.get("_bHasContentRatings"))


def normalize(raw: dict, *, character_zh: Callable[[str], str]) -> dict:
    """把列表记录归一化成界面直接可用的形状（三个端点的字段差异在这里抹平）。

    `character_zh` 由调用方注入（`names.resolver(ports)`）：这里不 import 角色表，
    否则这道纯函数就得认识 `core` 与 `aliases` 端口，单测也得多铺一层。
    """
    image = preview_image(raw)
    root = _name_of(raw.get("_aRootCategory"))
    sub = _name_of(raw.get("_aSubCategory"))
    added = _int(raw.get("_tsDateAdded"))
    # ⚠️ `Mod/Index` 有 `_tsDateUpdated`，`Subfeed` / `Search` **没有** —— 用 modified 兜底，
    #    否则"最近更新"排序在最新页签下会整列是 0。
    updated = _int(raw.get("_tsDateUpdated")) or _int(raw.get("_tsDateModified"))
    mod_id = _int(raw.get("_idRow"))
    return {
        "id": mod_id,
        "model": str(raw.get("_sModelName") or "Mod"),
        "name": str(raw.get("_sName") or "").strip(),
        "url": str(raw.get("_sProfileUrl") or f"https://gamebanana.com/mods/{mod_id}"),
        "author": _name_of(raw.get("_aSubmitter")),
        "author_url": str((raw.get("_aSubmitter") or {}).get("_sProfileUrl") or "")
        if isinstance(raw.get("_aSubmitter"), dict) else "",
        "added": added,
        "updated": updated,
        "likes": _int(raw.get("_nLikeCount")),
        "views": _int(raw.get("_nViewCount")),
        "posts": _int(raw.get("_nPostCount")),
        "version": str(raw.get("_sVersion") or "").strip(),
        "root_category": root,
        "root_category_zh": ROOT_NAMES_ZH.get(root, root),
        "character": sub,
        "character_zh": character_zh(sub),
        "category_path": " / ".join(part for part in (root, sub) if part),
        "category_path_zh": " / ".join(
            part for part in (ROOT_NAMES_ZH.get(root, root), character_zh(sub)) if part),
        "has_files": bool(raw.get("_bHasFiles")),
        "obsolete": bool(raw.get("_bIsObsolete")),
        "nsfw": is_nsfw(raw),
        # ⚠️ **列表用小档、详情才用大档**（2026-10-07 实测定的口径）：
        # 这台机器到 `images.gamebanana.com` 只有约 **9 KB/s**（530 档 56 KB 要 5.9 秒一张、
        # 800 档 10.4 秒），而列表一屏就是十几张 —— 用大档等于打开商城先等一分多钟。
        # 小档 220（13.5 KB）配"只加载视口内的图"，首屏才秒级；点开详情再换大档（用户主动等）。
        "thumb": thumb_url(image, ("_sFile220", "_sFile100", "_sFile")),
        "thumb_big": thumb_url(image, ("_sFile530", "_sFile800", "_sFile")),
        # 100 档（3.9 KB）单独留一份：在 9 KB/s 的网速下它约 1~2 秒就能到，
        # 先用它把格子填上、再把 220 档换进来 —— 用户看到的是"图很快出现、然后变清晰"。
        "thumb_tiny": thumb_url(image, ("_sFile100", "_sFile220", "_sFile")),
        # 原始记录留着：详情弹窗、更新判定、将来加字段都不用再打一次请求。
        "raw": raw,
    }


def sort_items(items: Iterable[dict], key: str = "updated") -> list[dict]:
    """本地排序 —— 服务端只给"最新/最近更新"，点赞/浏览排行只能自己排。"""
    rows = list(items)
    if key == "likes":
        return sorted(rows, key=lambda item: item.get("likes") or 0, reverse=True)
    if key == "views":
        return sorted(rows, key=lambda item: item.get("views") or 0, reverse=True)
    if key == "added":
        return sorted(rows, key=lambda item: item.get("added") or 0, reverse=True)
    return sorted(rows, key=lambda item: item.get("updated") or item.get("added") or 0,
                  reverse=True)


def category_counts(items: Iterable[dict], *, nsfw: str = "blur") -> dict:
    """按**本地索引**数根分类 / 角色各有多少条（与列表筛选同一份数据、同一条 nsfw 口径）。

    ⚠️ 这就是"分类数字和右上角不符"的修法：原先数字取站点 `Mod/Categories` 的
    `_nItemCount`（分类树自己一份缓存、TTL 一周），而列表取本地索引（TTL 一天，
    刷新失败还会更旧）—— 两个来源、两个时间点，用户点「皮肤」看到 744、列表却只有 666。
    现在数字从**列表用的那份索引**里数：标签上写的数 == 点进去看到的条数，
    索引再旧、再不完整也自洽（索引缺了谁，数字也一起少，不会互相打脸）。
    """
    roots: dict[str, int] = {}
    characters: dict[str, int] = {}
    total = 0
    hide = str(nsfw or "").strip().lower() == "hide"
    for item in items or []:
        if not isinstance(item, dict):
            continue
        if hide and item.get("nsfw"):
            continue
        total += 1
        root = str(item.get("root_category") or "").strip()
        if root:
            roots[root] = roots.get(root, 0) + 1
        character = str(item.get("character") or "").strip()
        if character:
            characters[character] = characters.get(character, 0) + 1
    return {"total": total, "roots": roots, "characters": characters}


def merge_index_items(fresh: Iterable[dict], cached: Iterable[dict]) -> tuple[list[dict], int]:
    """按 id 合并两份索引：**这次拿到的优先、旧缓存补齐**。返回 (合并结果, 补进来的条数)。

    只该用于"这次没取全"的场合（见 `index.ensure_index`）：少一页不能等于"用户眼前那批 Mod
    消失了"。完整刷新时不合并 —— 站点上真的删掉的条目该跟着消失。
    """
    seen: set[str] = set()
    merged: list[dict] = []
    reused = 0
    for source, from_cache in ((fresh, False), (cached, True)):
        for item in source or []:
            if not isinstance(item, dict):
                continue
            key = str(item.get("id") or "")
            if not key or key in seen:
                continue
            seen.add(key)
            merged.append(item)
            if from_cache:
                reused += 1
    return merged, reused


def plain_text(value: str, limit: int = 600) -> str:
    """把详情里的 HTML 压成可显示的一行文本（与 `moddl._plain_text` 同一口径）。"""
    import html as _html

    text = re.sub(r"<br\s*/?>", "\n", str(value or ""), flags=re.I)
    text = re.sub(r"</(?:p|li|ul|div|h\d)>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = _html.unescape(text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()[:limit]
