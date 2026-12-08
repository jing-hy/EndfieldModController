# SPDX-License-Identifier: AGPL-3.0-only
"""备份目录的**清单语义**：一份备份算哪一类、算不算不完整、按什么顺序给用户看。

判据（kind 怎么推、哪些能当还原源）在 `rules.py`；这里负责把"目录里的东西"
变成界面与 `restore()` 都能用的一行行事实。

⚠️ 备份语义第一条是「**备份必须能被找到**」：没有清单的目录、清单读不出来的目录，
只要 `files\\` 里真有东西就必须列出来 —— 否则 `restore()` 会说"没有找到任何游戏目录备份"，
而「依赖清空」随后会把这份唯一的备份连同 `runtime\\` 一起删掉（2026-10-04 的 P0）。
"""
from __future__ import annotations

from typing import Any

from . import paths as _paths
from . import rules as _rules
from .ports import Ports


def _incomplete_row(item: Any, note: str) -> dict[str, Any]:
    """没有清单 / 清单读不出来：照样列出这一份，但标成"可能不完整"。"""
    return {
        "stamp": item.name,
        "kind": _rules.backup_kind(item.name, ""),
        "status": "unknown",
        "incomplete": True,
        "created_at": 0,
        "entries": 0,
        "game_dir": "",
        "path": str(item),
        "note": note,
    }


def list_backups(ports: Ports, config: Any) -> list[dict[str, Any]]:
    """列出游戏目录备份（**最近的在最前**），并标出它是哪一类备份。

    ⚠️⚠️ **两类备份不能混着当"净化备份"用**（2026-10-04 审计发现的 P1）：
      * `clean`（`backup_and_clean` 的产物）= 游戏目录被净化前的文件，**还原用它**；
      * `ngx_conflict`（`quarantine_injector` 的产物，目录名 `ngx-conflict-*`）= 被移走的
        OptiScaler 文件，**它是"要移走的东西"**。
    原来两者都被当成净化备份，而排序是字符串降序（`'n' > '2'`）⇒ `backups[0]`
    **永远是 ngx-conflict 那份** ⇒ 点「从备份还原游戏目录」/「依赖清空」会把刚移走的
    OptiScaler 原样搬回游戏目录、并删掉补回的系统模块，DLSS5 立刻又失效，界面上毫无提示。
    现在返回 `kind`，并由 `restore()` 只认 `clean` / `libs`（旧备份按目录名/清单内容推断）。
    """
    root = _paths.backup_root(config)
    if not ports.files.is_dir(root):
        return []

    rows: list[dict[str, Any]] = []
    for item in sorted(ports.files.list_dir(root), reverse=True):
        if not ports.files.is_dir(item):
            continue
        manifest = _paths.manifest_path(item)
        if not ports.files.is_file(manifest):
            # ⚠️⚠️ **没有清单但确实存了文件的目录也要列出来**（2026-10-04 修，备份语义）。
            # 旧版这里直接跳过 ⇒ 一次"搬到一半就断电/被杀"的过程会留下 `files\\` 里真实的
            # 备份，而用户看到的是"没有找到任何游戏目录备份"、游戏目录却已经被移走了一半
            # —— 那是最容易让人彻底失去数据的组合。
            # 现在：只要 `files\\` 非空就当作"一份可能不完整的净化备份"报出来。
            if not ports.files.has_entries(_paths.files_dir(item)):
                continue
            rows.append(_incomplete_row(
                item, "这份备份没有清单（多半是备份过程被打断），内容在 files\\ 下，可手动取回"))
            continue
        data = ports.files.read_json(manifest)
        if not data:
            # ⚠️⚠️ **清单在、但读不出来（JSON 写坏 / 只写了一半）也要列出来**（2026-10-05 补）。
            #    上面那段处理的是"**没有**清单"，这里处理的是"**有**清单但解析失败"——
            #    两者都可能是"备份搬到一半被打断"。判据与上面保持同一口径：
            #    **`files\\` 里真的有东西才列**（空壳删了没损失，列出来反而会让"清空"永远被拦下）。
            if not ports.files.has_entries(_paths.files_dir(item)):
                continue
            rows.append(_incomplete_row(
                item, "这份备份的清单读不出来（写坏或写了一半），内容在 files\\ 下，可手动取回"))
            continue
        kind = _rules.backup_kind(item.name, str(data.get("kind") or ""))
        rows.append({
            "stamp": data.get("stamp") or item.name,
            "kind": kind,
            "status": str(data.get("status") or "complete"),
            "incomplete": str(data.get("status") or "complete") != "complete",
            "created_at": data.get("created_at", 0),
            "entries": len(data.get("entries") or []),
            "game_dir": data.get("game_dir", ""),
            "path": str(item),
        })
    # **净化备份 / 运行库备份排前面**（同 kind 内保持上面的"名字降序 = 时间新在前"）——
    # Python 的 sort 是稳定的，所以这一句就够了，`restore()` 的"取第一个"永远取到该取的那份。
    rows.sort(key=_rules.restorable_first)
    return rows
