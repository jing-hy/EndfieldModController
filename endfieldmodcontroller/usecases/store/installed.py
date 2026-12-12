# SPDX-License-Identifier: AGPL-3.0-only
"""商城卡片的「已安装」判据：**以库里现在有什么为准**（纯判断，不碰 IO）。

用户 2026-12-12 原话：「商城中显示已下载似乎不是依靠现有库中 mod 搜索而是依靠曾经下载搜索，
这个要改成依靠库中现有搜索，可以在启动和 mod 库变更时刷新一份库中 mod 列表」。

旧判据只认下载时写下的来源记录（`mod.meta.json` 的 source/source_id、`download-info.json`
的页面地址）—— 那是"我曾经下载过"的证据；用户手动整理、改名、或早期版本下进来的那批
就永远标不出来。现在改成"这份 Mod 现在**在不在库里**"：

  ① 先按香蕉网 Mod id（来源记录里有就直接对上，最准）；
  ② 再按**规范化名字**（大小写 / 空格 / 标点都不算）与商城里那条的标题或库里那份的
     目录名、sidecar 标题、下载信息里的标题比对。

名字表由接口层翻译成 `{"规范化名": 行}`（本模块只认字符串），所以这里零 IO、可单测。
"""
from __future__ import annotations

import re
from typing import Any, Callable, Iterable

from .updates import parse_download_time


def name_key(value: Any) -> str:
    """跨来源的名字比对键：**只留小写字母、数字与汉字**（空格/标点/连字符都不算）。

    为什么折叠：商城的标题是 `Gayfield loading screen`，库里那份的目录名可能是
    `gayfield_loading_screen_1`、sidecar 标题又是带括号的原文 —— 不折叠就永远对不上。
    """
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", str(value or "").lower())


def installed_source_ok(source: Any, sid: Any) -> bool:
    """这一条能不能**按香蕉网编号**认（判据只此一处）。

    只认 `source == "gamebanana"`（或没写来源）+ 数字 `source_id`；
    来源明确标成别的站点时编号不可信 —— 但**名字那条通道照旧生效**（用户的库就是事实）。
    """
    if not str(sid or "").strip().isdigit():
        return False
    text = str(source or "").strip().lower()
    return not text or text == "gamebanana"


def installed_time(parsed: Any, mtime: Any) -> float:
    """本地这份是什么时候下的：优先 download-info 里的时间，没有就退回**目录时间**。

    退回目录时间而不是当成 1970 年 —— 那会把库里每个 Mod 都判成"有更新"。
    """
    return float(parsed or 0.0) or float(mtime or 0.0)


def build_rows(facts: Iterable[dict[str, Any]], *,
               banana_id_of: Callable[[str], Any] | None = None) -> list[dict[str, Any]]:
    """接口层读好的事实（每个 Mod 一条）→ 商城匹配用的名单行。

    事实里要有什么：`id` / `name` / `folder` / `source` / `source_id` / `info`（download-info
    解析后的 dict）/ `mtime`。这里只做"用哪个 id、叫什么名字、什么时候下的"这类判断，
    不读文件（`banana_id_of` 由接口层注入 = 从页面地址解析编号的那个门面）。
    """
    rows: list[dict[str, Any]] = []
    for fact in facts or []:
        if not isinstance(fact, dict):
            continue
        info = fact.get("info") or {}
        if not isinstance(info, dict):
            info = {}
        sid = str(fact.get("source_id") or "").strip()
        if not sid.isdigit():
            # ⚠️ **老版本下载进来的 Mod 没有 `source_id`**（那个字段 2026-10-04 才写进
            # mod.meta.json）—— 但给人看的 download-info.json 里一直留着"页面"地址。
            page = str(info.get("页面") or "")
            sid = str(banana_id_of(page) or "") if (banana_id_of and page) else ""
        if not installed_source_ok(fact.get("source"), sid):
            sid = ""
        folder = str(fact.get("folder") or "")
        rows.append({
            "source_id": sid,
            "id": str(fact.get("id") or ""),
            "name": str(fact.get("name") or ""),
            # 参与名字匹配的全部原始名（sidecar 标题 / 下载信息里的标题 / 目录名）
            "names": [str(info.get("标题") or ""), folder_name(folder)],
            "folder": folder,
            "installed_at": installed_time(
                parse_download_time(info.get("下载时间")), fact.get("mtime")),
            "installed_version": str(info.get("版本") or ""),
            "source_page": str(fact.get("source_page") or ""),
        })
    return rows


def folder_name(folder: Any) -> str:
    """路径的最后一段（反斜杠与正斜杠都认；空串返回空串 —— 用例层不碰 pathlib）。"""
    text = str(folder or "").replace("\\", "/").rstrip("/")
    return text.rsplit("/", 1)[-1] if text else ""

def row_names(row: dict[str, Any]) -> list[str]:
    """这一行参与名字匹配的所有原始名字（接口层填 `names`，这里去空去重）。"""
    text = str(row.get("name") or "")
    names = [text] + [str(x or "") for x in (row.get("names") or [])]
    out: list[str] = []
    for name in names:
        name = name.strip()
        if name and name not in out:
            out.append(name)
    return out


def build_maps(rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """库里的 Mod 行 → 两份查表（香蕉网 id / 规范化名字）＋ 行数。

    同名先到先得（按扫描顺序），**不覆盖**已有的：同一份内容在库里躺了两份时，
    标记一样是"已安装"，多出来的那份不该把先扫到的那条挤掉。
    """
    by_id: dict[str, dict[str, Any]] = {}
    by_name: dict[str, dict[str, Any]] = {}
    count = 0
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        count += 1
        sid = str(row.get("source_id") or "").strip()
        if sid.isdigit() and sid not in by_id:
            by_id[sid] = row
        for name in row_names(row):
            key = name_key(name)
            if key and key not in by_name:
                by_name[key] = row
    return {"by_id": by_id, "by_name": by_name, "count": count}


def find_local(maps: dict[str, Any] | None, item: dict[str, Any] | None) -> dict[str, Any] | None:
    """商城的这一条在库里对应哪一份（先按 id，再按规范化名字；都没有 = 没装）。

    `item` 至少要给 `id`（香蕉网 Mod 编号）与 `name`（标题）。
    """
    table = maps or {}
    sid = str((item or {}).get("id") or "").strip()
    by_id = table.get("by_id") or {}
    if sid.isdigit() and sid in by_id:
        return by_id[sid]
    key = name_key((item or {}).get("name") or "")
    by_name = table.get("by_name") or {}
    return by_name.get(key) if key else None


def installed_flags(maps: dict[str, Any] | None, item: dict[str, Any] | None,
                    *, remote_updated: Any = 0) -> dict[str, Any]:
    """界面要的三个标记（与列表/详情同一口径，只写一处）。

    `update_available` 只对**真的知道下载时间**的那条成立：本地时间是 0（取不到）时
    一律不判有更新 —— 否则整库都会被标红。
    """
    local = find_local(maps, item)
    installed_at = float((local or {}).get("installed_at") or 0.0)
    try:
        remote = float(remote_updated or 0.0)
    except (TypeError, ValueError):
        remote = 0.0
    return {
        "installed": bool(local),
        "installed_version": str((local or {}).get("installed_version") or ""),
        "installed_folder": str((local or {}).get("folder") or ""),
        "update_available": bool(local and installed_at and remote > installed_at),
    }
