# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 组件的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/dlss5/install.py   （要不要装、按什么顺序装）
            ↓ 只依赖
    usecases/dlss5/ports.py     （本文件：Protocol）
            ↑ 实现
    adapters/dlss5_ports.py     （薄转发到 dlss5/*，零判断）

⚠️ 本文件不 import `adapters/`、不 import `dlss5/*` 的实现：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]


class Files(Protocol):
    """文件与 marker：原子写、同内容免写、备份、临时目录。"""

    def is_file(self, path: Any) -> bool: ...

    def read_marker(self, config: Any) -> dict[str, Any]: ...

    def write_marker(self, config: Any, key: str, version: str,
                     extra: dict[str, Any] | None = None) -> None: ...

    def write_atomic(self, target: Any, data: bytes, *, log: Logger = None,
                     backup: bool = True) -> None: ...

    def replace(self, src: Any, dst: Any) -> None: ...

    def staging_path(self, target: Any) -> Any: ...

    def unlink(self, path: Any) -> None: ...

    def temporary(self, prefix: str) -> Any: ...


class Archives(Protocol):
    """压缩包：打开、按 basename 找成员、读成员、分块解出。"""

    def open_archive(self, path: Any) -> Any: ...

    def members(self, archive: Any) -> list[str]: ...

    def members_by_basename(self, archive: Any, basename: str) -> list[str]: ...

    def read_member(self, archive: Any, member: str) -> bytes: ...

    def extract_member(self, archive: Any, member: str, dest: Any) -> None: ...

    def extract_with_external_tool(self, path: Any, dest: Any, basename: str = "") -> bytes | None: ...


class Upstream(Protocol):
    """上游事实：版本号、release、提交、已装文件版本。"""

    def reshade_latest_version(self, log: Logger = None) -> str: ...

    def latest_release(self, repo: str) -> dict[str, Any]: ...

    def latest_commit(self, repo: str, branch: str = "main") -> str: ...

    def release_by_tag(self, repo: str, tag: str) -> dict[str, Any]: ...

    def file_version(self, path: Any) -> str: ...


class Sources(Protocol):
    """取源：离线依赖包优先 + 两条下载通道。"""

    def resolve_offline(self, config: Any, key: str) -> tuple[str, str, str, str] | None: ...

    def fetch_to(self, url: str, dest: Any, *, log: Logger = None,
                 timeout: int = 300) -> Any: ...

    def download_with_report(self, url: str, dest: Any, *, log: Logger = None,
                             timeout: int = 1800) -> Any: ...


class Runtime(Protocol):
    """运行库与显卡架构（本机事实 + 落位）。"""

    def best_sm(self) -> int | None: ...

    def group_root(self, config: Any, group: str) -> Any: ...

    def resolve_path(self, config: Any, value: str) -> Any: ...

    def dll_architectures(self, path: Any) -> set[int]: ...

    def ensure_dlssnr(self, config: Any, *, log: Logger = None, force: bool = False) -> Any: ...


class Environment(Protocol):
    """当前版本形态：Lite 时整条 ReShade / DLSS5 下载链都不该动。"""

    def is_lite(self) -> bool: ...


class Batches(Protocol):
    """批量：先全跑一遍，失败项最后集中重试（次数上限在接口层常量里）。"""

    def retry_limit(self) -> int: ...

    def run_with_retry(self, items: list[Any], worker: Callable[[Any, int], Any], *,
                       on_retry: Callable[[int, list[Any]], None] | None = None) -> tuple: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    archives: Archives
    upstream: Upstream
    sources: Sources
    runtime: Runtime
    environment: Environment
    batches: Batches
