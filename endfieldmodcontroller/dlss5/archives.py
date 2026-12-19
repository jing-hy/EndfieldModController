# SPDX-License-Identifier: AGPL-3.0-only
"""压缩包的**动手侧**：按 basename 找成员、读成员、分块解出。

上游压缩包的目录层级随版本变（`x/DLSS5_Feed.fx` / `a/b/DLSS5_Feed.fx`），所以按
**文件名**找而不是按固定路径 —— 这一条拆包前就是这么写的，别改成路径匹配。
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from typing import Any

from . import constants as _constants


def members_by_basename(archive: Any, basename: str) -> list[str]:
    """压缩包里**文件名等于** `basename` 的成员（浅层优先、短名优先）。"""
    lowered = basename.lower()
    names = [name for name in archive.namelist() if not name.endswith("/")]
    matches = [name for name in names if Path(name).name.lower() == lowered]
    return sorted(matches, key=lambda name: (name.count("/"), len(name)))


def members(archive: Any) -> list[str]:
    """压缩包里的全部成员名（含目录项；目录项以 `/` 结尾）。"""
    return list(archive.namelist())


def read_member(archive: Any, member: str) -> bytes:
    try:
        return archive.read(member)
    except zipfile.BadZipFile as exc:
        raise _constants.ArchiveError(str(exc)) from exc


def extract_member(archive: Any, member: str, dest: Path) -> None:
    """把成员分块解到 `dest`（`nvngx` 那份 ~165 MB，不能整块读进内存）。"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with archive.open(member) as source, open(dest, "wb") as sink:
            shutil.copyfileobj(source, sink, 1 << 22)
    except zipfile.BadZipFile as exc:
        raise _constants.ArchiveError(str(exc)) from exc


def open_archive(path: Path) -> Any:
    """打开 zip；不是合法 zip 时抛 `ArchiveError`（`OSError` 子类，用例层只认这个）。"""
    try:
        return zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise _constants.ArchiveError(str(exc)) from exc


def extract_with_external_tool(path: Path, dest: Path, basename: str = "") -> bytes | None:
    """用外部解压器（7z / bsdtar）解开非 zip 安装器（如 7z SFX）并读取 ``basename``。

    没找到工具或没找到目标文件返回 None。
    """
    from ..deps import archive as _deps_archive
    from ..deps import tools_7z as _tools_7z

    tool = _tools_7z.find_archive_tool()
    if not tool:
        return None
    dest.mkdir(parents=True, exist_ok=True)
    _deps_archive.extract_with_tool(path, dest, tool)
    if not basename:
        return b""
    lowered = basename.lower()
    matches = [item for item in dest.rglob("*") if item.is_file() and item.name.lower() == lowered]
    return matches[0].read_bytes() if matches else None
