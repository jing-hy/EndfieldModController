# SPDX-License-Identifier: AGPL-3.0-only
"""香蕉网（GameBanana）适配：**认 Mod id、归一网站分类、解更新记录、这一版要下哪些文件**。

用户 2026-10-02 原话：「我还要对香蕉网做适配，你看看能不能看到网址是香蕉网，比如
https://gamebanana.com/mods/721442，就**拉取资源同时拉取一张图片**，然后**如果访问不上，
就弹窗提示无法访问，建议检查 vpn**」。

判据全在这里（接口层只把接口的原始对象拿回来）：
* `gamebanana_id` —— 只认 Mod 页面地址，`/dl/<文件id>` 是直链、不是页面；
* `category` —— 根分类只有三个，叶子 id 会增长，**不许硬编码叶子**；
* `updates` —— 更新记录 = 「这一版需要下什么」的权威来源（不是猜最新/最大）；
* `split_mod_files` —— 主包与配套小文件怎么挑（口径见函数文档）。
"""
from __future__ import annotations

import html as _html
import re
from typing import Any, Sequence

from ...messages import msg
from ...moddownload.constants import (
    AUX_FILE_MAX_BYTES,
    GAMEBANANA_PATH_RE,
    GAMEBANANA_ROOT_CATEGORIES,
    GAMEBANANA_SKINS_CHILDREN,
)

from . import ports as _ports


def gamebanana_id(ports: _ports.Ports, url: str) -> int | None:
    """认得香蕉网的 **Mod 页面**地址就返回 Mod id，否则 None。

    支持的形态（实测这两种都能在站点里复制到）：
      * `https://gamebanana.com/mods/721442`
      * `https://gamebanana.com/mods/download/721442`

    ⚠️ `https://gamebanana.com/dl/<文件id>` **不算** —— 那是文件直链，本来就指向文件，
    当普通链接下载即可；拿文件 id 去查 Mod API 只会 404，把好链接误报成"访问不上"。
    """
    _scheme, netloc, path = ports.naming.url_parts(url)
    host = str(netloc).lower()
    if host.startswith("www."):
        host = host[4:]
    if host != "gamebanana.com":
        return None
    match = GAMEBANANA_PATH_RE.match(path or "")
    return int(match.group(1)) if match else None


def _entity(value: Any) -> tuple[int, str]:
    """把 API 里 `{_idRow, _sName, …}` 那种分类对象拆成 `(id, 名字)`。

    不是对象（缺失 / null / 空字典）时返回 `(0, "")` —— 实测 UI 与 Other/Misc 类 Mod
    的 `_aSuperCategory` 就是这种"有键但没内容"的形态，别把它当成名字为空的分区。
    """
    if not isinstance(value, dict):
        return 0, ""
    try:
        ident = int(value.get("_idRow") or 0)
    except (TypeError, ValueError):
        ident = 0
    return ident, str(value.get("_sName") or "").strip()


def category(data: dict) -> dict:
    """从 ProfilePage 数据里取**网站分类**，返回可直接展示与存档的结构。

    返回 `{"id", "name", "super_id", "super_name", "root", "path"}`：
      * `root` = `Skins` / `UI` / `Other/Misc`（定不了就是 `""`，不猜）；
      * `path` = 给人看的完整路径，如 `Skins / Operators / Arcane`、`UI`。

    ⚠️ 这是**作者投稿时自己选的**分类，是辅助判据 —— 不拿它覆盖文件内容/ini 解析的结论
    （实例：RabbitFX 挂在 Other/Misc 里，但它其实是配套依赖）。
    """
    cat_id, cat_name = _entity(data.get("_aCategory"))
    sup_id, sup_name = _entity(data.get("_aSuperCategory"))

    root = (GAMEBANANA_ROOT_CATEGORIES.get(cat_id)
            or GAMEBANANA_ROOT_CATEGORIES.get(sup_id) or "")
    if not root and (cat_id in GAMEBANANA_SKINS_CHILDREN
                     or sup_id in GAMEBANANA_SKINS_CHILDREN):
        root = "Skins"

    parts: list[str] = []
    for value in (root, sup_name, cat_name):
        if value and value not in parts:
            parts.append(value)          # UI 类 Mod 的叶子名就是根名，这里天然去重
    return {
        "id": cat_id,
        "name": cat_name,
        "super_id": sup_id,
        "super_name": sup_name,
        "root": root,
        "path": " / ".join(parts),
    }

def _plain_text(value: str, limit: int = 400) -> str:
    """把更新说明的 HTML 压成一行纯文本（只用于在界面上展示"这一版改了什么"）。"""
    text = re.sub(r"<br\s*/?>", "\n", str(value or ""), flags=re.I)
    text = re.sub(r"</(?:p|li|ul|div)>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = _html.unescape(text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{2,}", " ", text)
    return text.strip()[:limit]


def updates(ports: _ports.Ports, mod_id: int, *, timeout: int = 25,
            cancel: Any = None) -> list[dict]:
    """取一个 Mod 的**更新记录**（最新在前）；取不到就返回空列表（绝不影响下载主流程）。

    实测（mod 690864，2026-10-04）：
        最新那条 update 的 `_aFileRowIds = [1813631, 1809855]`
        精确对应 `changescreens_182.zip`(957 MB 主包) + `_core_2.zip`(275 B 补丁)
    —— 这正是"最新版需要哪些资源"。而按"未归档里挑最新/最大"只是**猜**：
    作者把补丁单独挂着、或旧版包比新版大时就会挑错（本项目真踩过：下到 1.3.1 旧版，
    而必需的 `_Core.ini` 从来没被下载过）。

    单条记录的字段：`_idRow`(update id) / `_sVersion` / `_sName` / `_tsDateAdded` /
    `_sText`(HTML 说明) / `_aFileRowIds`(关联的文件 id) / `_aFiles`(作者随帖上传的文件)。
    """
    from ...moddownload.constants import Stopped

    try:
        data = ports.upstream.updates_payload(int(mod_id), timeout=timeout, cancel=cancel)
    except Stopped:
        raise                           # 用户点的暂停/终止，原样抛给上层
    except Exception:  # noqa: BLE001 —— **更新记录拿不到不该让整次下载失败**
        return []
    if not isinstance(data, dict):
        return []
    records: list[dict] = []
    for record in data.get("_aRecords") or []:
        if not isinstance(record, dict):
            continue
        try:
            record_id = int(record.get("_idRow") or 0)
        except (TypeError, ValueError):
            record_id = 0
        file_ids: list[int] = []
        for value in record.get("_aFileRowIds") or []:
            try:
                file_ids.append(int(value))
            except (TypeError, ValueError):
                continue
        records.append({
            "id": record_id,
            "version": str(record.get("_sVersion") or ""),
            "name": str(record.get("_sName") or ""),
            "added": int(record.get("_tsDateAdded") or 0),
            "text": _plain_text(record.get("_sText") or ""),
            "file_ids": file_ids,
            "files": [str(f.get("_sFile") or "") for f in (record.get("_aFiles") or [])
                      if isinstance(f, dict)],
        })
    # 最新在前（`_aRecords` 本来就是，但别依赖这个隐含顺序）
    records.sort(key=lambda item: item["added"], reverse=True)
    return records

def split_mod_files(files: list[dict],
                    required_ids: Sequence[int] | None = None) -> tuple[dict | None, list[dict]]:
    """从文件列表里挑出**主包**，并把**需要一起下的其它文件**返回。

    优先口径（用户 2026-10-04 要求）—— *required_ids* = **最新更新记录里列出的文件 id**：
    给了它就**只认这些**（"这一版需要什么就下什么"），主包 = 其中最大的那个，
    其余全部作为配套一起下。这比"猜"准确：作者把补丁单独挂着时不会再漏，
    也不会把同页面**别的模块**的大包（例如同页的 CharacterChange 86 MB）顺手拖下来。

    退回口径（没有更新记录的老 Mod / 更新接口取不到时）：
    * **主包** = 未归档的中**最新**那个（按 `_tsDateAdded`）——
      不能取"列表第一个"：API 的 `_aFiles` **不是**按时间排的，
      实测那个 Mod 把 1.3.1(86 MB) 排在 1.8.2(957 MB) 前面，取第一个就下到了旧版。
    * **配套** = 其余未归档的**小文件**（< 2 MB），下载完主包后自动一起下。
    """
    live = [f for f in files if not f.get("archived")]
    pool = live or list(files)
    if not pool:
        return None, []
    if required_ids:
        wanted = {int(value) for value in required_ids}
        picked = [f for f in pool if f.get("id") in wanted]
        if picked:
            main = max(picked, key=lambda f: (f.get("size") or 0))
            return main, [f for f in picked if f is not main]
    big = [f for f in pool if not f.get("aux")]
    main_pool = big or pool
    main = max(main_pool, key=lambda f: (f.get("added") or 0, f.get("size") or 0))
    aux = [f for f in pool if f is not main and f.get("aux")]
    return main, aux


def files_from_profile(data: dict) -> list[dict]:
    """把 ProfilePage 的 `_aFiles` + `_aArchivedFiles` 归一成"可下载的文件"列表。

    三个字段是**判据依赖**、不能丢：`id`（与更新记录的 `_aFileRowIds` 对上）、
    `added`（`_aFiles` 不按时间排，只能靠它挑最新）、`aux`（配套小文件，主包缺它不工作）。
    """
    files: list[dict] = []
    for entry in list(data.get("_aFiles") or []) + list(data.get("_aArchivedFiles") or []):
        link = entry.get("_sDownloadUrl") or ""
        if not link:
            continue
        size = int(entry.get("_nFilesize") or 0)
        files.append({
            # ⚠️ **文件 id 必须带上**（2026-10-04）：更新记录的 `_aFileRowIds` 就是靠它
            # 和这里对上的 —— 有了它才能按"最新版需要哪些资源"精确下载。
            "id": int(entry.get("_idRow") or 0),
            "file": entry.get("_sFile") or "",
            "size": size,
            "url": link,
            # ⚠️ **必须带上时间戳**（2026-10-03 修）：API 的 `_aFiles` **不是**按时间排的，
            # 之前"取第一个未归档的"会挑到旧版 —— 实测那个 Mod 的列表是
            # 1.3.1(86MB) / _core_2 / _core_ffd68 / 1.8.2(957MB)，取第一个就下了 1.3.1。
            "added": int(entry.get("_tsDateAdded") or 0),
            # 配套小文件（作者单独发的 `_Core.ini` 这类）：主包缺它不工作。
            "aux": bool(entry.get("_nFilesize") is not None and size < AUX_FILE_MAX_BYTES),
            "version": entry.get("_sVersion") or "",
            "archived": bool(entry.get("_bIsArchived")),
        })
    return files


def cover_url(data: dict) -> str:
    """封面图地址（优先 530×90 的缩略图，没有就退回原图）。"""
    for image in ((data.get("_aPreviewMedia") or {}).get("_aImages") or []):
        base = (image.get("_sBaseUrl") or "").rstrip("/")
        name = image.get("_sFile530") or image.get("_sFile220") or image.get("_sFile")
        if base and name:
            return f"{base}/{name}"
    return ""


def required_from_latest(updates: list[dict], files: list[dict]) -> tuple[dict, list[int], list[int]]:
    """从最新更新记录里取"这一版要下哪些"：返回 `(最新记录, 能对上, 对不上)`。

    ⚠️ 映射不到的（作者已删/归档）要**如实记下来**，别静默当没有。
    """
    if not updates:
        return {}, [], []
    latest = updates[0]
    known = {f["id"] for f in files}
    wanted = [int(value) for value in latest.get("file_ids") or []]
    return latest, [fid for fid in wanted if fid in known], \
        [fid for fid in wanted if fid not in known]

_PROFILE_CACHE: dict[int, tuple[float, dict]] = {}
_PROFILE_CACHE_TTL = 180.0


def profile(ports: _ports.Ports, mod_id: int, *, timeout: int = 25,
            cancel: Any = None) -> dict:
    """取一个 Mod 的元数据（含真实下载直链与封面图），带 3 分钟进程内短缓存。

    访问不上时抛 `GameBananaUnreachable` —— **这条是给用户看的**（"检查 VPN"），
    所以不要把底层异常原样丢出去。用户点的暂停/终止则**原样抛**（那不是网络错误）。
    """
    import time

    from ...moddownload.constants import Stopped

    from .errors import GameBananaUnreachable

    mid = int(mod_id)
    now = time.monotonic()
    cached = _PROFILE_CACHE.get(mid)
    if cached is not None and (now - cached[0]) < _PROFILE_CACHE_TTL:
        return dict(cached[1])

    try:
        data = ports.upstream.profile_payload(mid, timeout=timeout, cancel=cancel)
    except Stopped:
        raise
    except Exception as exc:  # noqa: BLE001 —— 网络层各种异常统一成"访问不上"
        raise GameBananaUnreachable(str(exc)) from exc
    if not isinstance(data, dict):
        raise GameBananaUnreachable(msg("moddl.gamebanana_invalid_payload"))

    files = files_from_profile(data)
    if not files:
        raise GameBananaUnreachable(msg("moddl.gamebanana_no_downloadable_file"))

    # 更新记录拿不到不该让整次下载失败（`updates` 已经吞掉所有异常）
    try:
        records = updates(ports, mid, cancel=cancel)
    except Exception:  # noqa: BLE001 —— 含用户暂停：这里不接管，后面照常回传
        records = []
    latest, required_ids, missing = required_from_latest(records, files)

    result = {
        "mod_id": int(data.get("_idRow") or mid),
        "name": data.get("_sName") or "",
        "game": ((data.get("_aGame") or {}).get("_sName")) or "",
        "author": ((data.get("_aSubmitter") or {}).get("_sName")) or "",
        "version": data.get("_sVersion") or "",
        "likes": int(data.get("_nLikeCount") or 0),
        "page": data.get("_sProfileUrl") or f"https://gamebanana.com/mods/{mid}",
        "cover": cover_url(data),
        "category": category(data),
        "files": files,
        "latest_update": latest,
        "required_ids": required_ids,
        "required_missing": missing,
    }
    if len(_PROFILE_CACHE) > 256:
        _PROFILE_CACHE.clear()
    _PROFILE_CACHE[mid] = (now, result)
    return dict(result)

def cover_name(ports: _ports.Ports, url: str) -> str:
    """封面落盘名：`cover_ +` 从 URL 推出来的文件名；没有后缀就补 `.jpg`。

    与普通下载共用同一条取名判据（`urls.file_name_from`），不另抄一份。
    """
    from . import urls as _urls

    name = "cover_" + _urls.file_name_from(ports, url)
    return name if _urls.suffix_of(name) else name + ".jpg"


def download_cover(ports: _ports.Ports, url: str, dest_dir: Any, *,
                   timeout: int = 25, cancel: Any = None) -> Any:
    """封面图：取一张（可选），**失败/叫停一律 None** —— 图只是锦上添花，不该让任务失败。"""
    return ports.upstream.download_cover(url, dest_dir, name=cover_name(ports, url),
                                         timeout=timeout, cancel=cancel)
