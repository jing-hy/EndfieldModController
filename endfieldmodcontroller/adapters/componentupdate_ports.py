# SPDX-License-Identifier: AGPL-3.0-only
"""组件更新的端口实现：把 `usecases/componentupdate/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。该不该装、装哪个、按什么顺序，一律在
  `usecases/componentupdate/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `updates.py` 的写法一一对应；
* **转发用模块属性**（`_files.sbm_local_version(config)`），不用
  `from ..componentupdate.files import sbm_local_version` —— 测试按
  `componentupdate.files.sbm_local_version` 打桩时才能生效。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import edition
from .. import eff as _eff
from .. import poser as _poser
from .. import secondary_motion as _secondary_motion
from ..componentupdate import archives as _archives
from ..componentupdate import download as _download
from ..componentupdate import files as _files
from ..componentupdate import upstream as _upstream


class ComponentUpdatePorts:
    """七个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("versions", "upstream", "files", "archives", "sources", "environment",
                 "installers")

    def __init__(self) -> None:
        self.versions = VersionsAdapter()
        self.upstream = UpstreamAdapter()
        self.files = FilesAdapter()
        self.archives = ArchivesAdapter()
        self.sources = SourcesAdapter()
        self.environment = EnvironmentAdapter()
        self.installers = InstallersAdapter()


def build_ports() -> ComponentUpdatePorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return ComponentUpdatePorts()


class VersionsAdapter:
    """本地已装版本的读法。"""

    def file_version(self, path: Any) -> str:
        return _files.file_version(Path(path))

    def version_from_filename(self, directory: Any, prefix: str) -> str:
        return _files.version_from_filename(Path(directory), prefix)

    def builtin_local_version(self, config: Any, key: str) -> str:
        return _files.builtin_local_version(config, key)

    def sbm_local_version(self, config: Any) -> str:
        return _files.sbm_local_version(config)

    def poser_local_version(self, config: Any) -> str:
        return _files.poser_local_version(config)

    def eff_local_version(self, config: Any) -> str:
        return _files.eff_local_version(config)

    def rabbitfx_local_version(self, config: Any) -> str:
        return _files.rabbitfx_local_version(config)

    def rabbitfx_install_dir(self, config: Any) -> Any:
        return _files.rabbitfx_install_dir(config)

    def xxmi_versions(self, config: Any) -> dict[str, Any]:
        return _files.xxmi_versions(config)

    def dlssnr_variant_tag(self, config: Any) -> str:
        return _files.dlssnr_variant_tag(config)


class UpstreamAdapter:
    """上游通道（每个组件一条）。"""

    def reshade_latest_version(self, log: Callable[[str], None] = None) -> str:
        return _upstream.reshade_latest_version(log)

    def sbm_release_candidates(self, log: Callable[[str], None] = None) -> list[dict[str, Any]]:
        return _upstream.sbm_release_candidates(log)

    def poser_release(self) -> dict[str, Any]:
        return _upstream.poser_release()

    def poser_asset(self, release: dict[str, Any]) -> dict[str, Any]:
        return _upstream.poser_asset(release)

    def eff_release(self) -> dict[str, Any]:
        return _upstream.eff_release()

    def eff_asset(self, release: dict[str, Any]) -> dict[str, Any]:
        return _upstream.eff_asset(release)

    def rabbitfx_upstream(self, log: Callable[[str], None] = None) -> dict[str, Any]:
        return _upstream.rabbitfx_upstream(log)

    def builtin_specs(self) -> list[tuple[str, str, str, str]]:
        return _upstream.builtin_specs()

    def builtin_latest(self, repo: str, pattern: str) -> tuple[str, str, str, str]:
        return _upstream.builtin_latest(repo, pattern)


class FilesAdapter:
    """文件：先备份、后原子替换；临时目录。"""

    def is_file(self, path: Any) -> bool:
        return _files.is_file(Path(path))

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(Path(path))

    def stat_size(self, path: Any) -> int:
        return _files.stat_size(Path(path))

    def glob(self, directory: Any, pattern: str) -> list:
        return _files.glob(Path(directory), pattern)

    def read_bytes(self, path: Any) -> bytes:
        return _files.read_bytes(Path(path))

    def write_bytes_with_backup(self, target: Any, data: bytes) -> None:
        return _files.write_bytes_with_backup(Path(target), data)

    def temporary(self, prefix: str) -> Any:
        return _files.temporary(prefix)


class ArchivesAdapter:
    """安装器解包。"""

    def read_zip_member(self, setup: Any, basename: str) -> bytes | None:
        return _archives.read_zip_member(Path(setup), basename)

    def extract_with_7z(self, archive: Any, dest_dir: Any) -> Any:
        return _archives.extract_with_7z(Path(archive), Path(dest_dir))


class SourcesAdapter:
    """下载与 7z 查找。"""

    def download_file(self, url: str, dest: Any, log: Callable[[str], None] = None,
                      timeout: int = 300, *, expected_sha256: str = "") -> Any:
        return _download.download_file(url, Path(dest), log=log, timeout=timeout,
                                       expected_sha256=expected_sha256)

    def find_7z(self) -> str | None:
        return _archives.find_7z()


class EnvironmentAdapter:
    """版本形态。"""

    def is_lite(self) -> bool:
        return edition.is_lite()


class InstallersAdapter:
    """**跨域安装器**：转发到各自领域门面（这里不带任何判断）。"""

    def import_secondary_motion(self, config: Any, archive: Any,
                                log: Callable[[str], None] = None) -> dict[str, Any]:
        return _secondary_motion.import_pack(config, Path(archive), log=log)

    def import_poser(self, config: Any, archive: Any,
                     log: Callable[[str], None] = None) -> dict[str, Any]:
        return _poser.import_pack(config, Path(archive), log=log)

    def ensure_poser_pack(self, config: Any, log: Callable[[str], None] = None) -> dict[str, Any]:
        return _poser.ensure_pack(config, log=log, force=True)

    def ensure_poser_injection(self, config: Any,
                               log: Callable[[str], None] = None) -> dict[str, Any]:
        return _poser.ensure_injection(config, log=log)

    def import_eff(self, config: Any, archive: Any,
                   log: Callable[[str], None] = None) -> dict[str, Any]:
        return _eff.import_pack(config, Path(archive), log=log)

    def ensure_eff_pack(self, config: Any, log: Callable[[str], None] = None) -> dict[str, Any]:
        return _eff.ensure_pack(config, log=log, force=True)

    def ensure_eff_injection(self, config: Any,
                             log: Callable[[str], None] = None) -> dict[str, Any]:
        return _eff.ensure_injection(config, log=log)