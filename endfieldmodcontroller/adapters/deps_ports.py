# SPDX-License-Identifier: AGPL-3.0-only
"""依赖清单与下载的端口实现：把 `usecases/deps/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要更新、装到哪、是否已最新，一律在
  `usecases/deps/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `dependencies.py` 的写法一一对应；
* **转发用模块属性**（`_cache_download.download_for_spec`），不用 `from ... import x` ——
  测试按 `deps.cache_download.download` 打桩时才能生效。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Sequence

from .. import core as _core
from ..deps import cache_download as _cache_download
from ..deps import install_files as _install_files
from ..deps import manifest as _manifest


class DepsPorts:
    """三个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "library", "packages")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.library = LibraryAdapter()
        self.packages = PackagesAdapter()


def build_ports() -> DepsPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return DepsPorts()


class FilesAdapter:
    """文件与来源 marker。"""

    def is_dir(self, path: Any) -> bool:
        return _install_files.is_dir(Path(path))

    def is_file(self, path: Any) -> bool:
        return _install_files.is_file(Path(path))

    def read_manifest_json(self, path: Any) -> dict[str, Any]:
        return _manifest.load_manifest_json(Path(path))

    def read_marker(self, install_dir: Any) -> dict[str, Any]:
        return _install_files.read_marker(Path(install_dir))

    def write_marker(self, install_dir: Any, key: str, remote_version: str, source: str) -> None:
        return _install_files.write_marker(Path(install_dir), key, remote_version, source)

    def temporary(self, prefix: str) -> Any:
        return _install_files.temporary(prefix)


class LibraryAdapter:
    """库域查询：这个 Mod 需要哪些依赖。"""

    def required_dependency_names(self, mods: Sequence[Any]) -> list[str]:
        return _core.collect_required_dependency_names(list(mods))


class PackagesAdapter:
    """安装包：按来源取回、解包并落位。"""

    def download_for_spec(self, spec: Any, work_dir: Any,
                          chunk_callback: Callable[[int, int], None] | None = None) -> tuple[Any, str]:
        return _cache_download.download_for_spec(spec, Path(work_dir), chunk_callback)

    def install_from_archive(self, archive: Any, install_dir: Any, *, extract: bool = True,
                             strip_root: bool = True) -> None:
        return _install_files.install_from_archive(
            Path(archive), Path(install_dir), extract=extract, strip_root=strip_root)
