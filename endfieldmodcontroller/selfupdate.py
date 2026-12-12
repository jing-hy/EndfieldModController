# SPDX-License-Identifier: AGPL-3.0-only
r"""程序自我更新 —— **门面**（只做 re-export + 组合根注入）。

Windows 下正在运行的 exe 无法覆盖自己，所以流程是：检查 -> 下载 -> 生成 VBS 脚本
（本进程退出后由它备份旧 exe、改名替换、重启新版，失败自动回滚）-> 本进程退出
（由 API 层负责调用 os._exit）。全程不弹 cmd 黑窗（VBS 用 WScript.Shell.Run 隐藏执行，
等进程退出的判断走 WMI 查询而不是 tasklist）。源码运行时不支持自动替换，只提示 git pull。

分层（2026-12-12 v2 重构 · 卡 #41）：
* 顺序与判断 —— usecases/appupdate/（check / peek / choose / pending / download / apply / cleanup）；
* 「怎么动手」—— appupdate/（upstream / download / payload / files / runtime_env / script）；
* 端口与组合根 —— usecases/appupdate/ports.py + adapters/appupdate_ports.py，本文件注入。

为什么这里还是按旧名 re-export：这是 API 层、崩溃取证、启动清理与 10 多个测试文件按名字
取用的**旧入口**，名字漂移会变成运行时 AttributeError。真正的实现在两个子包里。
"""
from __future__ import annotations

import subprocess  # noqa: F401 —— 旧 patch 点（测试按 selfupdate.subprocess.Popen 打桩）
import time
from typing import Any, Callable

from .adapters.appupdate_ports import build_ports as _build_ports
from .appupdate import files as _files
from .appupdate import payload as _payload
from .appupdate import runtime_env as _runtime_env
from .appupdate import script as _script
from .appupdate import upstream as _upstream
from .appupdate.constants import (  # noqa: F401 —— 旧公开名，调用方按名字取用
    APPLIED_NAME,
    CHECK_CACHE_SECONDS,
    CHANNELS,
    UPDATE_DIR_NAME,
)
from .usecases.appupdate import apply as _apply
from .usecases.appupdate import channel as _channel
from .usecases.appupdate import check as _check
from .usecases.appupdate import choose as _choose
from .usecases.appupdate import cleanup as _cleanup
from .usecases.appupdate import download as _download
from .usecases.appupdate import peek as _peek
from .usecases.appupdate import pending as _pending

VBS_TEMPLATE = _script.VBS_TEMPLATE


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


# ── 接口层原语（名字沿用拆包前；旧 patch 点全在这里）──────────────────────
is_frozen = _runtime_env.is_frozen
executable_path = _runtime_env.executable_path
_sha256 = _payload.sha256
_looks_like_exe = _payload.looks_like_exe
_cache_path = _files.cache_path
_read_cache = _files.read_cache
_read_applied = _files.read_applied
current_version = _check.current_version
channel_of = _channel.channel_of


def _version_tuple(value: str) -> tuple[int, ...]:
    """版本比较一律走 `version.parse_version`（**全项目一套口径**，含 beta 语义）。"""
    from .version import parse_version

    return parse_version(value)


def _fetch_json(url: str, timeout: int = 25) -> dict[str, Any]:
    """GitHub 查询统一走 github 模块（token + 缓存 + 把 403 翻成人话）。"""
    return _upstream.api_get(url, timeout=timeout)


def _write_applied(config: Any, payload: Any, tag: str) -> None:
    """旧签名保留：记下"这一份装过"（size / mtime / sha256）。"""
    _files.write_applied(config, payload, tag=tag, sha=_sha256(payload), at=int(time.time()))


# ── 组合根：注入端口（门面上被 patch 的旧名字，注入的就是**当前属性**）──────
def _ports():
    """注入一组端口。测试按本模块属性打桩的那些点，注入的也是同一份。"""
    return _build_ports(
        is_frozen=is_frozen,
        executable_path=executable_path,
        fetch_json=_fetch_json,
        sha256=_sha256,
        template=lambda: VBS_TEMPLATE,
        read_cache=_read_cache,
        read_applied=_read_applied,
        cache_path=_cache_path,
    )


# ── 判据入口（薄包装：判断在 usecases/appupdate）──────────────────────────
def _pick_asset(release: dict[str, Any]) -> dict[str, Any] | None:
    """挑资产（形态过滤 + 主程序优先 + 版本比较）。"""
    return _choose.pick_asset(_ports(), release)


def _asset_rank(name: str) -> int:
    """0 = 本形态的主程序包，1 = 其它/特殊包。"""
    return _choose.asset_rank(_ports(), name)


def _payload_matches_edition(name: str) -> bool:
    """这个更新包的**文件名**是不是本形态的产物。"""
    return _choose.payload_matches_edition(_ports(), name)


def _update_candidates(config: Any) -> list[Any]:
    """`_update` 里属于本形态的 exe/zip 载荷（按修改时间倒序）。"""
    return _pending.update_candidates(_ports(), config)


def _pending_payload_path(config: Any) -> Any:
    """`_update` 里"属于本形态、已下载但还没安装"的那一份载荷。"""
    return _pending.pending_payload_path(_ports(), config)


def _pending_version(config: Any) -> str:
    return _pending.pending_version(_ports(), config)


def _payload_stale_reason(config: Any, payload: Any, *, check_hash: bool = False) -> str:
    """这个"已下载的更新包"已经过时了吗？是就返回原因，否则返回空串。"""
    return _pending.payload_stale_reason(_ports(), config, payload, check_hash=check_hash)


# ── 编排入口（顺序在 usecases/appupdate，本文件只注入）────────────────────
def peek_cache(config: Any) -> dict[str, Any]:
    """**只读磁盘缓存**，绝不发网络请求（专供 GUI 线程上的首屏 get_state()）。"""
    return _peek.peek_cache(_ports(), config)


def check_update(config: Any, *, log: Callable[[str], None] | None = None,
                 use_cache: bool = True, timeout: int = 25) -> dict[str, Any]:
    """查最新 release，返回 {current, latest, update_available, ...}。"""
    return _check.check_update(_ports(), config, log=log, use_cache=use_cache, timeout=timeout)


def download_update(config: Any, *, url: str = "", digest: str = "",
                    log: Callable[[str], None] | None = None, timeout: int = 900,
                    progress: Callable[[int, int], None] | None = None) -> dict[str, Any]:
    """下载新版本到 runtime_update\\，校验后返回路径。"""
    return _download.download_update(_ports(), config, url=url, digest=digest, log=log,
                                     timeout=timeout, progress=progress)


def apply_update(config: Any, *, archive: str = "",
                 log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把下载好的更新包替换到当前 exe（通过 VBS 在退出后完成）。"""
    return _apply.apply_update(_ports(), config, archive=archive, log=log)


def pending_payload(config: Any) -> dict[str, Any]:
    """有没有"已下载但还没安装"的更新包。"""
    return _pending.pending_payload(_ports(), config)


def cleanup_stale(config: Any) -> list[str]:
    """启动时清理上次更新留下的 .old / .new / .vbs 残留。"""
    return _cleanup.cleanup_stale(_ports(), config)


__all__ = [
    "APPLIED_NAME", "CHECK_CACHE_SECONDS", "CHANNELS", "UPDATE_DIR_NAME", "VBS_TEMPLATE",
    "_asset_rank", "_cache_path", "_fetch_json", "_log", "_looks_like_exe",
    "_payload_matches_edition", "_payload_stale_reason", "_pending_payload_path",
    "_pending_version", "_pick_asset", "_read_applied", "_read_cache", "_sha256",
    "_update_candidates", "_version_tuple", "_write_applied", "apply_update", "channel_of",
    "check_update", "cleanup_stale", "current_version", "download_update", "executable_path",
    "is_frozen", "peek_cache", "pending_payload", "subprocess",
]