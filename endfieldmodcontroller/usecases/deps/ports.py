# SPDX-License-Identifier: AGPL-3.0-only
"""依赖清单与下载的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/deps/batch.py    （先全部跑一遍、再对失败项重试 3 次）
            ↓ 只依赖
    usecases/deps/ports.py    （本文件：Protocol）
            ↑ 实现
    adapters/deps_ports.py    （薄转发到 deps/*，零判断）

⚠️ 本文件不 import `adapters/`、不 import `deps/*` 的实现：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol, Sequence

#: 下载进度回调：(已收字节, 总字节)。
ChunkCallback = Callable[[int, int], None] | None


class Files(Protocol):
    """文件与来源 marker：看「在不在」、读清单原始 JSON、marker 读写、临时目录。

    界线（#65）：**文件系统动作一律经端口**，只读查询也不例外 —— 「上次那份还在位吗」
    是由接口层去看的事实，领域只拿结论决定「要不要装」（判断留在这里）。
    """

    def is_dir(self, path: Any) -> bool: ...

    def is_file(self, path: Any) -> bool: ...

    def read_manifest_json(self, path: Any) -> dict[str, Any]: ...

    def read_marker(self, install_dir: Any) -> dict[str, Any]: ...

    def write_marker(self, install_dir: Any, key: str, remote_version: str, source: str) -> None: ...

    def temporary(self, prefix: str) -> Any: ...


class Library(Protocol):
    """**库域查询**：这个 Mod 需要哪些依赖（清单外还有哪些没声明由用例层算）。"""

    def required_dependency_names(self, mods: Sequence[Any]) -> list[str]: ...


class Packages(Protocol):
    """安装包：按来源取回（含缓存与哈希校验）、解包并落位。"""

    def download_for_spec(self, spec: Any, work_dir: Any,
                          chunk_callback: ChunkCallback = None) -> tuple[Any, str]: ...

    def install_from_archive(self, archive: Any, install_dir: Any, *, extract: bool = True,
                             strip_root: bool = True) -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    library: Library
    packages: Packages
