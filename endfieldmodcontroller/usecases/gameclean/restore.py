# SPDX-License-Identifier: AGPL-3.0-only
"""还原：按清单把游戏目录放回净化前的样子；以及"只备份不替换"的通用入口。

两条边界（都来自事故）：

1. **只从能还原的备份里挑**（`clean` / `libs`）：`ngx-conflict-*` 装的是"要移走的东西"，
   把它"还原"回游戏目录等于把问题装回去；
2. **清单里的相对路径要过越界校验**：清单是外部可改的数据，拼出来的目标必须落在
   游戏目录之内 —— 否则改坏的清单会让这里"先 rmtree 现位置、再复制"，
   把游戏目录之外的目录删掉且不可逆。
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from ...gameclean.constants import MANIFEST_NAME
from ...messages import msg
from . import backups as _backups
from . import paths as _paths
from . import rules as _rules
from .ports import Logger, Ports

#: `list_backups` 的协作者（门面注入自己的那一份，打桩才生效）。
ListFn = Callable[..., list[dict[str, Any]]]


def _log(log: Logger, message: str) -> None:
    if log:
        log(message)


def restore(ports: Ports, config: Any, *, stamp: str = "", log: Logger = None,
            backups: ListFn | None = None) -> dict[str, Any]:
    """按备份清单把游戏目录还原回去（**净化备份 或 运行库备份**）。"""
    run_list = backups or (lambda cfg: _backups.list_backups(ports, cfg))
    rows = run_list(config)
    if not rows:
        return {"ok": False, "message": msg("gameclean.no_backups"), "restored": []}
    # ⚠️ 只从 `clean` / `libs` 里挑（见 list_backups 的说明）：ngx-conflict 那份装的是**被移走的**
    #    第三方注入器文件，把它"还原"回游戏目录等于把问题装回去。
    #    ★ 2026-10-06：`libs`（Streamline 运行库替换前的原版）**必须能还原** ——
    #      用户要求「备份要接进 mod 管理器，一键还原能直接还原」。
    usable = [b for b in rows if _rules.is_restorable_kind(str(b.get("kind") or ""))]
    if not usable:
        return {"ok": False, "message": msg("gameclean.no_restorable_backups"), "restored": []}
    if stamp:
        target = next((b for b in usable if b["stamp"] == stamp), None)
        if target is None:
            # ⚠️ **不许静默回落到最新那份**（原来 `next(..., backups[0])`）：
            # 用户以为还原的是 A，实际还原的是 B —— 而"还原错备份"在游戏目录上是破坏性的。
            stamps = "、".join(str(b["stamp"]) for b in usable[:8])
            return {"ok": False, "restored": [],
                    "message": msg("gameclean.backup_stamp_missing",
                                   stamp=stamp, stamps=stamps)}
    else:
        target = usable[0]
    root = Path(target["path"])
    try:
        manifest = json.loads(ports.files.read_text(root / MANIFEST_NAME))
    except (OSError, json.JSONDecodeError) as exc:
        return {"ok": False, "message": msg("gameclean.manifest_corrupt", error=exc),
                "restored": []}

    game_dir = Path(manifest.get("game_dir") or "")
    if not ports.files.is_dir(game_dir):
        return {"ok": False, "message": msg("gameclean.game_dir_missing", game_dir=game_dir),
                "restored": []}

    restored: list[str] = []
    errors: list[str] = []
    # ⚠️⚠️ **系统模块要"确认能还原 proxy 了再删"**（2026-10-04 修）。
    #
    # 旧语义（2026-10-04）：净化把 proxy 搬走、从 System32 **补回一份"原版"**。
    # ⚠️ 2026-12-02 起**不再补任何文件**（System32 版不是游戏原版，实测补回去照样起不来）——
    # 现在只从 `game_original` 基线还原，没有基线就如实报"无可信原版可补"。
    # 还原时必须反过来：先删补回的那份（若有）、再放回我们搬走的 proxy —— 顺序反了会被覆盖。
    # 但原实现是**无条件先全删**，然后才逐个尝试还原：只要某个 proxy 的备份源缺失
    #（清单损坏 / 备份被清理 / 复制失败），游戏目录就**永远缺这个模块**
    #（官方启动器校验失败、游戏起不来），而函数只返回一个 errors 数组。
    #
    # 现在逐个判：**只有该名字对应的 proxy 条目确实能从备份还原时，才删系统模块**。
    proxy_entries: list[dict[str, Any]] = [e for e in (manifest.get("entries") or [])
                                           if isinstance(e, dict)]
    for module in manifest.get("restored_modules") or []:
        name = str(module.get("name") or "")
        if not name:
            continue
        path = game_dir / name
        if not ports.files.is_file(path):
            continue
        norm_name = name.replace("\\", "/").strip("/").lower()
        restorable = any(
            str(entry.get("relative") or "").replace("\\", "/").strip("/").lower() == norm_name
            and ports.files.exists(root / "files" / str(entry.get("relative") or ""))
            for entry in proxy_entries
        )
        if not restorable:
            # 还原不回来 ⇒ **留着系统原版**（游戏至少能起），并如实说清
            errors.append(
                f"{name}: 备份里没有可还原的 proxy，已保留系统原版（游戏仍可启动）")
            continue
        try:
            ports.files.unlink(path)
        except OSError as exc:
            errors.append(f"清理 {path.name}: {exc}")

    for entry in manifest.get("entries") or []:
        relative = str(entry.get("relative") or "")
        if not relative:
            continue
        source = root / "files" / relative
        dest = game_dir / relative
        # 2026-10-01 修（⑤b）：`relative` 来自 manifest（外部可改的数据），拼出来的
        # 目标必须落在游戏目录之内 —— 否则清单被改坏/从别处拷来时，这里会
        # "先 rmtree 现位置、再复制"，把游戏目录之外的目录删掉且不可逆。
        try:
            resolved = ports.files.resolve(dest)
        except OSError:
            errors.append(f"{relative}: 路径无法解析，已跳过")
            continue
        if not _rules.is_inside(ports.files.resolve(game_dir), resolved):
            errors.append(f"{relative}: 目标不在游戏目录内，已跳过（{resolved}）")
            continue
        dest = resolved
        if not ports.files.exists(source):
            errors.append(f"备份里缺少 {relative}")
            continue
        try:
            if ports.files.exists(dest):
                if ports.files.is_dir(dest):
                    ports.files.remove_tree(dest)
                else:
                    ports.files.unlink(dest)
            ports.files.copy_tree(source, dest)
            restored.append(relative)
            _log(log, f"还原 {relative}")
        except OSError as exc:
            errors.append(f"{relative}: {exc}")

    return {
        "ok": not errors,
        "stamp": target["stamp"],
        "game_dir": str(game_dir),
        "restored": restored,
        "errors": errors,
        "message": (msg("gameclean.restored_partial", stamp=target["stamp"],
                        count=len(restored), failed=len(errors))
                    if errors else msg("gameclean.restored", stamp=target["stamp"], count=len(restored))),
    }


def backup_files(
    ports: Ports,
    config: Any,
    game_dir: Path,
    relatives: list[str],
    *,
    kind: str = "libs",
    note: str = "",
    log: Logger = None,
) -> dict[str, Any]:
    """把游戏目录里指定的若干文件**备份进 `runtime\\game_backup\\<时间戳>\\`**（通用入口）。

    为什么要它（2026-10-06 用户要求：「**备份要接进 mod 管理器，一键还原能直接还原**」）：
    原先"往游戏目录替换新版运行库"（`initialize` 的 `deploy_new_nvngx`）只在旁边存一份
    `<名字>.game_original` —— 那对用户**不可见、也不在还原链路上**：管理器里点「还原」
    不会碰它，用户根本不知道有这份东西。而 Streamline 替换**必须**可还原（上游明确警告
    版本不匹配会让帧生成起不来），所以备份要走**与净化同一套清单机制** ⇒ `list_backups`
    能列出、`restore()` 能一步还原。

    ⚠️ 三条备份语义（项目红线，照 `backup_and_clean` 同款）：
      ① **先写 `status=in_progress` 的清单再搬文件**，搬完改 `complete` —— 任何时刻都能被列出；
      ② **复制成功后才覆盖原位置**（调用方负责），这里只保证"备份真的落盘了"；
      ③ 文件不存在就跳过（不报错）—— 它本来就不在游戏目录里，没什么可备份的。
    """
    stamp = ports.environment.now_stamp()
    root = ports.files.unique_sibling(_paths.backup_root(config) / stamp)
    stamp = root.name
    files_dir = _paths.files_dir(root)
    entries: list[dict[str, Any]] = []
    errors: list[str] = []
    try:
        ports.files.mkdir(files_dir)
        ports.files.write_json(_paths.manifest_path(root), {
            "stamp": stamp,
            "kind": kind,
            "status": "in_progress",
            "created_at": int(time.time()),
            "game_dir": str(game_dir),
            "entries": [],
            "restored_modules": [],
            "errors": [],
            "note": note,
        })
    except OSError as exc:
        return {"ok": False, "stamp": "", "backup_dir": "", "entries": [],
                "message": msg("gameclean.backup_dir_failed", error=exc)}

    for relative in relatives:
        source = game_dir / relative
        if not ports.files.is_file(source):
            continue
        try:
            dest = files_dir / relative
            ports.files.mkdir(Path(dest).parent)
            ports.files.copy_tree(source, dest)
            size = ports.files.stat_size(source)
            entries.append({
                "relative": relative,
                "category": "game_lib",
                "size": size,
                "sha256": ports.files.sha256(source),
                "backup_relative": relative,
            })
            _log(log, f"备份 [{kind}] {relative}（{size:,} B）")
        except OSError as exc:
            errors.append(f"{relative}: {exc}")
            _log(log, f"⚠ 备份 {relative} 失败: {exc}")

    try:
        ports.files.write_json(_paths.manifest_path(root), {
            "stamp": stamp,
            "kind": kind,
            "status": "complete",
            "created_at": int(time.time()),
            "game_dir": str(game_dir),
            "entries": entries,
            "restored_modules": [],
            "errors": errors,
            "note": note,
        })
    except OSError as exc:
        errors.append(f"写清单失败: {exc}")

    return {
        "ok": bool(entries) and not errors,
        "stamp": stamp,
        "backup_dir": str(root),
        "entries": entries,
        "errors": errors,
        "message": (msg("gameclean.files_backed_up", count=len(entries), stamp=stamp)
                    if entries else msg("gameclean.nothing_to_backup")),
    }
