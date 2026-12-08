# SPDX-License-Identifier: AGPL-3.0-only
"""文件摘要：只有一个入口，复用 `fsutil` 那一份实现（口径只留一处）。"""
from __future__ import annotations

from pathlib import Path
from typing import Callable


def sha256_file(path: Path, progress: Callable[[int, int], None] | None = None) -> str:
    """复用 fsutil 的那一份实现（这里只保留对外签名与 progress 回调语义）。"""
    from .. import fsutil

    return fsutil.sha256_file(path, progress)
