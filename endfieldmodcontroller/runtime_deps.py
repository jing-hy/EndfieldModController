# SPDX-License-Identifier: AGPL-3.0-only
"""Built-in runtime management for XXMI Launcher and the EFMI package.

These are not regular 3DMigoto mods: they are the runtime that loads Mods.  The
functions here download the official GitHub release archives into the
EndfieldModController data directory, install them without touching the game folder,
and update config.json so the launcher can use them.

分层（2026-12-12 v2 重构 · 卡 #34）：
* 顺序与判断 —— `usecases/builtin/`（`catalog` 清单与"要不要联网"、`plan` 资产选型、
  `install` 四个安装器、`streamline` 下载与落进游戏目录、`orchestrate` 唯一顺序与重试、
  `report` 依赖页报告与 VC++ 结论）；
* 「怎么动手」—— `builtin/`（文件与 marker、压缩包、上游查询、离线包、进程探测、
  目标根、依赖页日志）；
* 端口与组合根 —— `usecases/builtin/ports.py` + `adapters/builtin_ports.py`，本文件注入。

为什么这里还是按旧名 re-export：这是 5 个生产模块、`scripts/build_deps_bundle.py` 与
10 个测试文件按名字取用的**旧入口**，名字漂移会变成运行时 AttributeError。
真正的实现在两个子包里。
"""
from __future__ import annotations

from typing import Any, Callable

from .adapters.builtin_ports import build_ports as _build_ports
from .builtin import archives as _archives
from .builtin import constants as _kd
from .builtin import files as _files
from .builtin import notes as _notes
from .builtin import procs as _procs
from .builtin import targets as _targets
from .builtin import upstream as _upstream
from .builtin.constants import (  # noqa: F401
    EFF_ASSET_PATTERN,
    EFF_REPO,
    EFMI_ASSET_PATTERN,
    EFMI_REPO,
    MARKER_NAME,
    POSER_ASSET_PATTERN,
    POSER_REPO,
    STREAMLINE_ASSET_PATTERN,
    STREAMLINE_KEY,
    STREAMLINE_REPO,
    STREAMLINE_WANTED,
    VC_RUNTIME_KEY,
    XXMI_ASSET_PATTERN,
    XXMI_LIBS_ASSET_PATTERN,
    XXMI_LIBS_MANIFEST,
    XXMI_LIBS_REPO,
    XXMI_REPO,
    XXMI_USER_FILES,
)
from .usecases.builtin import catalog as _catalog
from .usecases.builtin import install as _install
from .usecases.builtin import orchestrate as _orchestrate
from .usecases.builtin import plan as _plan
from .usecases.builtin import ports as _ports
from .usecases.builtin import report as _report
from .usecases.builtin import streamline as _streamline
from .usecases.builtin.catalog import BuiltinResult  # noqa: F401

Progress = _ports.Progress
ByteProgress = _ports.ByteProgress

# 接口层原语（名字沿用拆包前，测试与调用方按旧名取用）：**同一个对象**，
# 这样 `updates` / `crash.diag_files` / `scripts/build_deps_bundle.py` 取到的就是真实现。
_read_marker = _files.read_marker
_write_marker = _files.write_marker
_same_content = _files.same_content
_find_xxmi_exe = _targets.find_xxmi_exe
_points_at_builtin = _catalog.points_at_builtin
xxmi_launcher_running = _procs.launcher_running
_latest_release_asset = _upstream.latest_release_asset
_release_info = _upstream.release_info
_asset_url = _upstream.asset_url
_streamline_asset = _upstream.streamline_asset
_download_extract = _archives.install_archive


# ── 编排 wrapper：**组合根**在这里注入端口（顺序与判断在 usecases/builtin，不在这）
def _note(config: Any, message: str) -> None:
    """兼容名：把关键节点写进 `runtime/logs/launch.log`（实现搬到了 `builtin/notes.py`）。"""
    return _notes.note(config, message)


def xxmi_target_root(config: Any) -> tuple[Any, bool]:
    """**更新要打进哪个 XXMI 根目录**，第二个值是"这是用户自己那份（外部）吗"。"""
    return _catalog.xxmi_target_root(_build_ports(), config)


def efmi_target_root(config: Any, xxmi_root: Any, *, external: bool) -> Any:
    """EFMI 包要装进哪个目录 —— 他实际在用的那个（XXMI 配置里的 `importer_folder`）。"""
    return _catalog.efmi_target_root(_build_ports(), config, xxmi_root, external=external)


def streamline_download_required(config: Any) -> bool:
    """当前是不是"必须下载才能用"（本地一份都没有）。"""
    return _catalog.streamline_download_required(_build_ports(), config)


def _resolve_builtin_asset(config: Any, key: str, repo: str, pattern: str, *,
                           include_prerelease: bool = False) -> tuple[str, str, str, str]:
    """**离线优先**地解析某个内置组件的安装包（返回 `(来源, 版本, 资产名, sha256)`）。"""
    return _plan.resolve_builtin_asset(_build_ports(), config, key, repo, pattern,
                                       include_prerelease=include_prerelease)


def ensure_xxmi(config: Any, progress: Progress = None, byte_progress: ByteProgress = None,
                log: Callable[[str], None] | None = None, *,
                force: bool = False) -> BuiltinResult:
    return _install.ensure_xxmi(_build_ports(), config, progress, byte_progress, log,
                                force=force)


def ensure_xxmi_libs(config: Any, progress: Progress = None,
                     byte_progress: ByteProgress = None,
                     log: Callable[[str], None] | None = None, *,
                     force: bool = False) -> BuiltinResult:
    return _install.ensure_xxmi_libs(_build_ports(), config, progress, byte_progress, log,
                                     force=force)


def ensure_efmi(config: Any, progress: Progress = None, byte_progress: ByteProgress = None,
                log: Callable[[str], None] | None = None, *,
                force: bool = False) -> BuiltinResult:
    return _install.ensure_efmi(_build_ports(), config, progress, byte_progress, log,
                                force=force)


def ensure_eff(config: Any, progress: Progress = None,
               byte_progress: ByteProgress = None,
               log: Callable[[str], None] | None = None, *,
               force: bool = False) -> BuiltinResult:
    """下载/更新 EFF 安装包（只落到数据目录，绝不碰游戏目录）。"""
    return _install.ensure_eff(_build_ports(), config, progress, byte_progress, log,
                               force=force)


def ensure_poser(config: Any, progress: Progress = None,
                 byte_progress: ByteProgress = None,
                 log: Callable[[str], None] | None = None, *,
                 force: bool = False) -> BuiltinResult:
    """下载/更新 Endfield Poser 安装包（**只落到数据目录，绝不碰游戏目录**）。"""
    return _install.ensure_poser(_build_ports(), config, progress, byte_progress, log,
                                 force=force)


def ensure_streamline(config: Any, progress: Progress = None,
                      byte_progress: ByteProgress = None,
                      log: Callable[[str], None] | None = None, *,
                      force: bool = False) -> BuiltinResult:
    """下载 Streamline SDK，**只取 `bin\\x64` 里那几个运行库**。"""
    return _streamline.ensure_streamline(_build_ports(), config, progress, byte_progress, log,
                                         force=force)


def ensure_all(config: Any, progress: Progress = None, byte_progress: ByteProgress = None,
               log: Callable[[str], None] | None = None, *,
               force: bool = False) -> list[BuiltinResult]:
    """安装四个内置组件 + Streamline（**顺序只写在 `usecases/builtin/orchestrate.py`**）。"""
    return _orchestrate.ensure_all(_build_ports(), config, progress, byte_progress, log,
                                   force=force)


def deploy_streamline_libs(config: Any, *, log: Callable[[str], None] | None = None,
                           dry_run: bool = False) -> dict[str, Any]:
    """把 `runtime\\streamline\\` 里的运行库**写进游戏目录**（先备份、可一键还原）。"""
    return _streamline.deploy_streamline_libs(_build_ports(), config, log=log, dry_run=dry_run)


def builtin_report(config: Any) -> dict[str, dict]:
    """依赖页用：每个内置组件的在位状态。"""
    return _report.builtin_report(_build_ports(), config)


def dry_run_results(config: Any) -> list[BuiltinResult]:
    """预演：只读报告，不动任何文件。"""
    return _report.dry_run_results(_build_ports(), config)


def vc_runtime_result() -> BuiltinResult:
    """VC++ 运行库这条**不是组件**：缺了要走微软安装器，所以只报"要不要装"。"""
    return _report.vc_runtime_result(_build_ports())


__all__ = [
    "BuiltinResult", "ByteProgress", "EFF_ASSET_PATTERN", "EFF_REPO",
    "EFMI_ASSET_PATTERN", "EFMI_REPO", "MARKER_NAME",
    "POSER_ASSET_PATTERN", "POSER_REPO", "Progress", "STREAMLINE_ASSET_PATTERN",
    "STREAMLINE_KEY", "STREAMLINE_REPO", "STREAMLINE_WANTED", "VC_RUNTIME_KEY",
    "XXMI_ASSET_PATTERN", "XXMI_LIBS_ASSET_PATTERN", "XXMI_LIBS_MANIFEST",
    "XXMI_LIBS_REPO", "XXMI_REPO", "XXMI_USER_FILES",
    "_asset_url", "_download_extract", "_find_xxmi_exe", "_latest_release_asset",
    "_note", "_points_at_builtin", "_read_marker", "_release_info",
    "_resolve_builtin_asset", "_same_content", "_streamline_asset", "_write_marker",
    "builtin_report", "deploy_streamline_libs", "dry_run_results", "efmi_target_root",
    "ensure_all", "ensure_eff", "ensure_efmi", "ensure_poser", "ensure_streamline",
    "ensure_xxmi", "ensure_xxmi_libs", "streamline_download_required", "vc_runtime_result",
    "xxmi_launcher_running", "xxmi_target_root",
]