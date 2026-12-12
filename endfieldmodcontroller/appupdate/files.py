# SPDX-License-Identifier: AGPL-3.0-only
"""更新目录与缓存读写、安装记录、残留清理、复制待替换副本。

**只做"磁盘上有什么、写进去什么"**：这一份包是哪一版、该不该装，
全在 usecases/appupdate/ 判断。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .constants import (
    APPLIED_NAME,
    CACHE_NAME,
    PAYLOAD_NAME_PREFIX,
    PAYLOAD_SUFFIXES,
    UPDATE_DIR_NAME,
)


def update_dir(config: Any) -> Path:
    """更新工作目录（runtime/_update）。"""
    return Path(config.runtime_path) / UPDATE_DIR_NAME


def cache_path(config: Any) -> Path:
    """检查结果的缓存文件（last_check.json）。"""
    return update_dir(config) / CACHE_NAME


def applied_path(config: Any) -> Path:
    """安装记录（applied.json）。"""
    return update_dir(config) / APPLIED_NAME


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


def stat_size(path: Any) -> int:
    return Path(path).stat().st_size


def mtime(path: Any) -> float:
    return Path(path).stat().st_mtime


def mkdir(path: Any) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def unlink(path: Any) -> None:
    Path(path).unlink()


def copy(src: Any, dest: Any) -> None:
    """把载荷复制成待替换副本（保留时间戳；父目录自动建）。"""
    import shutil

    target = Path(dest)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(src), target)


def list_dir(path: Any) -> list[Path]:
    return list(Path(path).iterdir())


def list_payloads(config: Any) -> list[Path]:
    """_update 里所有能当载荷的 exe/zip（**不按版本形态过滤**：那是判断）。"""
    root = update_dir(config)
    if not root.is_dir():
        return []
    try:
        return [path for path in root.glob(PAYLOAD_NAME_PREFIX + "*")
                if path.suffix.lower() in PAYLOAD_SUFFIXES and path.is_file()]
    except OSError:
        return []


def read_json(path: Any) -> dict[str, Any]:
    """读 JSON；读不出来/写坏了都返回空 dict（调用方按"没有记录"处理）。"""
    from .. import fsutil

    try:
        data = fsutil.read_json(Path(path))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path: Any, data: dict[str, Any]) -> None:
    """原子写（缓存与安装记录都是"半截就等于没有"）。"""
    from .. import fsutil

    fsutil.write_json(Path(path), data)


def read_cache(config: Any) -> dict[str, Any]:
    return read_json(cache_path(config))


def write_cache(config: Any, data: dict[str, Any]) -> None:
    try:
        write_json(cache_path(config), data)
    except OSError:
        pass


def read_applied(config: Any) -> dict[str, Any]:
    return read_json(applied_path(config))


def write_applied(config: Any, payload: Any, *, tag: str, sha: str, at: int) -> None:
    """记下"这一份装过"（size / mtime / sha256）—— 判"装了没生效"的唯一依据。"""
    try:
        stat = Path(payload).stat()
    except OSError:
        return
    write_json_quietly(applied_path(config), {
        "tag": tag,
        "size": stat.st_size,
        "mtime": int(stat.st_mtime),
        "sha256": sha,
        "at": int(at),
    })


def write_json_quietly(path: Any, data: dict[str, Any]) -> None:
    try:
        write_json(path, data)
    except OSError:
        pass


def cleanup_artifacts(exe: Any, *, suffixes: tuple[str, ...] = (".old", ".new")) -> list[str]:
    """删掉 exe 旁边的替换残留（.old / .new），返回删掉的文件名。"""
    removed: list[str] = []
    if exe is None:
        return removed
    target = Path(exe)
    for suffix in suffixes:
        stale = target.with_name(target.name + suffix)
        if stale.is_file():
            try:
                stale.unlink()
                removed.append(stale.name)
            except OSError:
                pass
    return removed


def url_basename(url: str) -> str:
    """URL 里的文件名（下载落盘用）。没有路径名时给一个兜底名。

    解析放在接口层：用例层不许 import urllib（红线），只经端口取这个名字。
    """
    from urllib.parse import urlparse

    return Path(urlparse(str(url or "")).path).name or "update.bin"


def purge_older(root: Any, cutoff: float) -> list[str]:
    """删掉更新目录里**早于 cutoff** 的普通文件，返回删掉的文件名。"""
    removed: list[str] = []
    directory = Path(root)
    if not directory.is_dir():
        return removed
    for item in directory.glob("*"):
        try:
            if item.is_file() and item.stat().st_mtime < cutoff:
                item.unlink()
                removed.append(item.name)
        except OSError:
            continue
    return removed
