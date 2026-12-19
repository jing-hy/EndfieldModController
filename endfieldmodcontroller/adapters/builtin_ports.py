# SPDX-License-Identifier: AGPL-3.0-only
"""内置组件的端口实现：把 `usecases/builtin/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要装、装哪个、按什么顺序，一律在
  `usecases/builtin/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `runtime_deps.py` 的写法一一对应；
* **转发用模块属性**（`_files.read_marker`），不用 `from ... import read_marker` ——
  测试按 `builtin.files.read_marker` 打桩时才能生效。
* 跨域（github / offline_deps / dependencies / crashwatch / game_clean /
  reshade_integration / initialize / launcher / fsutil）也在这里接门面：
  领域层不认识它们，换实现只改这个文件。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import crashwatch as _crashwatch
from .. import dependencies as _dependencies
from .. import edition as _edition
from .. import game_clean as _game_clean
from .. import reshade_integration as _reshade_integration
from ..launch import efmi_layout as _efmi_layout
from ..builtin import archives as _archives
from ..builtin import files as _files
from ..builtin import notes as _notes
from ..builtin import offline as _offline
from ..builtin import procs as _procs
from ..builtin import targets as _targets
from ..builtin import upstream as _upstream
from ..builtin import vcruntime as _vcruntime


class BuiltinPorts:
    """十一个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "archives", "upstream", "offline", "processes", "targets",
                 "launcher", "crashwatch", "game", "vc_runtime", "batches")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.archives = ArchivesAdapter()
        self.upstream = UpstreamAdapter()
        self.offline = OfflineAdapter()
        self.processes = ProcessesAdapter()
        self.targets = TargetsAdapter()
        self.launcher = LauncherAdapter()
        self.crashwatch = CrashwatchAdapter()
        self.game = GameAdapter()
        self.vc_runtime = VcRuntimeAdapter()
        self.batches = BatchesAdapter()


def build_ports() -> BuiltinPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return BuiltinPorts()


class FilesAdapter:
    """文件与 marker。"""

    def is_file(self, path: Any) -> bool:
        return _files.is_file(Path(path))

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(Path(path))

    def files_under(self, root: Any) -> list[Any]:
        return _files.files_under(Path(root))

    def read_bytes(self, path: Any) -> bytes:
        return _files.read_bytes(Path(path))

    def file_size(self, path: Any) -> int:
        return _files.file_size(Path(path))

    def write_bytes_atomic(self, path: Any, data: bytes) -> None:
        return _files.write_bytes_atomic(Path(path), data)

    def read_marker(self, root: Any) -> dict[str, Any]:
        return _files.read_marker(Path(root))

    def write_marker(self, root: Any, data: dict[str, Any]) -> None:
        return _files.write_marker(Path(root), data)

    def same_content(self, left: Any, right: Any) -> bool:
        return _files.same_content(Path(left), Path(right))

    def sha256_file(self, path: Any) -> str:
        return _files.sha256_file(Path(path))

    def snapshot_files(self, root: Any, names: tuple[str, ...]) -> dict[str, bytes]:
        return _files.snapshot_files(Path(root), names)

    def restore_files(self, root: Any, saved: dict[str, bytes]) -> list[str]:
        return _files.restore_files(Path(root), saved)

    def temporary(self, prefix: str) -> Any:
        return _files.temporary(prefix)

    def library_conflict(self, library_root: Any, target: Any) -> str:
        return _files.library_conflict(library_root, target)


class ArchivesAdapter:
    """压缩包。"""

    def fetch(self, url: str, dest: Any, *,
              chunk_callback: Callable[[int, int], None] | None = None,
              expected_sha256: str = "", log: Callable[[str], None] = None) -> Any:
        return _archives.fetch(url, Path(dest), chunk_callback=chunk_callback,
                               expected_sha256=expected_sha256, log=log)

    def fetch_bytes(self, url: str, *, expected_sha256: str = "") -> bytes:
        return _archives.fetch_bytes(url, expected_sha256=expected_sha256)

    def extract_archive(self, archive: Any, dest: Any) -> None:
        return _archives.extract_archive(Path(archive), Path(dest))

    def pick_members(self, root: Any, names: tuple[str, ...], *, parent: str = "") -> list[Any]:
        return _archives.pick_members(Path(root), names, parent=parent)

    def merge_tree(self, staging: Any, target: Any) -> None:
        return _archives.merge_tree(Path(staging), Path(target))

    def install_archive(self, url: str, asset_name: str, target: Any,
                        byte_progress: Any = None, index: int = 1, total: int = 1,
                        key: str = "builtin", expected_sha256: str = "",
                        log: Callable[[str], None] = None) -> None:
        return _archives.install_archive(url, asset_name, Path(target), byte_progress,
                                          index, total, key,
                                          expected_sha256=expected_sha256, log=log)


class UpstreamAdapter:
    """上游事实。"""

    def latest_release(self, repo: str) -> dict[str, Any]:
        return _upstream.latest_release(repo)

    def latest_release_asset(self, repo: str, pattern: str, *,
                             include_prerelease: bool = False) -> tuple[str, str, str, str]:
        return _upstream.latest_release_asset(repo, pattern,
                                              include_prerelease=include_prerelease)

    def release_info(self, repo: str) -> dict[str, Any]:
        return _upstream.release_info(repo)

    def asset_url(self, release: dict[str, Any], name: str) -> str:
        return _upstream.asset_url(release, name)

    def streamline_asset(self) -> tuple[str, str, str, str]:
        return _upstream.streamline_asset()


class OfflineAdapter:
    """离线依赖包。"""

    def resolve_offline(self, config: Any, key: str) -> tuple[str, str, str, str] | None:
        return _offline.resolve_offline(config, key)

    def find_asset(self, config: Any, asset_name: str) -> Any:
        return _offline.find_asset(config, asset_name)

    def entry_for(self, config: Any, key: str) -> dict[str, Any] | None:
        return _offline.entry_for(config, key)


class ProcessesAdapter:
    """本机进程。"""

    def launcher_running(self) -> bool:
        return _procs.launcher_running()


class TargetsAdapter:
    """目标根。"""

    def find_xxmi_exe(self, root: Any) -> Any:
        return _targets.find_xxmi_exe(Path(root))

    def looks_like_xxmi_root(self, path: Any) -> bool:
        return _targets.looks_like_xxmi_root(Path(path))


class LauncherAdapter:
    """XXMI 门面。"""

    def note(self, config: Any, message: str) -> None:
        return _notes.note(config, message)

    def log(self, config: Any, message: str) -> None:
        return _notes.log(config, message)

    def importer_folder(self, config: Any) -> dict[str, Any]:
        # 直取实现模块（`launcher` 门面在模块级 import 本域门面，走它会成环，见 notes.py）
        return _efmi_layout.xxmi_importer_folder(config)

    def is_lite(self) -> bool:
        return _edition.is_lite()


class CrashwatchAdapter:
    """崩溃取证判据。"""

    def manifest_broken(self, config: Any) -> str:
        return _crashwatch.streamline_manifest_broken(config)


class GameAdapter:
    """游戏目录与统一备份。"""

    def detect_game_dir(self, config: Any) -> str:
        return _reshade_integration.detect_game_dir(config, prefer_actual=True)

    def backup_files(self, config: Any, game_dir: Any, names: list[str], *,
                     kind: str, note: str,
                     log: Callable[[str], None] = None) -> dict[str, Any]:
        return _game_clean.backup_files(config, Path(game_dir), names,
                                        kind=kind, note=note, log=log)


class VcRuntimeAdapter:
    """VC++ 运行库（系统组件）。"""

    def missing_versions(self) -> dict[str, Any]:
        return _vcruntime.versions()

    def summary(self, found: dict[str, Any]) -> str:
        return _vcruntime.summary(found)

    def url(self) -> str:
        return _vcruntime.url()

    def system32_dir(self) -> Any:
        return _vcruntime.system32_dir()


class BatchesAdapter:
    """批量重试。"""

    def retry_limit(self) -> int:
        return _dependencies.MAX_BATCH_RETRIES

    def run_with_retry(self, items: list[Any], worker: Callable[[Any, int], Any], *,
                       on_retry: Callable[[int, list[Any]], None] | None = None) -> tuple:
        return _dependencies.run_batch_with_retry(items, worker, on_retry=on_retry)
