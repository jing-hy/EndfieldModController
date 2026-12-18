# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 文件与压缩包原语（只动手，零判断）。"""
from __future__ import annotations

import shutil
import time
import zipfile
from pathlib import Path
from typing import Any

from .. import fsutil


def is_file(path: Any) -> bool:
    try:
        return Path(path).is_file()
    except OSError:
        return False


def is_dir(path: Any) -> bool:
    try:
        return Path(path).is_dir()
    except OSError:
        return False


def mkdir(path: Any) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def copy(src: Any, dst: Any) -> None:
    shutil.copy2(Path(src), Path(dst))


def replace(src: Any, dst: Any) -> None:
    Path(src).replace(Path(dst))


def copytree(src: Any, dst: Any, *, dirs_exist_ok: bool = False) -> None:
    shutil.copytree(Path(src), Path(dst), dirs_exist_ok=dirs_exist_ok)


def unique_sibling(path: Any) -> Path:
    return fsutil.unique_sibling(Path(path))


def same_content(left: Any, right: Any) -> bool:
    try:
        a, b = Path(left), Path(right)
        if a.stat().st_size != b.stat().st_size:
            return False
        return a.read_bytes() == b.read_bytes()
    except OSError:
        return False


def read_json(path: Any) -> dict[str, Any]:
    return fsutil.read_json(Path(path))


def read_text(path: Any) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def list_dir(path: Any) -> list[Path]:
    try:
        return sorted(Path(path).iterdir())
    except OSError:
        return []


def has_any_entry(path: Any) -> bool:
    try:
        return Path(path).is_dir() and any(Path(path).iterdir())
    except OSError:
        return False


def timestamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


def list_zip_names(archive: Any) -> list[str]:
    with zipfile.ZipFile(Path(archive)) as zf:
        return [name.replace("\\", "/") for name in zf.namelist()]


def extract_archive(archive: Any, target: Any) -> None:
    from .. import dependencies

    dependencies.extract_archive(Path(archive), Path(target), strip_root=True)
