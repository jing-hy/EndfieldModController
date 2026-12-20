# SPDX-License-Identifier: AGPL-3.0-only
"""多线下载器的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/net/transfer.py   （先试哪条线路 / 什么时候回退）
            ↓ 只依赖
    usecases/net/ports.py      （本文件：Protocol）
            ↑ 实现
    adapters/net_ports.py      （薄转发到 net/*，零判断）

⚠️ 本文件不 import `adapters/` 也不 import `net/*` 的实现（只 import 纯数据 `net.constants`）。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 进度回调：(当前, 总数)。
Progress = Callable[[int, int], None]
#: 日志回调：与既有模块的 log= 约定一致。
Logger = Callable[[str], None]


class Http(Protocol):
    """网络原语：打开连接、探测、TCP 预检、可读性轮询。"""

    def open_url(self, url: str, *, headers: dict[str, str] | None = None,
                 timeout: int = 30) -> Any: ...

    def probe(self, url: str, *, timeout: int = 30) -> tuple[int, bool, str, bytes, str]: ...

    def probe_lines(self, urls: list[str], *, timeout: float = 3.0,
                    log: Logger = None) -> list[str]: ...

    def tcp_reachable(self, url: str, *, timeout: float = 5.0) -> bool: ...

    def read_body(self, url: str, *, headers: dict[str, str] | None = None,
                  timeout: int = 25, cancel: Callable[[], bool] | None = None,
                  tolerate_error_status: bool = False) -> tuple[str, bytes]: ...

    def readable(self, response: Any, wait_seconds: float) -> bool: ...

    def set_sock_timeout(self, response: Any, seconds: float) -> None: ...

    def restore_sock_timeout(self, response: Any, window: float) -> None: ...


class Pacing(Protocol):
    """节奏算术：单次读多少、断流窗口、线程数、速度换算。"""

    def mbps(self, size: int, seconds: float) -> float: ...

    def adaptive_read_size(self, mbps: float) -> int: ...

    def chunk_mbps(self, attempt_read: int, elapsed: float) -> float: ...

    def discard_unflushed(self, state: dict, attempt_read: int) -> None: ...

    def stall_window(self, piece_bytes: int, mbps: float) -> float: ...

    def recommended_threads(self, size: int) -> int: ...


class Transfers(Protocol):
    """分片下载本体：单连接顺序读 / 多连接抢块。"""

    def download_sequential(self, url: str, dest: Any, *, offset: int = 0, total: int = 0,
                            timeout: int = 60, progress: Progress = None,
                            log: Logger = None, stop_after: int = 0,
                            deadline_seconds: float = 0,
                            cancel: Callable[[], bool] | None = None) -> tuple[int, bool, str]: ...

    def download_parallel(self, url: str, dest: Any, *, size: int, start: int, threads: int,
                          chunk: int = 0, timeout: int = 60, progress: Progress = None,
                          log: Logger = None, max_seconds: float = 0,
                          cancel: Callable[[], bool] | None = None,
                          expected_mbps: float = 0.0,
                          alt_urls: list[str] | None = None,
                          adaptive: bool = False, step_seconds: float = 5.0,
                          max_threads: int = 0, dead_mbps: float = 0.0,
                          can_ramp: bool = True,
                          on_tuned: Callable[[int, float], None] | None = None) -> int: ...


class Files(Protocol):
    """磁盘侧动作：目标/工作文件、续传 sidecar、哈希、落位、目标锁。"""

    def prepare_target(self, dest: Any) -> Any: ...

    def work_path(self, dest: Any) -> Any: ...

    def adopt_existing(self, dest: Any) -> None: ...

    def stat_size(self, path: Any) -> int: ...

    def is_file(self, path: Any) -> bool: ...

    def done_bytes(self, dest: Any, size: int) -> int: ...

    def unlink(self, path: Any) -> None: ...

    def replace(self, src: Any, dst: Any) -> None: ...

    def touch(self, path: Any) -> None: ...

    def sha256_file(self, path: Any) -> str: ...

    def norm_sha256(self, value: str) -> str: ...

    def parts_path(self, dest: Any) -> Any: ...

    def has_partial_parts(self, dest: Any) -> bool: ...

    def partial_artifacts(self, dest: Any) -> tuple: ...

    def discard_partial(self, dest: Any) -> list: ...

    def load_parts(self, dest: Any, size: int) -> tuple: ...

    def save_parts(self, dest: Any, size: int, spans: set,
                   partial: dict | None = None) -> None: ...

    def clear_parts(self, dest: Any) -> None: ...

    def destination_lock(self, dest: Any) -> Any: ...


class Lines(Protocol):
    """线路成绩缓存（哪条快、哪条被封）的读写。"""

    def load_cache(self) -> dict[str, Any]: ...

    def remember_line(self, name: str, ok: bool, mbps: float, *,
                      cert_error: bool = False, rate_limited: bool = False) -> None: ...

    def load_tuning(self, key: str) -> dict[str, Any]: ...

    def remember_tuning(self, key: str, threads: int, mbps: float) -> None: ...

    def cache_path(self) -> Any: ...

    def clear_cache(self) -> None: ...


class Environment(Protocol):
    """本机环境事实：主机名解析、有没有 GitHub token、代理。"""

    def host_of(self, url: str) -> str: ...

    def github_token_present(self) -> bool: ...

    def proxy(self) -> str: ...

    def set_proxy_value(self, value: str | None) -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供，不反向依赖本层）。"""

    http: Http
    pacing: Pacing
    transfers: Transfers
    files: Files
    lines: Lines
    environment: Environment
