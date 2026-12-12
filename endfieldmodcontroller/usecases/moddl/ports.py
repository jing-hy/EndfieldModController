# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/moddl/download.py  （先确认地址、再取什么名、什么时候判失败）
            ↓ 只依赖
    usecases/moddl/ports.py     （本文件：Protocol）
            ↑ 实现
    adapters/moddl_ports.py     （薄转发到 moddownload/*，零判断）

⚠️ 本文件不 import `adapters/`、不 import `moddownload/*` 的实现：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 进度回调：(已下, 总数)。
Progress = Callable[[int, int], None]
#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]
#: 取消判据（用户点了「暂停 / 终止」）。
Cancel = Callable[[], bool] | None


class Transfers(Protocol):
    """落盘下载：透传档位与取消；用户叫停抛 `Stopped`（不是失败）。"""

    def transfer(self, url: str, target: Any, *, progress: Progress = None,
                 timeout: int = 600, log: Logger = None, policy: str = "",
                 dead_mbps: float = 0.0, cancel: Cancel = None) -> None: ...

    def policy(self) -> str: ...


class Files(Protocol):
    """目录与落点：建目录、挑一个不冲突的名字、问文件多大。"""

    def make_dirs(self, directory: Any) -> None: ...

    def unique_path(self, directory: Any, name: str) -> Any: ...

    def stat_size(self, path: Any) -> int: ...


class Naming(Protocol):
    """URL 的字面拆解（用例层不 import urllib，改问这里）。"""

    def url_parts(self, url: str) -> tuple[str, str, str]: ...

    def unquote(self, text: str) -> str: ...


class Sniff(Protocol):
    """认文件头，并按内容给文件补后缀（只改名、不动内容）。"""

    def sniff_suffix(self, path: Any) -> str: ...

    def rename_with_suffix(self, path: Any, suffix: str) -> Any: ...


class Sidecar(Protocol):
    """给人看的 `download-info.json`：写进 Mod 自己的文件夹。"""

    def write_download_info(self, mod_dir: Any, *, source_url: str = "", file_url: str = "",
                            file_name: str = "", title: str = "", author: str = "",
                            version: str = "", game: str = "", page: str = "",
                            site: str = "", site_category: str = "") -> Any: ...


class Upstream(Protocol):
    """香蕉网（GameBanana）的取数原语：原始对象 + 封面图。"""

    def profile_payload(self, mod_id: int, *, timeout: int = 25, cancel: Cancel = None) -> Any: ...

    def updates_payload(self, mod_id: int, *, timeout: int = 25, cancel: Cancel = None) -> Any: ...

    def download_cover(self, url: str, dest_dir: Any, *, name: str = "", timeout: int = 25,
                       cancel: Cancel = None) -> Any: ...


class Paths(Protocol):
    """下载目录与续传产物：落地目录在哪、失败时把哪些半成品清掉。"""

    def downloads_dir(self, config: Any) -> Any: ...

    def discard_partial(self, target: Any, *, log: Logger = None) -> list[str]: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    transfers: Transfers
    files: Files
    naming: Naming
    sniff: Sniff
    sidecar: Sidecar
    upstream: Upstream
    paths: Paths
