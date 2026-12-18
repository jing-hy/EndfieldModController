# SPDX-License-Identifier: AGPL-3.0-only
"""诊断域的端口实现：把 `usecases/diag/ports.py` 的每个方法**薄转发**到 `diag/*`
与各跨域门面。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要采、算不算正常、包里放哪一段，一律在
  `usecases/diag/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前一一对应；
* **转发用模块属性**（`_candidates.player_log_candidates`），不用
  `from ... import player_log_candidates` —— 测试按 `diag.candidates.xxx` 打桩时才生效
  （这也让"实现住在哪个文件"一直可查）。
"""
from __future__ import annotations

import platform
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

from .. import (crashwatch, deviceinfo, edition, eff, fsutil, game_original, injecttrace,
                kernel_instability, launcher, nr_autostart, pedeps, poser, reshade_integration,
                runtime_assets, secondary_motion)
from ..diag import archive as _archive
from ..diag import candidates as _candidates
from ..diag import constants as _constants
from ..diag import file_facts as _facts
from ..diag import log_files as _logs
from ..diag import paths as _paths
from ..diag import procs as _procs
from ..diag import reveal as _reveal
from ..diag import shell as _shell

_PORTS: "DiagPorts | None" = None


class DiagPorts:
    """六个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("paths", "files", "processes", "shell", "archives", "observe")

    def __init__(self) -> None:
        self.paths = PathsAdapter()
        self.files = FilesAdapter()
        self.processes = ProcessesAdapter()
        self.shell = ShellAdapter()
        self.archives = ArchivesAdapter()
        self.observe = ObserveAdapter()


def build_ports() -> DiagPorts:
    """组合根用：造一组实现。

    ⚠️ **缓存成单例**（与其它域"每次新建"不同）：`log_event` 是每次界面动作都会走的热路径，
    每次新建六个对象只为调一个方法不值得。适配器本身无状态，复用没有副作用。
    """
    global _PORTS
    if _PORTS is None:
        _PORTS = DiagPorts()
    return _PORTS


class PathsAdapter:
    """路径推导与本机环境事实。"""

    def logs_dir(self, config: Any) -> Path:
        return _paths.logs_dir(config)

    def session_log_path(self, config: Any) -> Path:
        return _paths.session_log_path(config, _constants.SESSION_ID)

    def daily_log_path(self, config: Any, day: str) -> Path:
        return _paths.daily_log_path(config, day)

    def launch_log_path(self, config: Any) -> Path:
        return _paths.launch_log_path(config)

    def mod_conflict_state_path(self, config: Any) -> Path:
        return _paths.mod_conflict_state_path(config)

    def runtime_path(self, config: Any) -> Path:
        return _paths.runtime_path(config)

    def loader_dir(self, config: Any) -> Path:
        return _paths.loader_dir(config)

    def config_path(self, config: Any) -> Path:
        return _paths.config_path(config)

    def system_root(self) -> Path:
        return _paths.system_root()

    def system32(self) -> Path:
        return _paths.system32()

    def driver_store(self) -> Path:
        return _paths.driver_store()

    def windir(self) -> Path:
        return _paths.windir()

    def environ_items(self) -> list[tuple[str, str]]:
        return _paths.environ_items()

    def environ(self, name: str) -> str:
        return _paths.env_value(name)

    def system_facts(self) -> dict[str, Any]:
        import os

        try:
            import ctypes

            is_admin = bool(os.name == "nt" and ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:  # noqa: BLE001
            is_admin = False
        return {
            "platform": platform.platform(),
            "python": sys.version.replace("\n", " "),
            "executable": sys.executable,
            "admin": is_admin,
            "pid": os.getpid(),
        }


class FilesAdapter:
    """文件事实、文件动作与候选扫描。"""

    # ── 事实 ────────────────────────────────────────────────────────────────
    def is_file(self, path: Any) -> bool:
        return _facts.is_file(path)

    def is_dir(self, path: Any) -> bool:
        return _facts.is_dir(path)

    def exists(self, path: Any) -> bool:
        return _facts.exists(path)

    def size(self, path: Any) -> int:
        return _facts.size(path)

    def mtime(self, path: Any) -> float:
        return _facts.mtime(path)

    def stat_of(self, path: Any) -> dict[str, Any] | None:
        return _facts.stat_of(path)

    def sha256(self, path: Any) -> str:
        return _facts.sha256(path)

    def sha256_prefix(self, path: Any, length: int = 16) -> str:
        return _facts.sha256_prefix(path, length)

    def file_info(self, path: Any) -> str:
        return _facts.file_info(path)

    def read_text(self, path: Any, limit: int | None = None) -> str:
        return _facts.read_text(path, limit)

    def read_head(self, path: Any, limit: int) -> str:
        return _facts.read_head(path, limit)

    def tail_text(self, path: Any, max_bytes: int) -> str:
        return _facts.tail_text(path, max_bytes)

    def read_tail_lines(self, path: Any, lines: int) -> list[str]:
        return _logs.read_tail_lines(path, lines)

    def read_json(self, path: Any) -> Any:
        return _facts.read_json(path)

    def ini_section(self, path: Any, section: str, *, max_lines: int = 80) -> list[str]:
        return _facts.ini_section(path, section, max_lines=max_lines)

    # ── 动作 ────────────────────────────────────────────────────────────────
    def append_line(self, path: Any, line: str) -> None:
        _logs.append_line(path, line)

    def write_text(self, path: Any, text: str) -> None:
        _logs.write_text(path, text)

    def write_text_atomic(self, path: Any, text: str) -> None:
        _facts.ensure_dir(Path(path).parent)
        fsutil.write_text_atomic(path, text, newline="\n")

    def ensure_dir(self, path: Any) -> None:
        _facts.ensure_dir(path)

    def remove(self, path: Any) -> bool:
        return _logs.remove(path)

    def remove_older_than(self, root: Any, cutoff: float) -> tuple[list[str], list[str]]:
        return _logs.remove_older_than(root, cutoff)

    def unique_sibling(self, path: Any) -> Path:
        return fsutil.unique_sibling(path)

    def resolve(self, path: Any) -> Path:
        return Path(path).resolve()

    def is_under(self, candidate: Any, root: Any) -> bool:
        try:
            Path(candidate).relative_to(Path(root).resolve())
            return True
        except (ValueError, OSError):
            return False

    def reveal_target(self, target: Any) -> tuple[bool, str]:
        return _reveal.reveal_target(Path(target), _reveal.creation_flags())

    # ── 枚举 ────────────────────────────────────────────────────────────────
    def list_files(self, root: Any, pattern: str) -> list[Path]:
        return _logs.list_files(root, pattern)

    def entries(self, root: Any) -> list[dict[str, Any]]:
        return _facts.entries(root)

    def glob_files(self, root: Any, pattern: str) -> list[Path]:
        return _facts.glob_files(root, pattern)

    def glob_paths(self, root: Any, pattern: str) -> list[Path]:
        return _facts.glob_paths(root, pattern)

    def files_under(self, root: Any) -> list[Path]:
        return _facts.files_under(root)

    # ── 候选扫描 ────────────────────────────────────────────────────────────
    def reshade_log_candidates(self, config: Any, game_dir: Any) -> list[tuple[str, Path]]:
        return _candidates.reshade_log_candidates(config, game_dir)

    def efmi_probe_paths(self, config: Any) -> dict[str, Any]:
        return _candidates.efmi_probe_paths(config)

    def efmi_log_candidates(self, config: Any) -> list[tuple[str, Path]]:
        return _candidates.efmi_log_candidates(config)

    def addon_log_candidates(self, config: Any, game_dir: Any = None) -> list[tuple[str, Path]]:
        return _candidates.addon_log_candidates(config, game_dir)

    def addon_duplicate_names(self, bases: list[Path]) -> list[tuple[str, str, str]]:
        return _candidates.addon_duplicate_names(bases)

    def player_log_candidates(self, limit: int = 4) -> list[Path]:
        return _candidates.player_log_candidates(limit)

    def unity_crash_logs(self, limit: int = 8) -> list[Path]:
        return _candidates.unity_crash_logs(limit)

    def wer_report_paths(self, limit: int = 8) -> list[Path]:
        return _candidates.wer_report_paths(limit)

    def crash_dump_candidates(self, limit: int = 10) -> list[tuple[Path, int, float]]:
        return _candidates.crash_dump_candidates(limit)


class ProcessesAdapter:
    """进程事实与等待。"""

    def is_windows(self) -> bool:
        return _paths.is_windows()

    def tasklist_rows(self, image_name: str) -> list[str]:
        return _procs.tasklist_rows(image_name)

    def process_ids(self, image_name: str) -> list[int]:
        return _procs.process_ids(image_name)

    def command_line(self, pid: int) -> str:
        return _procs.command_line(pid)

    def command_line_error(self) -> str:
        return _procs.command_line_error()

    def open_handle(self, pid: int) -> int | None:
        return _procs.open_handle(pid)

    def exited(self, handle: int) -> bool:
        return _procs.exited(handle)

    def exit_code(self, handle: int) -> int | None:
        return _procs.exit_code(handle)

    def close_handle(self, handle: int | None) -> None:
        _procs.close_handle(handle)

    def running_modules(self, images: tuple[str, ...], limit: int = 40) -> list[str]:
        return _procs.running_modules(images, limit)

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def start_thread(self, target: Callable[[], None], *, name: str) -> Any:
        thread = threading.Thread(target=target, name=name, daemon=True)
        thread.start()
        return thread

    def thread_alive(self, thread: Any) -> bool:
        return bool(thread is not None and thread.is_alive())

    def join_thread(self, thread: Any, timeout: float) -> None:
        if thread is not None:
            thread.join(timeout=timeout)


class ShellAdapter:
    """脚本执行。"""

    def powershell(self, script: str, *, timeout: float = 25.0) -> tuple[str, str]:
        return _shell.powershell(script, timeout=timeout)


class ArchivesAdapter:
    """归档动作。"""

    def open_archive(self, path: Path) -> Any:
        return _archive.open_archive(path)

    def write_file(self, archive: Any, path: Any, arcname: str, *,
                   max_bytes: int = 0) -> bool:
        limit = max_bytes or _constants.ZIP_ITEM_MAX_BYTES
        return _archive.safe_write(archive, path, arcname, max_bytes=limit)

    def write_text(self, archive: Any, arcname: str, text: str) -> None:
        _archive.write_text(archive, arcname, text)


class ObserveAdapter:
    """跨域事实：一律转发到各自门面（领域层不认识那些模块）。"""

    def is_lite(self) -> bool:
        return edition.is_lite()

    def edition_name(self) -> str:
        return edition.current()

    def edition_label(self) -> str:
        return edition.label()

    def crash_forensics(self, config: Any) -> list[str]:
        return crashwatch.crash_forensics(config)

    def collect_diagnosis_files(self, config: Any, dest: Path) -> list[str]:
        return crashwatch.collect_diagnosis_files(config, dest)

    def on_game_exit(self, config: Any, *, pid: int | None, started_at: float | None,
                     exit_time: float | None, exit_code: int | None,
                     log: Callable[[str], None]) -> None:
        crashwatch.on_game_exit(config, pid=pid, started_at=started_at,
                                exit_time=exit_time, exit_code=exit_code, log=log)

    def arm_runtime_watch(self, config: Any, pid: int, *, command_line: str,
                          log: Callable[[str], None]) -> Any:
        return crashwatch.arm_runtime_watch(config, pid, command_line=command_line, log=log)

    def poll_runtime_watch(self, config: Any, pid: int, state: Any, *,
                           log: Callable[[str], None]) -> None:
        crashwatch.poll_runtime_watch(config, pid, state, log=log)

    def detect_game_dir(self, config: Any) -> Path | None:
        return reshade_integration.detect_game_dir(config)

    def addon_name(self) -> str:
        return reshade_integration.ADDON_NAME

    def loader_proxy_modules(self) -> tuple[str, ...]:
        return tuple(reshade_integration.LOADER_PROXY_MODULES)

    def plugin_dir_name(self) -> str:
        return reshade_integration.PLUGIN_DIR_NAME

    def loader_proxy_disabled_suffix(self) -> str:
        return reshade_integration.LOADER_PROXY_DISABLED_SUFFIX

    def injection_scan_roots(self, game_dir: Path) -> list[Path]:
        return list(reshade_integration.injection_scan_roots(game_dir))

    def looks_like_loader_proxy(self, path: Path) -> bool:
        return bool(reshade_integration.looks_like_loader_proxy(path))

    def loader_kind(self, path: Path) -> str:
        return reshade_integration.loader_kind(path)

    def duplicate_of_system_module(self, path: Path) -> bool:
        return bool(reshade_integration.duplicate_of_system_module(path))

    def audit_game_dir_injections(self, config: Any, game_dir: Path) -> dict[str, Any]:
        return reshade_integration.audit_game_dir_injections(config, game_dir)

    def optiscaler_present(self, game_dir: Any) -> dict[str, Any]:
        return reshade_integration.optiscaler_present(game_dir)

    def xxmi_config_path(self, launcher_path: Any) -> Path | None:
        return reshade_integration.xxmi_config_path(launcher_path)

    def device_summary_lines(self) -> list[str]:
        return deviceinfo.summary_lines()

    def game_original_summary_lines(self, config: Any) -> list[str]:
        return game_original.summary_lines(config)

    def kernel_instability_lines(self) -> list[str]:
        return kernel_instability.summary_lines(kernel_instability.collect())

    def read_injection_trace(self, config: Any) -> list[dict[str, Any]]:
        return injecttrace.read_all(config)

    def record_trace(self, config: Any, phase: str, pid: int | None, note: str) -> None:
        injecttrace.record(config, phase=phase, pid=pid, note=note)

    def nr_reshade_log_path(self, config: Any) -> Path:
        return nr_autostart.reshade_log_path(config)

    def arm_nr_autostart(self, config: Any, log: Callable[[str], None]) -> None:
        nr_autostart.arm(config, log=log)

    def poll_nr_autostart(self, config: Any, log: Callable[[str], None]) -> None:
        nr_autostart.poll(config, log=log)

    def proxy_names(self) -> tuple[str, ...]:
        return tuple(secondary_motion.PROXY_NAMES)

    def check_pe_deps(self, paths: list[Path], *, game_dir: Path | None) -> Any:
        return pedeps.check_paths(paths, game_dir=game_dir)

    def pe_report_lines(self, result: Any, *, limit: int = 20) -> list[str]:
        return pedeps.report_lines(result, limit=limit)

    def runtime_inventory_text(self, config: Any) -> str:
        return runtime_assets.inventory_text(config)

    def runtime_manifest_entries(self, config: Any) -> list[Any]:
        return list(runtime_assets.manifest_entries(config))

    def runtime_sha256(self, path: Any) -> str:
        return runtime_assets.sha256_file(path)

    def dlss5_shader_files(self) -> list[tuple[str, ...]]:
        from ..initialize import DLSS5_SHADER_FILES

        return [tuple(item) for item in DLSS5_SHADER_FILES]

    def xxmi_importer_folder(self, config: Any) -> dict[str, Any]:
        return launcher.xxmi_importer_folder(config)

    def xxmi_foreign_loader(self, config: Any) -> Path | None:
        return launcher.xxmi_foreign_loader(config)

    def active_efmi_loader(self, config: Any) -> Path | None:
        return launcher.active_efmi_loader(config)

    def poser_log_name(self) -> str:
        return poser.LOG_NAME

    def eff_log_name(self) -> str:
        return eff.LOG_NAME
