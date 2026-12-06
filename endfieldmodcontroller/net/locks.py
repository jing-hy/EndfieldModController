# SPDX-License-Identifier: AGPL-3.0-only
"""下载目标文件的进程内互斥锁：同一个文件（大小写/相对路径不同也算）只允许一个任务在写。

改用不同锁 = 两个任务共写同一个分块临时文件，可能写出长度正确、内容带空洞的坏包。"""
from __future__ import annotations

import threading
from pathlib import Path

_DOWNLOAD_LOCKS: dict[str, threading.Lock] = {}
_DOWNLOAD_LOCKS_GUARD = threading.Lock()


def _destination_lock(dest: Path) -> threading.Lock:
    """每个目标文件一把进程内锁（大小写/相对路径不同也算同一个文件）。"""
    try:
        key = str(dest.resolve()).lower()
    except OSError:
        key = str(dest).lower()
    with _DOWNLOAD_LOCKS_GUARD:
        lock = _DOWNLOAD_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _DOWNLOAD_LOCKS[key] = lock
        return lock
