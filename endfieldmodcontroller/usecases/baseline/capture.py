# SPDX-License-Identifier: AGPL-3.0-only
"""基线清单的**生命周期**：采集/刷新、读回、清理旧的本地副本。

一次采集做三件事，且**不猜**：
1. 逐个受管模块记下 size / sha256 / mtime（**不再把文件整份复制到 `files/`**）；
2. 顺手记游戏版本锚点（`game_files` / `verify_files` 的 md5+size）；
3. 覆盖度：当前清单里有几项在官方清单里也认得。

**只要有任何一个受管文件看起来是 proxy，就整体放弃**（不改动现有基线）——
半套基线比没有基线更危险：它会让还原把 proxy 当原版放回去。
"""
from __future__ import annotations

import time
from typing import Any, Callable

from ...baseline import constants as _constants
from ...config import AppConfig
from ...messages import msg

from . import anchors as _anchors
from . import official as _official
from . import paths as _paths
from . import ports as _ports
from . import status as _status

#: 日志回调：与既有模块的 `log=` 约定一致。
Log = Callable[[str], None] | None


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


def read_manifest(ports: _ports.Ports, config: AppConfig) -> dict[str, Any] | None:
    """读当前基线（读不出来 = 没有基线，调用方据此走"没基线"分支）。"""
    path = _paths.manifest_path(config)
    if not ports.files.is_file(path):
        return None
    data = ports.files.read_json(path)
    if not isinstance(data, dict) or not data.get("files"):
        return None
    return data


def capture(ports: _ports.Ports, config: AppConfig, *, reason: str = "manual",
            log: Log = None) -> dict[str, Any]:
    """采集/刷新基线。

    **只要有任何一个受管文件看起来是 proxy，就整体放弃**（不改动现有基线）——
    半套基线比没有基线更危险：它会让 `restore_module` 把 proxy 当原版放回去。
    """
    game = _paths.game_dir(ports, config)
    if game is None:
        return {"ok": False, "state": "no_game_dir",
                "message": msg("common.game_dir_not_found"), "files": []}

    entries: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    missing: list[str] = []
    for name in _paths.managed_modules(config):
        source = game / name
        if not ports.files.is_file(source):
            missing.append(name)
            continue
        why = _status.looks_like_our_proxy(ports, config, source)
        if why:
            skipped.append({"relative": name, "reason": why})
            continue
        try:
            entries.append({
                "relative": name,
                "size": ports.files.stat_size(source),
                "sha256": _anchors.sha256(ports, source),
                "mtime": int(ports.files.stat_mtime(source)),
                "source": "game_dir",
            })
        except OSError as exc:
            skipped.append({"relative": name,
                            "reason": msg("baseline.read_failed", error=exc)})

    if skipped:
        detail = "、".join(f"{item['relative']}（{item['reason']}）" for item in skipped)
        message = (f"**不采集基线**：{detail} 是 loader proxy / 第三方文件，不是游戏原版。"
                   "先把它们换回游戏自带那份（官方启动器的「校验 / 修复游戏文件」），再来备份。")
        _log(log, "WARN " + message)
        return {"ok": False, "state": "proxy_present", "message": message,
                "files": [], "skipped": skipped, "missing": missing}
    if not entries:
        message = ("游戏目录里没有可备份的系统模块"
                   + ("（缺 " + "、".join(missing) + "）" if missing else ""))
        _log(log, "WARN " + message)
        return {"ok": False, "state": "nothing_to_capture", "message": message,
                "files": [], "skipped": [], "missing": missing}

    root = _paths.base_dir(config)
    try:
        ports.files.mkdir(root)
    except OSError as exc:
        return {"ok": False, "state": "write_failed",
                "message": msg("baseline.base_dir_failed", error=exc), "files": []}

    ports.files.rotate_prev(root)

    # 2026-12-11（用户要求）：**本地不再保存任何官方文件副本** —— 只记指纹（size/sha256/mtime）；
    # 要还原时按官方下载基址联网取（`download_official_file`）。原先这里会把游戏目录的受管
    # 文件整份复制到 `files/`，那是「本地官方备份」，现在不再保留。

    official = _official.read_official(ports, config) or {}
    manifest = {
        "schema": 1,
        "game_dir": str(game),
        "captured_at": int(time.time()),
        "reason": reason,
        "anchors": _anchors.anchors(ports, game),
        "files": entries,
        "official": {
            "source": official.get("source") or "none",
            "captured_at": official.get("captured_at") or 0,
            "files_covered": _official.official_coverage(official, entries),
        },
    }
    try:
        ports.files.write_json(_paths.manifest_path(config), manifest)
    except OSError as exc:
        return {"ok": False, "state": "write_failed",
                "message": msg("baseline.manifest_write_failed", error=exc), "files": []}

    _log(log, f"原版基线已{'刷新' if reason == 'game_update' else '采集'}：{len(entries)} 个文件 → {root}")
    return {"ok": True, "state": "captured", "reason": reason,
            "message": msg("baseline.captured", count=len(entries)),
            "files": entries, "skipped": [], "missing": missing,
            "anchors": manifest["anchors"]}


def purge_legacy_backup(ports: _ports.Ports, config: AppConfig, *, log: Log = None) -> dict[str, Any]:
    """删掉旧的本地备份副本（files 目录 + manifest.json）。

    用户 2026-12-04：「不必从游戏里面搬了，可以直接去掉备份文件夹」——
    官方 CDN 现在是唯一真源，本地副本既占空间又可能与新版本对不上。
    official.json **不动**（那是官方基线本身）。
    """
    removed: list[str] = []
    try:
        files = _paths.files_dir(config)
        if ports.files.is_dir(files):
            ports.files.rmtree(files)
            removed.append(_constants.FILES_DIR_NAME)
        manifest = _paths.manifest_path(config)
        if ports.files.is_file(manifest):
            ports.files.unlink(manifest)
            removed.append(_constants.MANIFEST_NAME)
    except OSError as exc:
        return {"ok": False, "message": msg("baseline.purge_failed", error=exc),
                "removed": removed}
    if removed:
        _log(log, "已清理旧的本地备份副本: " + "、".join(removed))
    return {"ok": True, "removed": removed,
            "message": (msg("baseline.legacy_backup_removed", names="、".join(removed))
                        if removed else msg("baseline.legacy_backup_none"))}
