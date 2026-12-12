# SPDX-License-Identifier: AGPL-3.0-only
"""单个 Mod 的详情：瘦查询字段白名单、失败回退、文件排序、四档预览图。

⚠️ `_csvProperties` 白名单里**写错一个字段名，整个请求 400**（实测），所以失败要退回
全量 `/ProfilePage`（那条路不认这个参数，因此永远可用）——站内 Idea #7264 里另一个
管理器作者踩的正是同一件事。
"""
from __future__ import annotations

from typing import Any

from ...messages import msg
from ...store.constants import CSV_PROPERTIES, REQUEST_TIMEOUT
from ...store.errors import StoreBadRequest, StoreUnreachable
from . import names, records
from .ports import Cancel


def detail(ports: Any, mod_id: int, *, timeout: int = REQUEST_TIMEOUT,
           cancel: Cancel = None) -> dict:
    """单个 Mod 的详情（含完整文件列表）。

    走 `Mod/<id>?_csvProperties=…`：实测比 `/ProfilePage` 小一个量级（0.7~4.9 KB vs 14.5 KB）。
    """
    try:
        data = ports.http.get(f"Mod/{int(mod_id)}",
                              {"_csvProperties": ",".join(CSV_PROPERTIES)},
                              timeout=timeout, cancel=cancel)
    except StoreBadRequest:
        # 字段白名单漂移（站内 Idea #7264 就是别人踩到的同一件事）——退回全量接口。
        data = ports.http.get(f"Mod/{int(mod_id)}/ProfilePage", {},
                              timeout=timeout, cancel=cancel)
    if not isinstance(data, dict):
        raise StoreUnreachable(msg("store.detail_not_object"))

    files: list[dict] = []
    for entry in data.get("_aFiles") or []:
        if not isinstance(entry, dict):
            continue
        link = str(entry.get("_sDownloadUrl") or "")
        if not link:
            continue
        files.append({
            "id": records._int(entry.get("_idRow")),
            "name": str(entry.get("_sFile") or ""),
            "size": records._int(entry.get("_nFilesize")),
            "added": records._int(entry.get("_tsDateAdded")),
            "downloads": records._int(entry.get("_nDownloadCount")),
            "url": link,
            "md5": str(entry.get("_sMd5Checksum") or ""),
            "version": str(entry.get("_sVersion") or ""),
            "archived": bool(entry.get("_bIsArchived")),
            "av": str(entry.get("_sAvResult") or ""),
        })
    files.sort(key=lambda row: row["added"], reverse=True)

    # ── 全部预览图（详情页要横向铺开，用户 2026-10-07：「预览图要更多」）────────
    # 每条给四档：`full`=原图（灯箱）、`big`=800/530（大图）、
    #            `preview`=530/800/220（详情页那一排横向预览，**不许用 100px**）、
    #            `thumb`=530/220/100（列表卡片，实在没有才落到 100px）。
    # ⚠️ 各尺寸都可能缺（实测同一 Mod 的第 2、3 张截图只有 100px 那档）⇒ 逐级回退。
    # ⚠️ 2026-11-08 用户实测：「详情页除了第一张以外都很模糊，点开又清晰」——
    #    因为详情那一排原先用 `thumb`，而那些图只有 `100-90_` 那一档（100px 放大到 200px 宽）。
    #    现在详情单独用 `preview`：530 → 800 → 220 → 原图，**永远不拿 100px 去撑大图**。
    images: list[dict] = []
    for image in ((data.get("_aPreviewMedia") or {}).get("_aImages") or []):
        if not isinstance(image, dict):
            continue
        base = str(image.get("_sBaseUrl") or "").strip().rstrip("/")
        if not base or not str(image.get("_sFile") or "").strip():
            continue

        def _pick(*keys: str) -> str:
            for key in keys:
                name = str(image.get(key) or "").strip()
                if name:
                    return f"{base}/{name}"
            return ""

        images.append({
            "full": f"{base}/{str(image.get('_sFile')).strip()}",
            "big": _pick("_sFile800", "_sFile530", "_sFile"),
            # 详情页那一排预览图：从 530 开始，往下也只到 220，最后才用原图兜底；
            # 100px 那档**只给列表卡片**（放大到 200px 宽必然糊）。
            "preview": _pick("_sFile530", "_sFile800", "_sFile220", "_sFile"),
            "thumb": _pick("_sFile530", "_sFile220", "_sFile100", "_sFile"),
        })

    item = records.normalize(data, character_zh=names.resolver(ports))
    # ⚠️ 2026-11-08 用户实测：「详情页下载键都是灰的，点不了」。
    # 根因：`Mod/ProfilePage` **不回 `_bHasFiles`**（实测 raw._bHasFiles = None），
    # 而 `normalize()` 的 has_files 只读这个字段 ⇒ 详情页恒为 False ⇒ 前端
    # `:disabled="!!queued[detail.id] || !detail.has_files"` 永远禁用按钮。
    # 详情接口**本来就带着完整的 `_aFiles` 列表**（我们顺手还排了序），
    # 所以这里直接按"有没有可下载文件"重新判一次，不再依赖那个可能缺失的布尔字段。
    item["has_files"] = bool(files) or bool(item.get("has_files"))
    item.update({
        "description": records.plain_text(data.get("_sText") or ""),
        "summary": str(data.get("_sDescription") or "").strip(),
        "downloads": records._int(data.get("_nDownloadCount")),
        "license": records.plain_text(data.get("_sLicense") or "", limit=160),
        "files": files,
        "latest_file": files[0] if files else None,
        "images": images,
    })
    return item
