# SPDX-License-Identifier: AGPL-3.0-only
"""原版基线的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/baseline/capture.py （采不采、算不算 proxy、旧的那份留不留）
            ↓ 只依赖
    usecases/baseline/ports.py   （本文件：Protocol）
            ↑ 实现
    adapters/baseline_ports.py   （薄转发到 baseline/*，零判断）

⚠️ 本文件不 import `adapters/`、不 import `baseline/*` 的实现：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]


class Files(Protocol):
    """文件与清单：读写、哈希、复制、旧基线轮转。"""

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def read_json(self, path: Any) -> dict[str, Any]: ...

    def write_json(self, path: Any, data: dict[str, Any]) -> None: ...

    def read_text_tolerant(self, path: Any) -> str: ...

    def sha256(self, path: Any) -> str: ...

    def md5(self, path: Any) -> str: ...

    def stat_size(self, path: Any) -> int: ...

    def stat_mtime(self, path: Any) -> float: ...

    def mkdir(self, path: Any) -> None: ...

    def rmtree(self, path: Any) -> None: ...

    def copy2(self, src: Any, dst: Any) -> None: ...

    def copytree(self, src: Any, dst: Any) -> None: ...

    def unlink(self, path: Any) -> None: ...

    def replace(self, src: Any, dst: Any) -> None: ...

    def rotate_prev(self, root: Any) -> None: ...


class Upstream(Protocol):
    """官方接口：最新版本 / 单文件地址 / HEAD 比大小 / 按址下载。"""

    def fetch_latest(self, version: str, *, timeout: int = 20) -> dict[str, Any]: ...

    def official_file_url(self, official: dict[str, Any] | None, relpath: str) -> str: ...

    def probe(self, url: str, *, timeout: int = 20) -> dict[str, Any]: ...

    def download_to(self, url: str, dest: Any, *, timeout: int = 120,
                    cancel_check: Any = None) -> int: ...


class Detect(Protocol):
    """跨域事实：游戏目录在哪、这份文件带不带 loader 标记、随包 assets 里有什么。"""

    def game_dir(self, config: Any) -> Any: ...

    def loader_proxy_markers(self, path: Any) -> bool: ...

    def optiscaler(self, path: Any) -> bool: ...

    def bundled_proxy_hashes(self, config: Any) -> set[str]: ...

    def bundled_dll_names(self, config: Any) -> set[str]: ...


class Snapshot(Protocol):
    """随包官方候选快照（运行时只读，发版前由脚本刷新）。"""

    def read(self) -> dict[str, Any] | None: ...


class Audit(Protocol):
    """净化的结论：原版**根本没有**的那些文件（口径归 game_clean 卡，这里只取结论）。"""

    def findings(self, config: Any) -> list[dict[str, Any]]: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    upstream: Upstream
    detect: Detect
    snapshot: Snapshot
    audit: Audit
