# SPDX-License-Identifier: AGPL-3.0-only
"""文件指纹与**游戏版本锚点**（`game_files` / `verify_files` 的 size + md5）。

锚点是"游戏是不是更新过"的唯一判据，**md5 与启动器口径一致**（不是我们的 sha256）：
对不上就是游戏更新过或被改过，对得上才敢说"与官方一致"。
指纹统一读不到当空串 —— 调用方据此走"不知道"分支，绝不猜。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...baseline import constants as _constants

from . import ports as _ports


def sha256(ports: _ports.Ports, path: Path) -> str:
    """文件内容指纹（读不到当空串，调用方据此走"不知道"分支）。"""
    try:
        return ports.files.sha256(path)
    except OSError:
        return ""


def md5(ports: _ports.Ports, path: Path) -> str:
    """与官方启动器的 `game_files_md5` 同一种算法（读不到当空串）。"""
    try:
        return ports.files.md5(path)
    except OSError:
        return ""


def anchors(ports: _ports.Ports, game: Path | None) -> dict[str, dict[str, Any]]:
    """游戏版本锚点：`game_files` / `verify_files` 的 size + md5（不存在则 absent）。"""
    result: dict[str, dict[str, Any]] = {}
    if game is None:
        return result
    for name in _constants.ANCHOR_FILES:
        path = game / name
        try:
            if not ports.files.is_file(path):
                result[name] = {"present": False}
                continue
            result[name] = {
                "present": True,
                "size": ports.files.stat_size(path),
                "md5": md5(ports, path),
            }
        except OSError:
            result[name] = {"present": False}
    return result


def anchors_equal(left: dict[str, Any], right: dict[str, Any]) -> bool:
    """两份锚点是不是同一套（size 与 md5 都要对得上；缺项按"没有"比）。"""
    for name in _constants.ANCHOR_FILES:
        a = (left or {}).get(name) or {}
        b = (right or {}).get(name) or {}
        if bool(a.get("present")) != bool(b.get("present")):
            return False
        if not a.get("present"):
            continue
        if a.get("size") != b.get("size") or a.get("md5") != b.get("md5"):
            return False
    return True
