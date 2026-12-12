# SPDX-License-Identifier: AGPL-3.0-only
"""文件动手侧：复制 / 原子写 / 只增不删的备份名 / 目录与枚举。

判断（要不要写、写到哪）一律在 `usecases/sbm/`；这里只做动作。
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Any

from .. import fsutil
from . import constants as _constants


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


def read_bytes(path: Any) -> bytes:
    return Path(path).read_bytes()


def read_text(path: Any, *, encoding: str = "utf-8", errors: str = "strict") -> str:
    return Path(path).read_text(encoding=encoding, errors=errors)


def write_text_atomic(path: Any, text: str) -> None:
    fsutil.write_text_atomic(Path(path), text, newline="\n")


def write_bytes_atomic(path: Any, data: bytes) -> None:
    fsutil.write_bytes_atomic(Path(path), data)


def read_json(path: Any) -> dict[str, Any]:
    """容错读 JSON 对象：读不到 / 坏了 / 不是对象一律 `{}`（外部程序写的状态文件）。"""
    return fsutil.read_json(Path(path))


def write_json(path: Any, payload: Any) -> None:
    fsutil.write_json(Path(path), payload)


def mkdir(path: Any) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def copy(src: Any, dst: Any) -> None:
    shutil.copy2(Path(src), Path(dst))


def replace(src: Any, dst: Any) -> None:
    Path(src).replace(Path(dst))


def unlink(path: Any) -> None:
    Path(path).unlink()


def stat_size(path: Any) -> int:
    try:
        return Path(path).stat().st_size if Path(path).is_file() else 0
    except OSError:
        return 0


def list_dir(path: Any) -> list[Path]:
    try:
        return sorted(Path(path).iterdir())
    except OSError:
        return []


def glob(directory: Any, pattern: str) -> list[Path]:
    try:
        return sorted(Path(directory).glob(pattern))
    except OSError:
        return []


def copytree(src: Any, dst: Any, *, dirs_exist_ok: bool = False) -> None:
    shutil.copytree(Path(src), Path(dst), dirs_exist_ok=dirs_exist_ok)


def move(src: Any, dst: Any) -> None:
    shutil.move(str(src), str(dst))


def temporary(prefix: str) -> Any:
    """临时目录（`with` 用完即删）。"""
    return tempfile.TemporaryDirectory(prefix=prefix)


def unique_sibling(path: Any) -> Path:
    """不覆盖的唯一备份名（全项目统一实现）。"""
    return fsutil.unique_sibling(Path(path))


def is_proxy(path: Any) -> bool:
    """这份文件是不是 loader proxy（按体积判：正版系统 DLL 都是几 MB）。"""
    try:
        target = Path(path)
        return target.is_file() and target.stat().st_size < _constants.PROXY_MAX_SIZE
    except OSError:
        return False


__all__ = [
    "copy", "copytree", "glob", "is_dir", "is_file", "is_proxy", "list_dir", "mkdir",
    "move", "read_bytes", "read_json", "read_text", "replace", "stat_size", "temporary",
    "unlink", "unique_sibling", "write_bytes_atomic", "write_json", "write_text_atomic",
]
