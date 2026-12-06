# SPDX-License-Identifier: AGPL-3.0-only
"""URL 的两件小事：取主机名、判断能不能套镜像前缀。

领域层不 import `urllib`（红线），需要主机名时报端口 `Environment.host_of()`，
所以这两个函数住在接口层。"""
from __future__ import annotations

from urllib.parse import urlsplit

from .constants import MIRRORABLE_HOSTS

def _host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""

def _mirrorable(url: str) -> bool:
    """这个 URL 能不能套镜像前缀？（Release 资产 / raw 文件 / 整仓下载）"""
    try:
        host = urlsplit(url).netloc.lower()
    except ValueError:
        return False
    return host in MIRRORABLE_HOSTS
