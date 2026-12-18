# SPDX-License-Identifier: AGPL-3.0-only
"""组件更新的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/componentupdate/check.py    （查哪几段、段落怎么判）
            ↓ 只依赖
    usecases/componentupdate/ports.py    （本文件：Protocol）
            ↑ 实现
    adapters/componentupdate_ports.py    （薄转发，零判断）

⚠️ 本文件不 import `adapters/`、不 import `componentupdate/*` 的实现：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]


class Versions(Protocol):
    """**本地已装版本**的读法（各组件的 marker / version.txt / 文件名 / XXMI 配置）。"""

    def file_version(self, path: Any) -> str: ...

    def version_from_filename(self, directory: Any, prefix: str) -> str: ...

    def builtin_local_version(self, config: Any, key: str) -> str: ...

    def sbm_local_version(self, config: Any) -> str: ...

    def poser_local_version(self, config: Any) -> str: ...

    def eff_local_version(self, config: Any) -> str: ...

    def rabbitfx_local_version(self, config: Any) -> str: ...

    def rabbitfx_install_dir(self, config: Any) -> Any: ...

    def xxmi_versions(self, config: Any) -> dict[str, Any]: ...

    def dlssnr_variant_tag(self, config: Any) -> str: ...


class Upstream(Protocol):
    """上游通道：每个组件各有各的那一条（不合并）。"""

    def reshade_latest_version(self, log: Logger = None) -> str: ...

    def sbm_release_candidates(self, log: Logger = None) -> list[dict[str, Any]]: ...

    def poser_release(self) -> dict[str, Any]: ...

    def poser_asset(self, release: dict[str, Any]) -> dict[str, Any]: ...

    def eff_release(self) -> dict[str, Any]: ...

    def eff_asset(self, release: dict[str, Any]) -> dict[str, Any]: ...

    def rabbitfx_upstream(self, log: Logger = None) -> dict[str, Any]: ...

    def builtin_specs(self) -> list[tuple[str, str, str, str]]: ...

    def builtin_latest(self, repo: str, pattern: str) -> tuple[str, str, str, str]: ...


class Files(Protocol):
    """文件：存在性 / 大小 / 列目录 / 读字节，先备份、后原子替换；临时目录。

    这些是「怎么动手」，判断一律不上来："有没有新版""要不要装"都由本域用例层决定。"""

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def stat_size(self, path: Any) -> int: ...

    def glob(self, directory: Any, pattern: str) -> list: ...

    def read_bytes(self, path: Any) -> bytes: ...

    def write_bytes_with_backup(self, target: Any, data: bytes) -> None: ...

    def temporary(self, prefix: str) -> Any: ...


class Archives(Protocol):
    """安装器解包：标准 zip 优先、7z 兜底。"""

    def read_zip_member(self, setup: Any, basename: str) -> bytes | None: ...

    def extract_with_7z(self, archive: Any, dest_dir: Any) -> Any: ...


class Sources(Protocol):
    """下载与 7z 查找。"""

    def download_file(self, url: str, dest: Any, log: Logger = None, timeout: int = 300,
                      *, expected_sha256: str = "") -> Any: ...

    def find_7z(self) -> str | None: ...


class Environment(Protocol):
    """当前版本形态：Lite 时整条 ReShade 链路都不该动。"""

    def is_lite(self) -> bool: ...


class Installers(Protocol):
    """**跨域安装器**：乳摇工具包导入 / Poser 安装包与向导。

    这些动作的实现归**各自的领域门面**（`secondary_motion` / `poser`），
    用例层不认识那些门面，只在这里声明形状，由适配器转发过去。
    """

    def import_secondary_motion(self, config: Any, archive: Any, log: Logger = None) -> dict[str, Any]: ...

    def import_poser(self, config: Any, archive: Any, log: Logger = None) -> dict[str, Any]: ...

    def ensure_poser_pack(self, config: Any, log: Logger = None) -> dict[str, Any]: ...

    def ensure_poser_injection(self, config: Any, log: Logger = None) -> dict[str, Any]: ...

    def import_eff(self, config: Any, archive: Any, log: Logger = None) -> dict[str, Any]: ...

    def ensure_eff_pack(self, config: Any, log: Logger = None) -> dict[str, Any]: ...

    def ensure_eff_injection(self, config: Any, log: Logger = None) -> dict[str, Any]: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    versions: Versions
    upstream: Upstream
    files: Files
    archives: Archives
    sources: Sources
    environment: Environment
    installers: Installers
