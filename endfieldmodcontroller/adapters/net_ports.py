# SPDX-License-Identifier: AGPL-3.0-only
"""多线下载器的端口实现：把 `usecases/net/ports.py` 的每个方法**薄转发**到 `net/*`。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要并行、要不要换线路，一律在 `usecases/net/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `fastnet.py` 的写法一一对应；
* **转发用模块属性**（`_http._open`），不用 `from ... import _open` —— 测试按
  `net.http._open` 打桩时才能生效（这也让"实现住在哪个文件"一直可查）。
"""
from __future__ import annotations

from typing import Any, Callable

from ..net import env as _env
from ..net import files as _files
from ..net import http as _http
from ..net import lines_cache as _lines_cache
from ..net import locks as _locks
from ..net import pacing as _pacing
from ..net import parallel as _parallel
from ..net import parts as _parts
from ..net import sequential as _sequential
from ..net import urls as _urls
from ..net.constants import CHUNK_BYTES, DIRECT_TCP_TIMEOUT


class NetPorts:
    """六个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("http", "pacing", "transfers", "files", "lines", "environment")

    def __init__(self) -> None:
        self.http = HttpAdapter()
        self.pacing = PacingAdapter()
        self.transfers = TransfersAdapter()
        self.files = FilesAdapter()
        self.lines = LinesAdapter()
        self.environment = EnvironmentAdapter()


def build_ports() -> NetPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return NetPorts()


class HttpAdapter:
    """网络原语。"""

    def open_url(self, url: str, *, headers: dict[str, str] | None = None,
                 timeout: int = 30) -> Any:
        return _http._open(url, headers=headers, timeout=timeout)

    def probe(self, url: str, *, timeout: int = 30) -> tuple[int, bool, str, bytes, str]:
        return _http.probe(url, timeout=timeout)

    def probe_lines(self, urls: list[str], *, timeout: float = 3.0,
                    log: Callable[[str], None] | None = None) -> list[str]:
        return _http._probe_lines(urls, timeout=timeout, log=log)

    def tcp_reachable(self, url: str, *, timeout: float = DIRECT_TCP_TIMEOUT) -> bool:
        return _http._tcp_reachable(url, timeout=timeout)

    def read_body(self, url: str, *, headers: dict[str, str] | None = None,
                  timeout: int = 25, cancel: Callable[[], bool] | None = None,
                  tolerate_error_status: bool = False) -> tuple[str, bytes]:
        return _http.read_body(
            url, headers=headers, timeout=timeout, cancel=cancel,
            tolerate_error_status=tolerate_error_status)

    def readable(self, response: Any, wait_seconds: float) -> bool:
        return _http._readable(response, wait_seconds)

    def set_sock_timeout(self, response: Any, seconds: float) -> None:
        return _http._sock_timeout(response, seconds)

    def restore_sock_timeout(self, response: Any, window: float) -> None:
        return _http._restore_sock_timeout(response, window)


class PacingAdapter:
    """节奏算术。"""

    def mbps(self, size: int, seconds: float) -> float:
        return _pacing._mbps(size, seconds)

    def adaptive_read_size(self, mbps: float) -> int:
        return _pacing._adaptive_read_size(mbps)

    def chunk_mbps(self, attempt_read: int, elapsed: float) -> float:
        return _pacing._chunk_mbps(attempt_read, elapsed)

    def discard_unflushed(self, state: dict, attempt_read: int) -> None:
        return _pacing._discard_unflushed(state, attempt_read)

    def stall_window(self, piece_bytes: int, mbps: float) -> float:
        return _pacing._stall_window(piece_bytes, mbps)

    def recommended_threads(self, size: int) -> int:
        return _pacing.recommended_threads(size)


class TransfersAdapter:
    """分片下载本体。"""

    def download_sequential(self, url: str, dest: Any, *, offset: int = 0, total: int = 0,
                            timeout: int = 60, progress: Callable[[int, int], None] | None = None,
                            log: Callable[[str], None] | None = None, stop_after: int = 0,
                            deadline_seconds: float = 0,
                            cancel: Callable[[], bool] | None = None) -> tuple[int, bool, str]:
        return _sequential._download_sequential(
            url, dest, offset=offset, total=total, timeout=timeout, progress=progress,
            log=log, stop_after=stop_after, deadline_seconds=deadline_seconds, cancel=cancel)

    def download_parallel(self, url: str, dest: Any, *, size: int, start: int, threads: int,
                          chunk: int = 0, timeout: int = 60,
                          progress: Callable[[int, int], None] | None = None,
                          log: Callable[[str], None] | None = None, max_seconds: float = 0,
                          cancel: Callable[[], bool] | None = None,
                          expected_mbps: float = 0.0,
                          alt_urls: list[str] | None = None,
                          adaptive: bool = False, step_seconds: float = 5.0,
                          max_threads: int = 0, dead_mbps: float = 0.0,
                          can_ramp: bool = True,
                          on_tuned: Callable[[int, float], None] | None = None) -> int:
        return _parallel._download_parallel(
            url, dest, size=size, start=start, threads=threads,
            chunk=chunk or CHUNK_BYTES, timeout=timeout, progress=progress, log=log,
            max_seconds=max_seconds, cancel=cancel, expected_mbps=expected_mbps,
            alt_urls=alt_urls, adaptive=adaptive, step_seconds=step_seconds,
            max_threads=max_threads, dead_mbps=dead_mbps, can_ramp=can_ramp,
            on_tuned=on_tuned)


class FilesAdapter:
    """磁盘侧动作。"""

    def prepare_target(self, dest: Any) -> Any:
        return _files.prepare_target(dest)

    def work_path(self, dest: Any) -> Any:
        return _files.work_path(dest)

    def adopt_existing(self, dest: Any) -> None:
        return _files.adopt_existing(dest)

    def stat_size(self, path: Any) -> int:
        return _files.stat_size(path)

    def is_file(self, path: Any) -> bool:
        return _files.is_file(path)

    def done_bytes(self, dest: Any, size: int) -> int:
        return _files.done_bytes(dest, size)

    def unlink(self, path: Any) -> None:
        return _files.unlink(path)

    def replace(self, src: Any, dst: Any) -> None:
        return _files.replace(src, dst)

    def touch(self, path: Any) -> None:
        return _files.touch(path)

    def sha256_file(self, path: Any) -> str:
        return _files.sha256_file(path)

    def norm_sha256(self, value: str) -> str:
        return _files.norm_sha256(value)

    def parts_path(self, dest: Any) -> Any:
        return _parts._parts_path(dest)

    def has_partial_parts(self, dest: Any) -> bool:
        return _parts.has_partial_parts(dest)

    def partial_artifacts(self, dest: Any) -> tuple:
        return _parts._partial_artifacts(dest)

    def discard_partial(self, dest: Any) -> list:
        return _parts.discard_partial(dest)

    def load_parts(self, dest: Any, size: int) -> set:
        return _parts._load_parts(dest, size)

    def save_parts(self, dest: Any, size: int, spans: set) -> None:
        return _parts._save_parts(dest, size, spans)

    def clear_parts(self, dest: Any) -> None:
        return _parts._clear_parts(dest)

    def destination_lock(self, dest: Any) -> Any:
        return _locks._destination_lock(dest)


class LinesAdapter:
    """线路成绩缓存。"""

    def load_cache(self) -> dict[str, Any]:
        return _lines_cache.load()

    def remember_line(self, name: str, ok: bool, mbps: float, *,
                      cert_error: bool = False, rate_limited: bool = False) -> None:
        return _lines_cache._remember_line(
            name, ok, mbps, cert_error=cert_error, rate_limited=rate_limited)

    def load_tuning(self, key: str) -> dict[str, Any]:
        return _lines_cache.load_tuning(key)

    def remember_tuning(self, key: str, threads: int, mbps: float) -> None:
        return _lines_cache.remember_tuning(key, threads, mbps)

    def cache_path(self) -> Any:
        return _lines_cache._cache_path()

    def clear_cache(self) -> None:
        return _lines_cache.clear_line_cache()


class EnvironmentAdapter:
    """本机环境事实。"""

    def host_of(self, url: str) -> str:
        return _urls._host_of(url)

    def github_token_present(self) -> bool:
        return _env.probe_github_token()

    def proxy(self) -> str:
        return _env.get_proxy()

    def set_proxy_value(self, value: str | None) -> None:
        return _env.set_proxy(value)
