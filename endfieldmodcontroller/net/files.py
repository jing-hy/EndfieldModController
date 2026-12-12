# SPDX-License-Identifier: AGPL-3.0-only
"""磁盘侧原语：哈希、原子落位、工作文件搬家、续传产物查询。

这些是「怎么动手」，判断一律不下放：要不要落位、落哪去，都由 `usecases/net/attempt.py` 决定。"""
from __future__ import annotations

import os
from pathlib import Path

from . import parts as _parts

def sha256_file(path: Path) -> str:
    """对外保留这个入口（多处调用它），实现统一在 fsutil。"""
    from .. import fsutil

    return fsutil.sha256_file(path)

def norm_sha256(value: str) -> str:
    """把 ``sha256:xxxx`` / 大小写混杂的期望值规范成纯小写十六进制。"""
    from .. import fsutil

    return fsutil.norm_sha256(value)


def prepare_target(dest: Path) -> Path:
    """建好目标文件的父目录（不存在就建），返回目标路径。"""
    target = Path(dest)
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def work_path(dest: Path) -> Path:
    """工作文件：所有下载都写它，**成功后才落位**到目标路径。"""
    target = Path(dest)
    return target.with_name(target.name + ".mcdownload")


def adopt_existing(dest: Path) -> None:
    """把已存在的目标文件（与它的分块记录）搬成工作文件，别丢已下的数据。"""
    target = Path(dest)
    work = work_path(target)
    if not work.exists() and target.is_file():
        try:
            target.replace(work)
        except OSError:
            pass
    dest_parts = _parts._parts_path(target)
    if dest_parts.is_file() and not _parts._parts_path(work).is_file():
        try:
            dest_parts.replace(_parts._parts_path(work))
        except OSError:
            pass


def stat_size(path: Path) -> int:
    """文件大小；读不到（不存在 / 无权限）就是 0。"""
    try:
        return Path(path).stat().st_size
    except OSError:
        return 0


def done_bytes(dest: Path, size: int) -> int:
    """这个目标**已经真正下到磁盘**的字节数（已完成块 + 未完成块里已落盘的那一段）。

    分块是 seek 写的，文件长度可能已经等于总量却带空洞 ⇒ 不能拿 stat_size 当进度；
    单连接/续传混着用时也只有它能把两边的进度合起来（2026-12-12 加，给爬坡换档用）。
    """
    done_spans, partial = _parts._load_parts(Path(dest), int(size or 0))
    total = sum(b - a + 1 for a, b in done_spans)
    total += sum(int(end_at) - start_at + 1 for start_at, end_at in partial.items())
    return int(total)


def is_file(path: Path) -> bool:
    return Path(path).is_file()


def unlink(path: Path) -> None:
    """删文件；删不掉就算了（路径不存在 / 被占用都不该中断流程）。"""
    try:
        Path(path).unlink()
    except OSError:
        pass


def replace(src: Path, dst: Path) -> None:
    """原子落位（同盘 rename）。"""
    os.replace(src, dst)


def touch(path: Path) -> None:
    """建一个空文件（分块写之前先占位）。"""
    Path(path).touch()
