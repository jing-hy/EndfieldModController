# SPDX-License-Identifier: AGPL-3.0-only
"""官方安装器解包与 7z 查找（接口层：怎么动手）。

**官方安装器优先按标准 zip 读、7z 兜底**（2026-10-05 修）：ReShade 官网发的
`ReShade_Setup_*_Addon.exe` 其实是内嵌标准 ZIP，`zipfile` 直接能读；
`7z.exe` 在用户机器上经常没有，把它当前置条件等于把"更新底座"整个功能押在可选工具上。
"""
from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path
from typing import Any


def find_7z() -> str | None:
    """系统里的 7z（7z / 7za / 7zr 任一）。找不到返回 None。"""
    for candidate in (shutil.which("7z"), shutil.which("7za"), shutil.which("7zr")):
        if candidate:
            return candidate
    return None


def read_zip_member(setup: Path, basename: str) -> bytes | None:
    """按 **文件名**（大小写不敏感）从标准 ZIP 里读一个成员；不是 ZIP / 没有该成员返回 None。"""
    try:
        with zipfile.ZipFile(setup) as archive:
            lookup = {Path(name).name.lower(): name
                      for name in archive.namelist() if not name.endswith("/")}
            member = lookup.get(str(basename).lower())
            return archive.read(member) if member else None
    except (zipfile.BadZipFile, OSError):
        return None


def extract_with_7z(archive: Path, dest_dir: Path) -> Any:
    """用系统 7z 解到 `dest_dir`（老版本安装器可能是 7z SFX 时的兜底路径）。"""
    seven = find_7z()
    if not seven:
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    return subprocess.run(
        [seven, "x", "-y", f"-o{dest_dir}", str(archive)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
