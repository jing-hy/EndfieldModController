# SPDX-License-Identifier: AGPL-3.0-only
"""把更新包下载下来 —— 只做"拉文件"，校验与判定都在用例层。

走 fastnet.download：慢/抖时临时并发，直连不通时临时换镜像线路；它也会用
Release 提供的 sha256 做**第一道**校验。**独立复核**（大小 / sha256 / PE 头）
在 usecases/appupdate/download.py，因为那是"这份包能不能用"的判断。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable


def download(url: str, target: Any, *, digest: str = "",
             log: Callable[[str], None] | None = None,
             timeout: int = 900,
             progress: Callable[[int, int], None] | None = None) -> Any:
    """下载到 target，返回 fastnet 的 DownloadReport（形状见 net/constants.py）。"""
    from .. import fastnet

    return fastnet.download(
        url, Path(target), log=log, timeout=min(timeout, 60),
        expected_sha256=str(digest or "").replace("sha256:", "").strip(),
        progress=progress,
    )
