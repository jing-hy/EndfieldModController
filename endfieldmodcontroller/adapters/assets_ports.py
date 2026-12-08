# SPDX-License-Identifier: AGPL-3.0-only
"""随包资产的端口实现：把 `usecases/assets/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要展开、装哪一份运行库、按什么顺序，
  一律在 `usecases/assets/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `runtime_assets.py` 的写法一一对应；
* **转发用模块属性**（`_packing.ensure_file`），不用 `from ... import ensure_file` ——
  测试按 `assets.packing.ensure_file` 打桩时才能生效；
* **串行锁是单例**：`ensure_all` 要的必须是**同一把**，所以它建在本模块顶层。
"""
from __future__ import annotations

import threading
import zipfile
from pathlib import Path
from typing import Any, Callable

from .. import dependencies, deviceinfo, edition, fastnet, fsutil, github
from ..assets import archives as _archives
from ..assets import clock as _clock
from ..assets import digest as _digest
from ..assets import packing as _packing
from ..assets import probes as _probes
from ..assets import roots as _roots
from ..assets import stamps as _stamps
from ..version import LATEST_API, REPO

#: 展开整段串行的那一把锁（进程内单例）。
#: ⚠️ 必须在这里建**一次**：每次 build_ports() 都新建的话，两个线程各拿各的锁 ⇒
#: 又会回到"并发展开同一个 165 MB 资产、临时文件互踩"（2026-10-05 那份现场）。
_ENSURE_ALL_LOCK = threading.Lock()


class AssetsPorts:
    """十一个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("roots", "files", "packing", "probes", "archives", "bundles",
                 "environment", "device", "batches", "concurrency", "clock")

    def __init__(self) -> None:
        self.roots = RootsAdapter()
        self.files = FilesAdapter()
        self.packing = PackingAdapter()
        self.probes = ProbesAdapter()
        self.archives = ArchivesAdapter()
        self.bundles = BundlesAdapter()
        self.environment = EnvironmentAdapter()
        self.device = DeviceAdapter()
        self.batches = BatchesAdapter()
        self.concurrency = ConcurrencyAdapter()
        self.clock = ClockAdapter()


def build_ports() -> AssetsPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return AssetsPorts()


class RootsAdapter:
    """候选根与清单原文。"""

    def asset_roots(self, config: Any, group: str) -> list[Path]:
        return _roots.asset_roots(config, group)

    def group_root(self, config: Any, group: str) -> Path | None:
        return _roots.group_root(config, group)

    def project_root(self) -> Path:
        return _roots.project_root()

    def read_manifest(self, root: Any) -> dict[str, Any]:
        return _roots.load_manifest(Path(root))


class FilesAdapter:
    """文件系统。"""

    def is_file(self, path: Any) -> bool:
        return Path(path).is_file()

    def is_dir(self, path: Any) -> bool:
        return Path(path).is_dir()

    def exists(self, path: Any) -> bool:
        return Path(path).exists()

    def size(self, path: Any) -> int:
        return Path(path).stat().st_size

    def mkdir(self, path: Any) -> None:
        Path(path).mkdir(parents=True, exist_ok=True)

    def glob(self, directory: Any, pattern: str) -> list[Path]:
        return sorted(Path(directory).glob(pattern))

    def iterdir(self, directory: Any) -> list[Path]:
        return list(Path(directory).iterdir())

    def move(self, source: Any, target: Any) -> None:
        import shutil

        shutil.move(str(source), str(target))

    def copy2(self, source: Any, target: Any) -> None:
        import shutil

        shutil.copy2(Path(source), Path(target))

    def replace(self, source: Any, target: Any) -> None:
        Path(source).replace(Path(target))

    def unlink(self, path: Any) -> None:
        Path(path).unlink()

    def read_json(self, path: Any) -> Any:
        return fsutil.read_json(Path(path))

    def write_json(self, path: Any, data: Any) -> None:
        fsutil.write_json(Path(path), data)

    def read_stamp(self, path: Any) -> dict[str, Any]:
        return _stamps.read_stamp(Path(path))

    def write_stamp(self, path: Any, payload: dict[str, Any]) -> None:
        _stamps.write_stamp(Path(path), payload)

    def sha256(self, path: Any) -> str:
        return _digest.sha256_file(Path(path))

    def staging_path(self, target: Any) -> Path:
        return _packing.staging_path(Path(target))

    def import_staging_path(self, directory: Any) -> Path:
        return _packing.import_staging_path(Path(directory))


class PackingAdapter:
    """分卷解压与落位。"""

    def ensure_file(self, config: Any, name: str, entry: dict[str, Any], root: Any, *,
                    group: str = "", progress: Any = None,
                    log: Callable[[str], None] = None, force: bool = False,
                    verify: bool = False, install_as: str = "") -> Any:
        return _packing.ensure_file(config, name, entry, Path(root), group=group,
                                    progress=progress, log=log, force=force,
                                    verify=verify, install_as=install_as)

    def copy_plain_dll(self, config: Any, source: Any, target: Any, *,
                       log: Callable[[str], None] = None) -> Any:
        return _packing.copy_plain_dll(config, None if source is None else Path(source),
                                       Path(target), log=log)


class ProbesAdapter:
    """fatbin 架构探测。"""

    def dll_architectures(self, path: Any) -> set[int]:
        return _probes.dll_architectures(Path(path))


class ArchivesAdapter:
    """zip 包（异常统一成 OSError，用例层不必认识 zipfile）。"""

    def names(self, path: Any) -> list[str]:
        try:
            return _archives.member_names(Path(path))
        except zipfile.BadZipFile as exc:
            raise OSError(str(exc)) from exc

    def inspect(self, path: Any) -> dict[str, Any]:
        try:
            names = _archives.member_names(Path(path))
            with zipfile.ZipFile(path) as archive:
                return _archives.inspect_assets_zip(archive, names)
        except zipfile.BadZipFile as exc:
            raise OSError(str(exc)) from exc

    def extract_bundle(self, path: Any, dest_root: Any) -> int:
        return _archives.extract_bundle(Path(path), Path(dest_root))

    def copy_member(self, path: Any, member: str, dest: Any) -> None:
        _archives.copy_member(Path(path), member, Path(dest))


class BundlesAdapter:
    """资产包来源（Release 查询 / API / 下载）。"""

    def latest_release(self, repo: str, *, prefer_api: bool = False) -> Any:
        return github.releases_latest(repo, prefer_api=prefer_api)

    def api_get(self, url: str) -> Any:
        return github.api_get(url)

    def download(self, url: str, target: Any, *, log: Callable[[str], None] = None,
                 expected_sha256: str = "") -> Any:
        return fastnet.download(url, Path(target), log=log, expected_sha256=expected_sha256)

    def repo(self) -> str:
        return REPO

    def latest_api(self) -> str:
        return LATEST_API


class EnvironmentAdapter:
    """版本形态（Lite）。"""

    def is_lite(self) -> bool:
        return edition.is_lite()


class DeviceAdapter:
    """本机显卡。"""

    def best_sm(self) -> int | None:
        return deviceinfo.best_rtx_sm()

    def runtime_variant(self, sm: int | None) -> str:
        return deviceinfo.dlss5_runtime_variant(sm)

    def sm_label(self, sm: int | None) -> str:
        return deviceinfo._sm_label(sm)


class BatchesAdapter:
    """批量重试（次数上限仍由 dependencies 那一处定）。"""

    def max_retries(self) -> int:
        return dependencies.MAX_BATCH_RETRIES

    def run_with_retry(self, items: list[Any], worker: Callable[[Any, int], Any]) -> tuple:
        return dependencies.run_batch_with_retry(list(items), worker)


class ConcurrencyAdapter:
    """整段串行的那把锁（返回模块级单例）。"""

    def ensure_all_lock(self) -> threading.Lock:
        return _ENSURE_ALL_LOCK


class ClockAdapter:
    """时间。"""

    def now(self) -> int:
        return _clock.Clock().now()

    def stamp(self) -> str:
        return _clock.Clock().stamp()

    def sleep(self, seconds: float) -> None:
        _clock.Clock().sleep(seconds)