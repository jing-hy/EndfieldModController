# SPDX-License-Identifier: AGPL-3.0-only
"""压缩包动手侧：解包 + 下钻到含管理器 exe 的那一层。

上游发布包的目录层级随版本变（`x/SecondaryMotion.Manager.exe` / `a/b/…`），
所以解包后要**按 exe 找**，不能假定固定路径。
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

from . import constants as _constants


class ArchiveError(OSError):
    """压缩包不是合法 zip / 解不开（`zipfile.BadZipFile` 的翻译，用例层只认 OSError）。"""


def extract(archive: Any, dest: Any) -> None:
    """把整个包解到 `dest`；不是合法 zip 时抛 `ArchiveError`。"""
    target = Path(dest)
    target.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(target)
    except zipfile.BadZipFile as exc:
        raise ArchiveError(str(exc)) from exc


def descend_to_manager(root: Any, depth: int = 3) -> Path | None:
    """往下钻到含 `SecondaryMotion.Manager.exe` 的那一层；找不到返回 None。"""
    current = Path(root)
    for _ in range(max(1, depth)):
        if (current / _constants.MANAGER_EXE).is_file():
            return current
        try:
            children = [child for child in current.iterdir() if child.is_dir()]
        except OSError:
            return None
        if len(children) != 1:
            break
        current = children[0]
    return current if (current / _constants.MANAGER_EXE).is_file() else None


__all__ = ["ArchiveError", "descend_to_manager", "extract"]
