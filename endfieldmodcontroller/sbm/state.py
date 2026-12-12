# SPDX-License-Identifier: AGPL-3.0-only
"""状态读取侧：插件运行时状态、日志尾部、version.txt、插件配置。

**外部程序写的 JSON 一律容错读**（插件 / 上游工具包 / 乳摇管理器都会写）：
PowerShell 5.1 的 `-Encoding UTF8` 会写 BOM，按 `utf-8` 读会抛 UnicodeDecodeError /
JSONDecodeError，被吞成"空配置"（Poser 安装记录就是这么被误判成"缺失"的）。
这里统一走 `files.read_json`（`fsutil.read_json`，内部按容错编码读、坏了一律 `{}`）。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from . import constants as _constants
from . import files as _files


def plugin_runtime(game: Any) -> dict[str, Any]:
    """插件自报的运行时状态；读不到就是 `{}`（绝不抛）。带 `age_s` = 这份状态多旧。"""
    target = Path(game) / _constants.DATA_DIR_NAME
    status_file = target.joinpath(*_constants.RUNTIME_STATUS_REL)
    payload = _files.read_json(status_file)
    if not payload:
        return {}
    try:
        payload["age_s"] = round(time.time() - status_file.stat().st_mtime, 1)
    except OSError:
        payload["age_s"] = None
    return payload


def log_tail(game: Any, lines: int = 6) -> list[str]:
    """插件日志的最后几行（`plugin/sbm_log.txt`，插件自己写的）。"""
    log_file = Path(game) / _constants.PLUGIN_DIR / _constants.LOG_NAME
    if not _files.is_file(log_file):
        return []
    try:
        text = _files.read_text(log_file, errors="replace")
    except OSError:
        return []
    return text.splitlines()[-lines:]


def version_from_name(name: str) -> str:
    """从 ShakingBreastManager-v2.3.5-ZH-win-x64 这种目录名/包名里抠版本号。"""
    import re

    match = re.search(r"[vV](\d+(?:\.\d+)+)", name or "")
    return match.group(0) if match else ""


def read_version(root: Any) -> str:
    """版本优先读目录里的 version.txt（内嵌副本靠它记住发布版本号），再退回目录名。"""
    if root is None:
        return ""
    base = Path(root)
    for candidate in (base, base / _constants.DATA_DIR_NAME):
        version_file = candidate / _constants.VERSION_FILE
        if not _files.is_file(version_file):
            continue
        try:
            text = _files.read_text(version_file, errors="replace").strip()
        except OSError:
            text = ""
        if text:
            return text
    return version_from_name(base.name)


def pack_version(tool_dir: Any) -> str:
    """工具包版本（只认工具目录里的 version.txt；管理器 exe 不在就当没装）。"""
    if tool_dir is None:
        return ""
    tool = Path(tool_dir)
    if not _files.is_file(tool / _constants.MANAGER_EXE):
        return ""
    version_file = tool / _constants.VERSION_FILE
    if not _files.is_file(version_file):
        return ""
    try:
        return _files.read_text(version_file, errors="replace").strip()
    except OSError:
        return ""


def read_json(path: Any) -> dict[str, Any]:
    return _files.read_json(path)


def write_json(path: Any, payload: Any) -> None:
    _files.write_json(path, payload)


def write_version(tool: Any, version: str) -> None:
    """把版本号写进 `version.txt`（工具目录与它的上一层，读的那两处都覆盖到）。"""
    for target in {Path(tool), Path(tool).parent}:
        _files.mkdir(target)
        _files.write_text_atomic(target / _constants.VERSION_FILE, version)


__all__ = [
    "log_tail", "pack_version", "plugin_runtime", "read_json", "read_version",
    "version_from_name", "write_json", "write_version",
]
