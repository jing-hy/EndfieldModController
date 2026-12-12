# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载的端口实现：把 `usecases/moddl/ports.py` 的每个方法**薄转发**到 `moddownload/*`。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。收哪个地址、能不能解压、这一版要下哪些文件，
  一律在 `usecases/moddl/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `moddl.py` 的写法一一对应；
* **转发用模块属性**（`_download_file.transfer`），不用 `from ... import transfer` ——
  测试按 `moddownload.download_file.transfer` 打桩时才能生效。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ..moddownload import download_file as _download_file
from ..moddownload import gamebanana as _gamebanana
from ..moddownload import naming as _naming
from ..moddownload import paths as _paths
from ..moddownload import sidecar as _sidecar
from ..moddownload import sniff as _sniff
from ..moddownload.constants import MOD_DOWNLOAD_DEAD_MBPS, EXTRA_TIMEOUT

Logger = Callable[[str], None]


class ModdlPorts:
    """七个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("transfers", "files", "naming", "sniff", "sidecar",
                 "upstream", "paths")

    def __init__(self) -> None:
        self.transfers = TransfersAdapter()
        self.files = FilesAdapter()
        self.naming = NamingAdapter()
        self.sniff = SniffAdapter()
        self.sidecar = SidecarAdapter()
        self.upstream = UpstreamAdapter()
        self.paths = PathsAdapter()


def build_ports() -> ModdlPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return ModdlPorts()


class TransfersAdapter:
    """落盘下载与档位。"""

    def transfer(self, url: str, target: Any, *,
                 progress: Callable[[int, int], None] | None = None,
                 timeout: int = 600, log: Logger | None = None, policy: str = "",
                 dead_mbps: float = MOD_DOWNLOAD_DEAD_MBPS,
                 cancel: Callable[[], bool] | None = None) -> None:
        return _download_file.transfer(url, Path(target), progress=progress, timeout=timeout,
                                       log=log, policy=policy, dead_mbps=dead_mbps,
                                       cancel=cancel)

    def policy(self) -> str:
        return _download_file.policy()


class FilesAdapter:
    """目录与落点。"""

    def make_dirs(self, directory: Any) -> None:
        return _naming.make_dirs(Path(directory))

    def unique_path(self, directory: Any, name: str) -> Any:
        return _naming.unique_path(Path(directory), name)

    def stat_size(self, path: Any) -> int:
        try:
            return Path(path).stat().st_size
        except OSError:
            return 0



class NamingAdapter:
    """URL 的字面拆解。"""

    def url_parts(self, url: str) -> tuple[str, str, str]:
        return _naming.url_parts(url)

    def unquote(self, text: str) -> str:
        return _naming.unquote(text)


class SniffAdapter:
    """认文件头与按内容补后缀。"""

    def sniff_suffix(self, path: Any) -> str:
        return _sniff.sniff_suffix(Path(path))

    def rename_with_suffix(self, path: Any, suffix: str) -> Any:
        return _sniff.rename_with_suffix(Path(path), suffix)


class SidecarAdapter:
    """给人看的 download-info.json。"""

    def write_download_info(self, mod_dir: Any, *, source_url: str = "",
                            file_url: str = "", file_name: str = "", title: str = "",
                            author: str = "", version: str = "", game: str = "",
                            page: str = "", site: str = "",
                            site_category: str = "") -> Any:
        return _sidecar.write_download_info(
            Path(mod_dir), source_url=source_url, file_url=file_url, file_name=file_name,
            title=title, author=author, version=version, game=game, page=page, site=site,
            site_category=site_category)


class UpstreamAdapter:
    """香蕉网取数。"""

    def profile_payload(self, mod_id: int, *, timeout: int = EXTRA_TIMEOUT,
                        cancel: Callable[[], bool] | None = None) -> Any:
        return _gamebanana.profile_payload(mod_id, timeout=timeout, cancel=cancel)

    def updates_payload(self, mod_id: int, *, timeout: int = EXTRA_TIMEOUT,
                        cancel: Callable[[], bool] | None = None) -> Any:
        return _gamebanana.updates_payload(mod_id, timeout=timeout, cancel=cancel)

    def download_cover(self, url: str, dest_dir: Any, *, name: str = "",
                       timeout: int = EXTRA_TIMEOUT,
                       cancel: Callable[[], bool] | None = None) -> Any:
        return _gamebanana.download_cover(url, Path(dest_dir), name=name, timeout=timeout,
                                          cancel=cancel)


class PathsAdapter:
    """下载目录与续传产物。"""

    def downloads_dir(self, config: Any) -> Any:
        return _paths.downloads_dir(config)

    def discard_partial(self, target: Any, *, log: Logger | None = None) -> list[str]:
        return _paths.discard_partial(Path(target), log=log)
