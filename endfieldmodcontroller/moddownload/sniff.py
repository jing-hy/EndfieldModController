# SPDX-License-Identifier: AGPL-3.0-only
"""认文件头：RAR4 / RAR5 / ZIP / 7z / gz，并在后缀不认识时按内容补上后缀。

现场（用户 2026-10-02）：`https://gamebanana.com/dl/1820618` 下回来 6.9 MB，
前 8 字节是 `Rar!\x1a\x07\x01\x00`（RAR5），却因为文件名叫 `1820618` 没有后缀，
被判成「需手动解压」—— **整个包白下了**。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import naming
from .constants import MAGIC_SUFFIXES


def sniff_suffix(path: Any) -> str:
    """读文件头，认出真正的压缩格式；认不出返回空串。"""
    try:
        with Path(path).open("rb") as handle:
            head = handle.read(8)
    except OSError:
        return ""
    for magic, suffix in MAGIC_SUFFIXES:
        if head.startswith(magic):
            return suffix
    return ""


def rename_with_suffix(path: Any, suffix: str) -> Path:
    """原样改名只补后缀（同名已存在就加序号）；改名失败原样返回。"""
    path = Path(path)
    target = naming.unique_path(path.parent, path.name + suffix)
    try:
        path.rename(target)
    except OSError:
        return path
    return target
