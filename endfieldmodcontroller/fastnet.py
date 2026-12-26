# SPDX-License-Identifier: AGPL-3.0-only
"""多线下载器门面：调用方与测试按 `fastnet.X` 取用。

分层（2026-12-06 v2 重构）：
* 顺序与判断 —— `usecases/net/`（`transfer` 轮线路、`attempt` 走单线、`lines`/`gate`/`payload` 判定）；
* 「怎么动手」—— `net/`（HTTP、分片、续传 sidecar、线路缓存、磁盘原语）；
* 端口与组合根 ——（下一步）`usecases/net/ports.py` + `adapters/net_ports.py`，本文件 `_build_ports()` 注入。

为什么这里还是 `from ... import *` 式的兼容面：这是 40+ 处调用方与 12 个测试文件按名字取用的
**旧入口**，签名与名字漂移会变成运行时 AttributeError / TypeError。真正的实现在两个子包里。
"""
from __future__ import annotations

from typing import Any

# ⚠️ 保留这三个 import：测试会用 `fastnet.time` / `fastnet.socket` / `fastnet.Path` 打桩或取值。
# 模块对象是全局唯一的，所以在这里 patch 与在实现里用是同一份。
import socket
import time  # noqa: F401
from pathlib import Path  # noqa: F401

from .adapters.net_ports import build_ports as _build_ports
from .net import env as _env
from .net import files as _files
from .net import chunks as _chunks
from .net import http as _http
from .net import lines_cache as _lines_cache
from .net import locks as _locks
from .net import pacing as _pacing
from .net import parallel as _parallel
from .net import parts as _parts
from .net import sequential as _sequential
from .net.constants import (  # noqa: F401
    BASE_HEADERS,
    BOOST_FIRST_THREADS,
    BOOST_FLOOR_MBPS,
    BOOST_KEEP_RATIO,
    BOOST_RAMP_BUDGET_SECONDS,
    BOOST_RAMP_MIN_BYTES,
    BOOST_RAMP_PIECE_BYTES,
    BOOST_RAMP_STEP_SECONDS,
    BOOST_SLOWDOWN_RATIO,
    BOOST_TRIAL_SECONDS,
    CHUNK_BYTES,
    DEAD_MBPS,
    DEFAULT_LINES,
    DIRECT,
    DIRECT_FAIL_TTL,
    DIRECT_SLOW_RATIO,
    DIRECT_TCP_TIMEOUT,
    DNS_DEAD_TTL,
    LINE_CACHE,
    LINE_CERT_FAIL_TTL,
    LINE_FAIL_THRESHOLD,
    LINE_FAIL_TTL,
    LINE_MODES,
    LINE_RATE_LIMIT_TTL,
    LINE_RESUME_ATTEMPTS,
    LINE_RESUME_BACKOFF,
    LINE_TIMEOUT_MULTI,
    MAX_PIECES,
    MAX_THREADS,
    MIN_PARALLEL_BYTES,
    MIN_READ_CHUNK,
    MIRRORABLE_HOSTS,
    MIRROR_MODES,
    NO_SPLIT_HOSTS,
    PIECES_PER_THREAD,
    POLICIES,
    POLL_SECONDS,
    PROBE_BYTES,
    PROBE_SECONDS,
    PROBE_TIMEOUT,
    RATE_LIMIT_MARKERS,
    READ_CHUNK,
    RESUME_MIN_GAIN_BYTES,
    SLOW_MBPS,
    STALL_SECONDS,
    STALL_WINDOW_MAX,
    STALL_WINDOW_MIN,
    Cancelled,
    DownloadReport,
    Line,
    Log,
    Progress,
    _PAYLOAD_MAGIC,
    _known_mirror_names,
)
# ⚠️ socket / time / Path 是**故意 re-export 的模块对象**：测试会 patch
# `fastnet.time.time` / `fastnet.socket.create_connection`，口径要与实现同一份。
_REEXPORTED_MODULES = (socket, time, Path)

from .net.log import _log  # noqa: F401
from .net.urls import _host_of, _mirrorable  # noqa: F401
from .usecases.net import attempt as _attempt
from .usecases.net import fetch as _fetch
from .usecases.net import gate as _gate
from .usecases.net import lines as _lines
from .usecases.net import state as _state
from .usecases.net import transfer as _transfer
from .usecases.net.gate import (  # noqa: F401
    _is_github_host,
    _looks_rate_limited,
    _may_parallel,
    _parallel_gate,
)
from .usecases.net.lines import (  # noqa: F401
    _apply_preferred_mirror,
    _line_blocked,
)
from .usecases.net.payload import _looks_like_html, validate_payload  # noqa: F401
from .usecases.net.settle import _emit_finish, _finish, _set_speed  # noqa: F401
from .usecases.net.state import (  # noqa: F401
    _DNS_DEAD,
    _STATE,
    _STATE_LOCK,
    _TOKEN_CACHE,
    _note_speed,
    get_line_mode,
    get_mirror,
    get_policy,
    global_speed,
    set_line_mode,
    set_mirror,
    set_policy,
    status,
    token_present,
)

# 接口层原语（名字沿用拆包前，测试与调用方按旧名取用）
_open = _http._open
global_chunks = _chunks.global_chunks
get_mirror_bypass_proxy = _http.get_mirror_bypass_proxy
set_mirror_bypass_proxy = _http.set_mirror_bypass_proxy
probe = _http.probe
_probe_lines = _http._probe_lines
_readable = _http._readable
_restore_sock_timeout = _http._restore_sock_timeout
_sock_timeout = _http._sock_timeout
_tcp_reachable = _http._tcp_reachable
_adaptive_read_size = _pacing._adaptive_read_size
_chunk_mbps = _pacing._chunk_mbps
_discard_unflushed = _pacing._discard_unflushed
_mbps = _pacing._mbps
_stall_window = _pacing._stall_window
recommended_threads = _pacing.recommended_threads
_download_parallel = _parallel._download_parallel
_pick_line_url = _parallel._pick_line_url
_download_sequential = _sequential._download_sequential
_parts_path = _parts._parts_path
has_partial_parts = _parts.has_partial_parts
_partial_artifacts = _parts._partial_artifacts
discard_partial = _parts.discard_partial
_load_parts = _parts._load_parts
_save_parts = _parts._save_parts
_clear_parts = _parts._clear_parts
sha256_file = _files.sha256_file
norm_sha256 = _files.norm_sha256
_cache_path = _lines_cache._cache_path
_load_lines_cache = _lines_cache._load_lines_cache
_remember_line = _lines_cache._remember_line
clear_line_cache = _lines_cache.clear_line_cache
_destination_lock = _locks._destination_lock
set_proxy = _env.set_proxy
get_proxy = _env.get_proxy
proxy_in_use = _env.proxy_in_use
_PROXY = _env._PROXY

# ── 编排 wrapper：**组合根**在这里注入端口（顺序与判断在 usecases/net，不在这）
def download(*args: Any, **kwargs: Any) -> Any:
    """下载一个文件（多线路循环在 `usecases/net/transfer.py`）。"""
    return _transfer.download(_build_ports(), *args, **kwargs)


def _download_impl(*args: Any, **kwargs: Any) -> Any:
    """兼容名：等价于 `download`（拆包前 `download` 与它一一对应）。"""
    return _transfer.download_file(_build_ports(), *args, **kwargs)


def _attempt_line(*args: Any, **kwargs: Any) -> Any:
    """在**一条**线路上完成下载（步骤顺序在 `usecases/net/attempt.py`）。"""
    return _attempt.attempt_line(_build_ports(), *args, **kwargs)


def fetch(*args: Any, **kwargs: Any) -> Any:
    """按线路取一小段内容（多线路回退在 `usecases/net/fetch.py`）。"""
    return _fetch.fetch_text(_build_ports(), *args, **kwargs)


def resolve_lines(*args: Any, **kwargs: Any) -> Any:
    """这次下载的线路顺序（判断在 `usecases/net/lines.py`）。"""
    return _lines.resolve_lines(_build_ports(), *args, **kwargs)


def mirror_table(*args: Any, **kwargs: Any) -> Any:
    """界面用：内置镜像表 + 每条的实测情况。"""
    return _lines.mirror_table(_build_ports(), *args, **kwargs)


def line_status(*args: Any, **kwargs: Any) -> Any:
    """界面用：每条线路的实测成绩与是否被临时跳过。"""
    return _lines.line_status(_build_ports(), *args, **kwargs)


def _direct_last_mbps(*args: Any, **kwargs: Any) -> Any:
    """直连上次实测速度（续传分支的门槛判据）。"""
    return _gate._direct_last_mbps(_build_ports(), *args, **kwargs)


def _has_github_token() -> bool:
    """兼容名：本机有没有可用的 GitHub token（**没探过就探一次并缓存**）。

    探测经端口 `environment.github_token_present()`（等价拆包前的行为：第一次问才读
    环境变量/注册表，之后走 `_TOKEN_CACHE`）。判定函数读的是同一个 list 对象，
    **patch 这个函数名不会改变判定** —— 要改结论请直接写 `fastnet._TOKEN_CACHE[0]`。
    """
    if _state._TOKEN_CACHE[0] is None:
        return _state.ensure_token(_build_ports())
    return _state.token_present()


__all__ = [
    "BASE_HEADERS", "BOOST_FIRST_THREADS", "BOOST_FLOOR_MBPS", "BOOST_KEEP_RATIO",
    "BOOST_RAMP_BUDGET_SECONDS", "BOOST_RAMP_MIN_BYTES", "BOOST_RAMP_PIECE_BYTES",
    "BOOST_RAMP_STEP_SECONDS",
    "BOOST_SLOWDOWN_RATIO", "BOOST_TRIAL_SECONDS",
    "CHUNK_BYTES", "Cancelled", "DEAD_MBPS", "DEFAULT_LINES", "DIRECT",
    "DIRECT_FAIL_TTL", "DIRECT_SLOW_RATIO", "DIRECT_TCP_TIMEOUT", "DNS_DEAD_TTL",
    "DownloadReport", "LINE_CACHE", "LINE_CERT_FAIL_TTL", "LINE_FAIL_THRESHOLD",
    "LINE_FAIL_TTL", "LINE_MODES", "LINE_RATE_LIMIT_TTL", "LINE_RESUME_ATTEMPTS",
    "LINE_RESUME_BACKOFF", "LINE_TIMEOUT_MULTI",
    "Line", "Log", "MAX_PIECES", "MAX_THREADS", "MIN_PARALLEL_BYTES",
    "MIN_READ_CHUNK", "MIRRORABLE_HOSTS", "MIRROR_MODES", "NO_SPLIT_HOSTS",
    "PIECES_PER_THREAD", "POLICIES", "POLL_SECONDS", "PROBE_BYTES",
    "RESUME_MIN_GAIN_BYTES",
    "PROBE_SECONDS", "PROBE_TIMEOUT", "Progress", "RATE_LIMIT_MARKERS",
    "READ_CHUNK", "SLOW_MBPS", "STALL_SECONDS", "STALL_WINDOW_MAX",
    "STALL_WINDOW_MIN", "_DNS_DEAD", "_PAYLOAD_MAGIC", "_PROXY", "_STATE",
    "_STATE_LOCK", "_TOKEN_CACHE", "_adaptive_read_size", "_apply_preferred_mirror",
    "_attempt_line", "_cache_path", "_chunk_mbps", "_destination_lock",
    "_direct_last_mbps", "_discard_unflushed", "_download_impl",
    "_download_parallel", "_download_sequential", "_emit_finish", "_finish",
    "_has_github_token", "_host_of", "_is_github_host", "_line_blocked",
    "_load_lines_cache", "_load_parts", "_log", "_looks_like_html",
    "_looks_rate_limited", "_may_parallel", "_mbps", "_mirrorable", "_note_speed",
    "_open",
    "_parallel_gate", "_partial_artifacts", "_parts_path", "_pick_line_url",
    "_probe_lines", "_readable", "_remember_line", "_restore_sock_timeout",
    "_save_parts", "_set_speed", "_sock_timeout", "_stall_window", "_tcp_reachable",
    "_known_mirror_names", "clear_line_cache", "discard_partial", "download",
    "fetch", "get_line_mode", "get_mirror", "get_mirror_bypass_proxy", "get_policy", "get_proxy",
    "global_speed", "has_partial_parts", "line_status", "mirror_table",
    "norm_sha256", "probe", "proxy_in_use", "recommended_threads",
    "resolve_lines", "set_line_mode", "set_mirror", "set_mirror_bypass_proxy", "set_policy", "set_proxy",
    "sha256_file", "status", "token_present", "validate_payload",
]