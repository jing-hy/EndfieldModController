# SPDX-License-Identifier: AGPL-3.0-only
"""更新判定（"批量扫描"的核心，不需要逐个查详情）。

乱查详情是 707 次请求（按 0.2s 节流约 2.5 分钟），而 `Mod/Index` 的记录自带
`_tsDateUpdated` —— 一份索引就够。所以这里只有两个纯函数：
把本地「下载时间」解析成时间戳、把"库里已装的"与"远端索引"对上并分出三类。
"""
from __future__ import annotations

import datetime
import re
from typing import Sequence

from ...messages import msg
from .records import _int

_DOWNLOAD_TIME_RE = re.compile(
    r"^(\d{4})([-/.])(\d{2})\2(\d{2})\s+(\d{2}):(\d{2})(?::(\d{2}))?$"
)


def parse_download_time(text: object) -> float:
    """把 `download-info.json` 里的「下载时间」（本地时间字符串）转成时间戳。

    这是"本地这份是什么时候下的"的唯一来源（那份文件是给人和程序看的双份记录，
    见 `moddl.write_download_info`）。解析不出来就返回 0 —— 调用方据此**退回目录 mtime**，
    而不是当成"1970 年下载的"从而把每个 Mod 都判成有更新。
    """
    value = str(text or "").strip()
    if not value:
        return 0.0
    m = _DOWNLOAD_TIME_RE.match(value)
    if m is not None:
        sep = m.group(2)
        sec_s = m.group(7)
        if sep == "-" or (sep == "/" and sec_s is not None):
            try:
                return datetime.datetime(
                    int(m.group(1)), int(m.group(3)), int(m.group(4)),
                    int(m.group(5)), int(m.group(6)), int(sec_s or 0),
                ).timestamp()
            except ValueError:
                return 0.0
    return 0.0


def compare_updates(installed: Sequence[dict], index_items: Sequence[dict]) -> dict:
    """把"库里已装的"与"远端索引"对上，判出**有更新 / 找不到 / 已最新**。

    *installed* 每项：`{id, name, folder, source_id, installed_at}`；
    *index_items* 来自 `index.ensure_index()`（`Mod/Index` 的记录**带 `_tsDateUpdated`**，
    所以全量扫描**不必逐个查详情** —— 707 次请求 vs 1 次索引）。

    判据：远端"最近更新"时间晚于本地"下载时间" ⇒ 有更新。
    ⚠️ 时钟都取绝对时间戳（远端是 Unix 秒，本地是本地时间字符串转的），不涉及时区换算；
    但如果用户改过系统时间，这里会出现假阳性/假阴性 —— 所以界面只提示"可能有更新"，
    下载照样由用户点（确实判断错了也只是多点一下，不会自己动他的库）。
    """
    by_id = {int(item.get("id") or 0): item for item in index_items}
    updates: list[dict] = []
    missing: list[dict] = []
    current: list[dict] = []
    for local in installed:
        mod_id = _int(local.get("source_id"))
        if not mod_id:
            continue                       # 没有来源 id 的（手工放进来的）**不猜**，直接跳过
        remote = by_id.get(mod_id)
        if remote is None:
            missing.append({**local, "reason": msg("store.mod_missing_remote")})
            continue
        row = {
            **local,
            "remote_name": remote.get("name") or "",
            "remote_version": remote.get("version") or "",
            "remote_updated": remote.get("updated") or 0,
            "remote_url": remote.get("url") or "",
            "remote_thumb": remote.get("thumb") or "",
            "remote_character": remote.get("character") or "",
        }
        installed_at = float(local.get("installed_at") or 0)
        if installed_at and float(remote.get("updated") or 0) > installed_at:
            updates.append(row)
        else:
            current.append(row)
    updates.sort(key=lambda row: row.get("remote_updated") or 0, reverse=True)
    return {"updates": updates, "current": current, "missing": missing, "scanned": len(installed)}
