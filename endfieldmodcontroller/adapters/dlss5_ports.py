# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 组件的端口实现：把 `usecases/dlss5/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要装、装哪个、按什么顺序，一律在 `usecases/dlss5/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `dlss5_fetcher.py` 的写法一一对应；
* **转发用模块属性**（`_archives.open_archive`），不用 `from ... import open_archive` ——
  测试按 `dlss5.archives.open_archive` 打桩时才能生效。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import dependencies, edition
from ..dlss5 import archives as _archives
from ..dlss5 import files as _files
from ..dlss5 import runtime as _runtime
from ..dlss5 import sources as _sources
from ..dlss5 import upstream as _upstream


class Dlss5Ports:
    """七个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "archives", "upstream", "sources", "runtime", "environment", "batches")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.archives = ArchivesAdapter()
        self.upstream = UpstreamAdapter()
        self.sources = SourcesAdapter()
        self.runtime = RuntimeAdapter()
        self.environment = EnvironmentAdapter()
        self.batches = BatchesAdapter()


def build_ports() -> Dlss5Ports:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return Dlss5Ports()


class FilesAdapter:
    """文件与 marker。"""

    def is_file(self, path: Any) -> bool:
        return _files.is_file(Path(path))


    def read_marker(self, config: Any) -> dict[str, Any]:
        return _files.read_marker(config)

    def write_marker(self, config: Any, key: str, version: str,
                     extra: dict[str, Any] | None = None) -> None:
        return _files.write_marker(config, key, version, extra)

    def write_atomic(self, target: Any, data: bytes, *, log: Callable[[str], None] = None,
                     backup: bool = True) -> None:
        return _files.write_atomic(Path(target), data, log=log, backup=backup)

    def replace(self, src: Any, dst: Any) -> None:
        Path(src).replace(Path(dst))

    def unlink(self, path: Any) -> None:
        Path(path).unlink()

    def staging_path(self, target: Any) -> Path:
        return _files.staging_path(Path(target))

    def temporary(self, prefix: str) -> Any:
        return _files.temporary(prefix)


class ArchivesAdapter:
    """压缩包。"""

    def open_archive(self, path: Any) -> Any:
        return _archives.open_archive(Path(path))

    def members(self, archive: Any) -> list[str]:
        return _archives.members(archive)

    def members_by_basename(self, archive: Any, basename: str) -> list[str]:
        return _archives.members_by_basename(archive, basename)

    def read_member(self, archive: Any, member: str) -> bytes:
        return _archives.read_member(archive, member)

    def extract_member(self, archive: Any, member: str, dest: Any) -> None:
        return _archives.extract_member(archive, member, Path(dest))

    def extract_with_external_tool(self, path: Any, dest: Any, basename: str = "") -> bytes | None:
        return _archives.extract_with_external_tool(Path(path), Path(dest), basename)


class UpstreamAdapter:
    """上游事实。"""

    def reshade_latest_version(self, log: Callable[[str], None] = None) -> str:
        return _upstream.reshade_latest_version(log)

    def latest_release(self, repo: str) -> dict[str, Any]:
        return _upstream.latest_release(repo)

    def latest_commit(self, repo: str, branch: str = "main") -> str:
        return _upstream.latest_commit(repo, branch)

    def release_by_tag(self, repo: str, tag: str) -> dict[str, Any]:
        return _upstream.release_by_tag(repo, tag)

    def file_version(self, path: Any) -> str:
        return _upstream.file_version(Path(path))


class SourcesAdapter:
    """取源。"""

    def resolve_offline(self, config: Any, key: str) -> tuple[str, str, str, str] | None:
        return _sources.resolve_offline(config, key)

    def fetch_to(self, url: str, dest: Any, *, log: Callable[[str], None] = None,
                 timeout: int = 300) -> Any:
        return _sources.fetch_to(url, Path(dest), log=log, timeout=timeout)

    def download_with_report(self, url: str, dest: Any, *, log: Callable[[str], None] = None,
                             timeout: int = 1800) -> Any:
        return _sources.download_with_report(url, Path(dest), log=log, timeout=timeout)


class RuntimeAdapter:
    """运行库与显卡架构。"""

    def best_sm(self) -> int | None:
        return _runtime.best_sm()

    def group_root(self, config: Any, group: str) -> Any:
        return _runtime.group_root(config, group)

    def resolve_path(self, config: Any, value: str) -> Any:
        return _runtime.resolve_path(config, value)

    def dll_architectures(self, path: Any) -> set[int]:
        return _runtime.dll_architectures(Path(path))

    def ensure_dlssnr(self, config: Any, *, log: Callable[[str], None] = None,
                      force: bool = False) -> Any:
        return _runtime.ensure_dlssnr(config, log=log, force=force)


class EnvironmentAdapter:
    """版本形态。"""

    def is_lite(self) -> bool:
        return edition.is_lite()


class BatchesAdapter:
    """批量重试。"""

    def retry_limit(self) -> int:
        return dependencies.MAX_BATCH_RETRIES

    def run_with_retry(self, items: list[Any], worker: Callable[[Any, int], Any], *,
                       on_retry: Callable[[int, list[Any]], None] | None = None) -> tuple:
        return dependencies.run_batch_with_retry(items, worker, on_retry=on_retry)
