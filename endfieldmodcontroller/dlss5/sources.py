# SPDX-License-Identifier: AGPL-3.0-only
"""取源的**动手侧**：离线依赖包优先 + 两条下载通道。

两条通道都要留（拆包前就是两条不同的路，语义不同）：
* `fetch_to` —— 带下载缓存、失败抛 `OSError`（固定 URL 的三个组件用它）；
* `download_with_report` —— 返回带 `ok / message` 的下载报告（运行库变体用它）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import fastnet, offline_deps
from ..componentupdate import download as _download
from ..config import AppConfig


def resolve_offline(config: AppConfig, key: str) -> tuple[str, str, str, str] | None:
    """离线依赖包里有没有这个组件（有就返回 `(路径, 版本, 文件名, ...)`）。"""
    return offline_deps.resolve_offline(config, key)


def fetch_to(url: str, dest: Path, *, log: Callable[[str], None] | None = None,
             timeout: int = 300) -> Path:
    return _download.download_file(url, dest, log=log, timeout=timeout)


def download_with_report(url: str, dest: Path, *, log: Callable[[str], None] | None = None,
                         timeout: int = 1800) -> Any:
    return fastnet.download(url, dest, log=log, timeout=timeout)
