# SPDX-License-Identifier: AGPL-3.0-only
"""诊断门面：调用方与测试按 `diagnostics.X` 取用。

分层（2026-12-09 v2 重构，卡 #24）：
* **顺序与判断** —— `usecases/diag/`：事件与阶段、运行时快照、游戏进程监视、退出后取证、
  证据摘要、环境报告、启动冲突、诊断包（唯一编排）、日志清理；
* **「怎么动手」** —— `diag/`：日志文件原语、文件事实、进程事实、脚本执行、候选发现、
  归档、打开方式；
* **端口与组合根** —— `usecases/diag/ports.py` 声明 Protocol，`adapters/diag_ports.py`
  实现，本文件 `_build_ports()` 注入。

为什么这里还留着一整层"名字"：这是 26 个文件与 7 个测试按名字取用的**旧入口**，
签名与名字漂移会变成运行时 AttributeError / TypeError。真正的实现在两个子包里。

⚠️ 本模块一律用**模块属性**调用（`_events.log_event`），不用 `from ... import log_event` ——
否则下面的同名 wrapper 会把导入的实体盖掉，变成自我递归。
"""
from __future__ import annotations

# ⚠️ 保留这几个 import：测试会用 `diagnostics.os` / `diagnostics.subprocess` /
#    `diagnostics.sys` / `diagnostics.time` 打桩或取值。模块对象是全局唯一的，
#    所以在这里 patch 与在实现里用是同一份。
import os  # noqa: F401
import subprocess  # noqa: F401
import sys  # noqa: F401
import time  # noqa: F401
import zipfile  # noqa: F401
from pathlib import Path  # noqa: F401
from typing import Any

from . import edition  # 兼容旧引用（真正的判据已走 Observe 端口）
from .diag import archive as _archive
from .diag import candidates as _candidates
from .diag import constants as _constants
from .diag import file_facts as _facts
from .diag import paths as _paths
from .diag import log_files as _log_files
from .diag import procs as _procs
from .diag import reveal as _reveal
from .diag import shell as _shell
from .diag.constants import (  # noqa: F401
    ADDON_LOG_LEGACY_NAMES,
    ADDON_LOG_NAME,
    ADDON_SCAN_SUFFIXES,
    GAME_ORIGINAL_MODULE_SIZES,
    MOD_CONFLICT_STATE_NAME,
    STILL_ACTIVE,
)
from .usecases.diag import bundle as _bundle
from .usecases.diag import clocks as _clocks
from .usecases.diag import collect as _collect
from .usecases.diag import conflicts as _conflicts
from .usecases.diag import efmi as _efmi
from .usecases.diag import environment as _environment
from .usecases.diag import events as _events
from .usecases.diag import exit_codes as _exit_codes
from .usecases.diag import graphics as _graphics
from .usecases.diag import inventory as _inventory
from .usecases.diag import logs as _uc_logs
from .usecases.diag import monitor as _monitor
from .usecases.diag import postmortem as _postmortem
from .usecases.diag import reveal as _uc_reveal
from .usecases.diag import snapshot as _snapshot
from .usecases.diag import state as _state
from .usecases.diag import summary_addon as _summary_addon
from .usecases.diag import summary_dirs as _summary_dirs
from .usecases.diag import summary_dlss5 as _summary_dlss5
from .usecases.diag import summary_inject as _summary_inject
from .usecases.diag import summary_xxmi as _summary_xxmi
from .usecases.diag import xxmi_config as _xxmi_config
from .usecases.diag.exit_codes import describe_exit_code

#: 退出码 → 状态名的对照表（既有名，保留给排查脚本/测试按名字取用）。
_EXIT_CODE_NAMES = _exit_codes.EXIT_CODE_NAMES

#: 既有名（日志解析式）—— 实现在各自的摘要模块里，门面只留同一个对象。
_ADDON_SCAN_DIR = _summary_addon._ADDON_SCAN_DIR
_ADDON_REGISTERED = _summary_addon._ADDON_REGISTERED
_ADDON_LOAD_FAILED = _summary_addon._ADDON_LOAD_FAILED
_ADDON_DUPLICATE = _summary_addon._ADDON_DUPLICATE
_RESHADE_HOST = _summary_addon._RESHADE_HOST
_XXMI_EXE_PATH = _summary_xxmi._EXE_PATH
_XXMI_WORK_DIR = _summary_xxmi._WORK_DIR
_XXMI_INJECTED = _summary_xxmi._INJECTED
_XXMI_INJECT_FAILED = _summary_xxmi._INJECT_FAILED
_XXMI_STOPPED = _summary_xxmi._STOPPED
_OPEN_PATH_TAIL = _reveal._OPEN_PATH_TAIL
_append_line = _log_files.append_line
_kernel32 = _procs._kernel32
_manifest_add = _collect.manifest_add

#: ⚠️ 这几个**模块对象是故意留在这里的**：调用方与测试按 `diagnostics.os` /
#: `diagnostics.subprocess` / `diagnostics.sys` / `diagnostics.time` 打桩或取值，
#: 模块对象全局唯一，所以在这里 patch 与在实现里用的是同一份。
_REEXPORTED_MODULES = (os, sys, subprocess, time, zipfile, edition)

# ── 运行期状态（同一个对象，patch 与读取才一致）─────────────────────────────
_SESSION_ID = _constants.SESSION_ID
_LOCK = _state.LOG_LOCK
_MONITOR_LOCK = _state.MONITOR_LOCK
_MONITOR_STOP = _state.MONITOR_STOP
_STILL_ACTIVE = _constants.STILL_ACTIVE
_ENV_REPORT_TTL = _state.ENV_REPORT_TTL

# ── 纯函数 / 接口层原语：直接 re-export（同一个对象，patch 才生效）───────────
_stamp = _clocks.line_stamp
_is_reshade_artifact = _snapshot.is_reshade_artifact
_normalize_open_target = _reveal.normalize_open_target
_reveal_target = _reveal.reveal_target
_find_process_ids = _procs.process_ids
_process_lines = _procs.tasklist_rows
_process_command_line = _procs.command_line
_process_exited = _procs.exited
_process_exit_code = _procs.exit_code
_open_process_handle = _procs.open_handle
_close_handle = _procs.close_handle
_running_process_modules = _procs.running_modules
_user_dirs = _paths.user_dirs
_find_named_files = _candidates.find_named_files
_prefer_only = _candidates.prefer_only
_looks_like_our_game = _candidates.looks_like_our_game
player_log_candidates = _candidates.player_log_candidates
unity_crash_logs = _candidates.unity_crash_logs
wer_report_paths = _candidates.wer_report_paths
crash_dump_candidates = _candidates.crash_dump_candidates
reshade_log_candidates = _candidates.reshade_log_candidates
efmi_probe_paths = _candidates.efmi_probe_paths
efmi_log_candidates = _candidates.efmi_log_candidates
addon_log_candidates = _candidates.addon_log_candidates
launch_log_path = _paths.launch_log_path
mod_conflict_state_path = _paths.mod_conflict_state_path
_append_line = _log_files.append_line
_kernel32 = _procs._kernel32
_OPEN_PATH_TAIL = _reveal._OPEN_PATH_TAIL
_file_info = _facts.file_info
_read_text = _facts.read_text
_powershell = _shell.powershell
_safe_zip_write = _archive.safe_write
_new_capture_manifest = _collect.new_manifest
capture_manifest_text = _collect.manifest_text
_is_fresh = _collect.is_fresh
_is_normal_exit_reason = _exit_codes.is_normal_exit_reason
_describe_reason = _exit_codes.describe_reason


def _build_ports() -> Any:
    """组合根：注入 §adapters/diag_ports.build_ports()§ 那一组端口。

    ⚠️ **只在调用时 import**（不是绕分层，是断开一个**自反**的导入环）：
    adapter 要转发到 §crashwatch§，而 §crashwatch§ 的 adapter 又要 §diagnostics§ ——
    门面若在模块级 import 自己的组合根，那么"谁先被导入"会决定包里能不能 import 成功。
    环收敛到这一个函数，别处的 import 一律保持模块级。
    """
    from .adapters.diag_ports import build_ports

    return build_ports()


# ── 编排 wrapper：**组合根**在这里注入端口（顺序与判断在 usecases/diag，不在这）──
def logs_dir(config: Any) -> Path:
    """`runtime\\logs` 目录。"""
    return _paths.logs_dir(config)


def session_log_path(config: Any) -> Path:
    """本次会话的日志文件（会话 id 在用例层）。"""
    return _build_ports().paths.session_log_path(config)


def daily_log_path(config: Any) -> Path:
    """当天的每日日志。"""
    return _build_ports().paths.daily_log_path(config, _clocks.day())


def log_event(config: Any, message: str, *, level: str = "INFO", category: str = "app",
              **fields: Any) -> None:
    """Append one diagnostic line to session/daily/legacy launch logs."""
    return _events.log_event(_build_ports(), config, message, level=level,
                             category=category, **fields)


def log_exception(config: Any, message: str, exc: BaseException, *,
                  category: str = "error") -> None:
    return _events.log_exception(_build_ports(), config, message, exc, category=category)


def log_system_info(config: Any) -> None:
    return _events.log_system_info(_build_ports(), config)


def log_environment(config: Any) -> None:
    return _events.log_environment(_build_ports(), config)


def begin_launch(config: Any, mode: str, game_dir: Path | None = None) -> None:
    return _events.begin_launch(_build_ports(), config, mode, game_dir=game_dir)


def log_runtime_snapshot(config: Any, game_dir: Path | None = None) -> None:
    return _snapshot.log_runtime_snapshot(_build_ports(), config, game_dir=game_dir)


def log_efmi_state(config: Any, *, user_ini_path: Path | None = None,
                   staging_root: Path | None = None) -> None:
    return _efmi.log_efmi_state(_build_ports(), config, user_ini_path=user_ini_path,
                                staging_root=staging_root)


def _log_ini_section(config: Any, path: Path, section: str, *, max_lines: int = 80) -> None:
    return _events.log_ini_section(_build_ports(), config, path, section, max_lines=max_lines)


# ── 进程监视 ────────────────────────────────────────────────────────────────
def _gone_reason(handle: int | None) -> tuple[str, int | None]:
    """进程已经不在进程表里时，尽量用句柄补一个退出码。"""
    return _monitor.gone_reason(_build_ports(), handle)


def _after_game_exit(config: Any, game_dir: Path | None, *, pid: int | None,
                     started_at: float | None, exit_time: float | None,
                     exit_code: int | None) -> None:
    """游戏退出后的统一取证（与崩溃域共用同一个入口）。"""
    return _monitor.after_game_exit(_build_ports(), config, game_dir, pid=pid,
                                    started_at=started_at, exit_time=exit_time,
                                    exit_code=exit_code)


def _monitor_process(config: Any, game_dir: Path | None, image_name: str,
                     timeout: float) -> None:
    """监视游戏进程直到退出 / 超时。"""
    return _monitor.monitor_process(_build_ports(), config, game_dir, image_name, timeout)


def start_process_monitor(config: Any, *, game_dir: Path | None = None,
                          image_name: str = "Endfield.exe",
                          timeout: float = 1800.0) -> bool:
    return _monitor.start_process_monitor(_build_ports(), config, game_dir=game_dir,
                                          image_name=image_name, timeout=timeout)


def stop_process_monitor() -> bool:
    """请求停掉进程监视线程（**关窗口时调**）。"""
    return _monitor.stop_process_monitor(_build_ports())


# ── 退出后取证 / 采集清单 ───────────────────────────────────────────────────
def _capture_tail(source: Path, target: Path, *, lines: int = 300,
                  manifest: list[dict[str, Any]] | None = None,
                  arcname: str | None = None, required: bool = False) -> bool:
    return _collect.capture_tail(_build_ports(), source, target, lines=lines,
                                 manifest=manifest, arcname=arcname, required=required)


def _capture_postmortem(config: Any, game_dir: Path | None, reason: str, *,
                        pid: int | None = None) -> None:
    return _postmortem.capture_postmortem(_build_ports(), config, game_dir, reason, pid=pid)


def _zip_tracked(archive: Any, source: Path, arcname: str, manifest: Any,
                 *, max_bytes: int = 8 * 1024 * 1024, required: bool = False) -> None:
    """把一份材料收进诊断包并在采集清单里留痕（实现在 §usecases/diag/bundle_collect§）。"""
    from .usecases.diag.bundle_collect import zip_tracked

    return zip_tracked(_build_ports(), archive, source, arcname, manifest,
                       max_bytes=max_bytes, required=required)


def _capture_windows_events(config: Any) -> None:
    return _postmortem.capture_windows_events(_build_ports(), config)


def _try_capture(config: Any, what: str, func: Any, *args: Any, **kwargs: Any) -> Any:
    return _postmortem.try_capture(_build_ports(), config, what, func, *args, **kwargs)


def _record_trace_phase(config: Any, phase: str, pid: int | None, note: str) -> None:
    return _postmortem.record_trace_phase(_build_ports(), config, phase, pid, note)


# ── 环境报告 / 游戏目录清单 ─────────────────────────────────────────────────
def collect_environment_report(config: Any, game_dir: Path | None = None) -> tuple[str, str]:
    return _environment.collect_environment_report(_build_ports(), config, game_dir)


def game_dir_inventory_text(config: Any, game_dir: Path | None, *, limit: int = 400) -> str:
    return _inventory.game_dir_inventory_text(_build_ports(), config, game_dir, limit=limit)


def graphics_stack_report(config: Any) -> list[str]:
    return _graphics.graphics_stack_report(_build_ports(), config)


def _file_facts(path: Path) -> str:
    return _graphics.file_facts_text(_build_ports(), path)


# ── 证据摘要 ────────────────────────────────────────────────────────────────
def _game_injection_summary(config: Any, game_dir: Path | None) -> list[str]:
    return _summary_inject.game_injection_summary(_build_ports(), config, game_dir)


def _ngx_consumer_summary(game_dir: Path | None) -> list[str]:
    return _summary_inject.ngx_consumer_summary(_build_ports(), game_dir)


def _pe_deps_summary(config: Any, game_path: Any) -> list[str]:
    return _summary_inject.pe_deps_summary(_build_ports(), config, game_path)


def _injection_trace_summary(config: Any) -> list[str]:
    return _summary_inject.injection_trace_summary(_build_ports(), config)


def _nvngx_fingerprint(config: Any) -> list[str]:
    return _summary_dlss5.nvngx_fingerprint(_build_ports(), config)


def _nr_frames_summary(config: Any) -> list[str]:
    return _summary_dlss5.nr_frames_summary(_build_ports(), config)


def _shader_summary(config: Any) -> list[str]:
    return _summary_dlss5.shader_summary(_build_ports(), config)


def _xxmi_summary(config: Any) -> list[str]:
    return _summary_xxmi.xxmi_summary(_build_ports(), config)


def _xxmi_injection_summary(config: Any, *, tail_lines: int = 4000,
                           keep: int = 6) -> list[str]:
    return _summary_xxmi.xxmi_injection_summary(_build_ports(), config,
                                                tail_lines=tail_lines, keep=keep)


def _xxmi_importer_fields(config: Any) -> dict[str, Any]:
    return _summary_xxmi.xxmi_importer_fields(_build_ports(), config)


def _reshade_addon_summary(config: Any, game_dir: Path | None) -> list[str]:
    return _summary_addon.reshade_addon_summary(_build_ports(), config, game_dir)


def _addon_log_summary(config: Any, game_dir: Path | None) -> list[str]:
    return _summary_addon.addon_log_summary(_build_ports(), config, game_dir)


def _game_dir_reality_summary(config: Any, game_dir: Path | None) -> list[str]:
    return _summary_dirs.game_dir_reality_summary(_build_ports(), config, game_dir)


def _dlss5_dir_summary(config: Any, game_dir: Path | None) -> list[str]:
    return _summary_dirs.dlss5_dir_summary(_build_ports(), config, game_dir)


def dir_listing(config: Any, root: Path, *, limit: int = 120, subdirs: int = 10) -> list[str]:
    return _summary_dirs.dir_listing(_build_ports(), config, root, limit=limit, subdirs=subdirs)


def addon_duplicate_report(bases: list[Path]) -> list[str]:
    return _summary_dirs.addon_duplicate_report(_build_ports(), bases)


def sanitized_xxmi_config(config: Any, launcher: Path | None = None) -> tuple[str, str]:
    return _xxmi_config.sanitized_xxmi_config(_build_ports(), config, launcher=launcher)


def _external_xxmi_launcher(config: Any) -> Path | None:
    return _xxmi_config.external_xxmi_launcher(_build_ports(), config)


# ── 启动冲突 ────────────────────────────────────────────────────────────────
def record_mod_conflicts(config: Any, *, ok: bool, detail: str = "",
                         conflicts: list[str] | None = None,
                         groups: list[dict[str, Any]] | None = None,
                         mods: list[str] | None = None) -> None:
    return _conflicts.record_mod_conflicts(_build_ports(), config, ok=ok, detail=detail,
                                           conflicts=conflicts, groups=groups, mods=mods)


def mod_conflict_state(config: Any) -> dict[str, Any]:
    return _conflicts.read_mod_conflicts(_build_ports(), config)


# ── 诊断包 / 日志 ───────────────────────────────────────────────────────────
def create_diagnostic_bundle(config: Any, *, game_dir: Path | None = None,
                             note: str = "manual",
                             manifest: list[dict[str, Any]] | None = None) -> Path:
    """打一个诊断包（顺序与各段内容在 `usecases/diag/bundle.py`）。"""
    return _bundle.create_diagnostic_bundle(_build_ports(), config, game_dir=game_dir,
                                            note=note, manifest=manifest)


def read_diagnostic_log(config: Any, tail: int = 800) -> str:
    """Return the newest diagnostic lines for the UI log viewer."""
    return _uc_logs.read_diagnostic_log(_build_ports(), config, tail)


def clear_logs(config: Any) -> list[str]:
    return _uc_logs.clear_logs(_build_ports(), config)


def auto_clear_logs(config: Any, *, force: bool = False,
                    now: float | None = None) -> dict[str, Any]:
    return _uc_logs.auto_clear_logs(_build_ports(), config, force=force, now=now)


# ── 打开路径 ────────────────────────────────────────────────────────────────
def open_path(config: Any, path: Path) -> dict[str, Any]:
    """在资源管理器里定位到指定文件/目录（放行判定在 `usecases/diag/reveal.py`）。"""
    return _uc_reveal.open_target(_build_ports(), config, path)


__all__ = [
    "ADDON_LOG_LEGACY_NAMES", "ADDON_LOG_NAME", "ADDON_SCAN_SUFFIXES",
    "GAME_ORIGINAL_MODULE_SIZES", "MOD_CONFLICT_STATE_NAME", "STILL_ACTIVE",
    "_ADDON_DUPLICATE", "_ADDON_LOAD_FAILED", "_ADDON_REGISTERED", "_ADDON_SCAN_DIR",
    "_ENV_REPORT_TTL", "_LOCK", "_MONITOR_LOCK", "_MONITOR_STOP", "_OPEN_PATH_TAIL",
    "_RESHADE_HOST", "_SESSION_ID", "_XXMI_EXE_PATH", "_XXMI_INJECT_FAILED", "_XXMI_INJECTED",
    "_XXMI_STOPPED", "_XXMI_WORK_DIR", "_append_line", "_kernel32", "_manifest_add",
    "_zip_tracked",
    "_STILL_ACTIVE", "_addon_log_summary", "_after_game_exit", "_capture_postmortem",
    "_capture_tail", "_capture_windows_events", "_close_handle", "_describe_reason",
    "_dlss5_dir_summary", "_external_xxmi_launcher", "_file_facts", "_file_info",
    "_find_named_files", "_find_process_ids", "_game_dir_reality_summary",
    "_game_injection_summary", "_gone_reason", "_injection_trace_summary", "_is_fresh",
    "_is_normal_exit_reason", "_is_reshade_artifact", "_log_ini_section",
    "_looks_like_our_game", "_monitor_process", "_new_capture_manifest",
    "_ngx_consumer_summary", "_normalize_open_target", "_nr_frames_summary",
    "_nvngx_fingerprint", "_open_process_handle", "_pe_deps_summary", "_powershell",
    "_prefer_only", "_process_command_line", "_process_exit_code", "_process_exited",
    "_process_lines", "_read_text", "_record_trace_phase", "_reshade_addon_summary",
    "_reveal_target", "_running_process_modules", "_safe_zip_write", "_shader_summary",
    "_stamp", "_try_capture", "_user_dirs", "_xxmi_importer_fields",
    "_xxmi_injection_summary", "_xxmi_summary",
    "addon_duplicate_report", "addon_log_candidates", "auto_clear_logs", "begin_launch",
    "capture_manifest_text", "clear_logs", "collect_environment_report",
    "crash_dump_candidates", "create_diagnostic_bundle", "daily_log_path",
    "describe_exit_code", "dir_listing", "efmi_log_candidates", "efmi_probe_paths",
    "game_dir_inventory_text", "graphics_stack_report", "launch_log_path", "log_efmi_state",
    "log_environment", "log_event", "log_exception", "log_runtime_snapshot",
    "log_system_info", "logs_dir", "mod_conflict_state", "mod_conflict_state_path",
    "open_path", "player_log_candidates", "read_diagnostic_log", "record_mod_conflicts",
    "reshade_log_candidates", "sanitized_xxmi_config", "session_log_path",
    "start_process_monitor", "stop_process_monitor", "unity_crash_logs", "wer_report_paths",
]