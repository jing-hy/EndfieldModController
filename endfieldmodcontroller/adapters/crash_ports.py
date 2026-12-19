# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃取证的端口实现：把 usecases/crash/ports.py 的每个方法**薄转发**到 crash/*。

设计约束（与 launch_ports 同一套）：
* **零判断**：这里只做转发与形状适配，要不要做、什么顺序一律在 usecases/crash/；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆分前一一对应；
* **不 import usecases**：Protocol 是结构化的，接口层不需要认识它。
"""
from __future__ import annotations

import shutil
import threading
import time
from pathlib import Path
from typing import Any, Callable

from .. import diagnostics, runtime_assets
from ..config import AppConfig
from ..crash import addon_log as _addon_log
from ..crash import advice as _advice
from ..crash import bundle_env as _bundle_env
from ..crash import bundle_game as _bundle_game
from ..crash import bundle_side as _bundle_side
from ..crash import bundle_zip as _bundle_zip
from ..crash import constants as _constants
from ..crash import crashsight as _crashsight
from ..crash import crt_dialog as _crt_dialog
from ..crash import diag_files as _diag_files
from ..crash import dlss5_record as _dlss5_record
from ..crash import game_errors as _game_errors
from ..crash import launch_failures as _launch_failures
from ..crash import log as _log
from ..crash import memory_store as _memory_store
from ..crash import nr as _nr
from ..crash import paths as _paths
from ..crash import player_log as _player_log
from ..crash import procs as _procs
from ..crash import proven as _proven
from ..crash import samples as _samples
from ..crash import snapshot as _snapshot
from ..crash import staging as _staging
from ..crash import streamline as _streamline
from ..crash import timeline as _timeline
from ..crash import wer as _wer

Logger = Callable[[str], None]


class CrashPorts:
    """九个端口的容器：只是注入载体，不含任何判断。"""

    __slots__ = ("paths", "processes", "evidence", "samples", "memory", "failures",
                 "reports", "diagnostics", "log")

    def __init__(self) -> None:
        self.paths = PathsAdapter()
        self.processes = ProcessesAdapter()
        self.evidence = EvidenceAdapter()
        self.samples = SamplesAdapter()
        self.memory = MemoryAdapter()
        self.failures = FailuresAdapter()
        self.reports = ReportsAdapter()
        self.diagnostics = DiagnosticsAdapter()
        self.log = LogAdapter()


def build_ports() -> CrashPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return CrashPorts()


class PathsAdapter:
    """路径推导。"""

    def local_low(self) -> Path:
        return _paths._endfield_local_low()

    def crash_root(self) -> Path:
        return _paths._crash_root()

    def bundles_root(self, config: AppConfig) -> Path:
        return _paths.bundles_root(config)

    def crash_memory_path(self, config: AppConfig) -> Path:
        return _paths.crash_memory_path(config)

    def launch_failure_path(self, config: AppConfig) -> Path:
        return _paths.launch_failure_path(config)

    def proven_combos_path(self, config: AppConfig) -> Path:
        return _paths.proven_combos_path(config)

    def diagnostics_game_dir(self, config: AppConfig) -> Path | None:
        return _paths.diagnostics_game_dir(config)


class ProcessesAdapter:
    """进程查询 / 等待 / 起后台线程。"""

    def game_pids(self) -> list[int]:
        return _procs._process_ids()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def start_thread(self, target: Callable[[], None], *, name: str) -> Any:
        thread = threading.Thread(target=target, name=name, daemon=True)
        thread.start()
        return thread


class EvidenceAdapter:
    """这台机器上的观测结论（读文件与解析都在 crash/*）。"""

    def injection_snapshot(self, config: AppConfig) -> dict[str, Any]:
        return _snapshot.injection_snapshot(config)

    def xxmi_inject_lines(self, config: AppConfig, limit: int = 6) -> list[str]:
        return _snapshot._xxmi_inject_lines(config, limit=limit)

    def wer_crash_modules(self, since: float | None = None) -> list[str]:
        return _wer.wer_crash_modules(since)

    def wer_exception_detail(self, since: float | None = None) -> dict[str, str]:
        return _wer.wer_exception_detail(since)

    def crash_sight_lines(self, config: AppConfig, *, since: float | None = None,
                          limit: int = 4) -> list[str]:
        return _crashsight._crash_sight_lines(config, since=since, limit=limit)

    def crash_sight_upload_lines(self, config: AppConfig, *,
                                 since: float | None = None) -> list[str]:
        return _crashsight._crash_sight_upload_lines(config, since=since)

    def normal_exit_marker(self) -> bool:
        return _player_log._normal_exit_marker()

    def player_log_text(self) -> str:
        return _player_log.player_log_text()

    def recent_crash_dirs(self, limit: int = 2) -> list[Path]:
        return _player_log.recent_crash_dirs(limit=limit)

    def crash_player_log_section(self, crash_dir: Path) -> dict[str, Any]:
        return _player_log._player_log_crash_section(crash_dir)

    def game_errors(self, config: AppConfig, limit: int = 20) -> list[str]:
        return _game_errors._extract_game_errors(config, limit=limit)

    def addon_exit_kind(self, config: AppConfig) -> str:
        return _addon_log.addon_exit_kind(config)

    def reshade_log_verdict(self, config: AppConfig) -> str:
        return _addon_log.reshade_log_verdict(config)

    def stuck_on_crt_dialog(self) -> str:
        return _crt_dialog.stuck_on_crt_dialog()

    def nr_settings_snapshot(self, config: AppConfig) -> str:
        return _nr.nr_settings_snapshot(config)

    def current_driver_branch(self) -> tuple[int, int] | None:
        return _nr.current_driver_branch()

    def nr_engine_version(self, config: AppConfig) -> tuple[int, int] | None:
        return _nr.nr_engine_version(config)

    def nr_ran_ok(self, config: AppConfig) -> bool:
        return _nr.nr_ran_ok(config)

    def nr_engine_driver_mismatch(self, config: AppConfig) -> str:
        return _nr.nr_engine_driver_mismatch(config)

    def nr_provider_conflict(self, config: AppConfig) -> str:
        return _nr.nr_provider_conflict(config)

    def nr_evaluate_crash(self, config: AppConfig) -> str:
        return _nr.nr_evaluate_crash(config)

    def nr_toggle_flap(self, config: AppConfig, *, window: float = 3.0) -> str:
        return _nr.nr_toggle_flap(config, window=window)

    def streamline_manifest_broken(self, config: AppConfig) -> str:
        return _streamline.streamline_manifest_broken(config)

    def streamline_ota_files(self, config: AppConfig) -> list[Path]:
        return _streamline.streamline_ota_files(config)

    def repair_streamline_manifest(self, config: AppConfig, *,
                                   log: Logger | None = None) -> list[str]:
        return _streamline.repair_streamline_manifest(config, log=log)

    def dlss5_crash_record(self, config: AppConfig,
                            started_at: float | None = None) -> dict[str, Any] | None:
        return _dlss5_record.dlss5_crash_record(config, started_at)

    def gpu_driver_vulkan_crash(self, config: AppConfig, *, since: float | None = None) -> str:
        return _advice.gpu_driver_vulkan_crash(config, since=since)


class SamplesAdapter:
    """运行时采样与注入时间线。"""

    def reset_samples(self, config: AppConfig) -> None:
        _samples.reset(config)

    def sample(self, config: AppConfig, pid: int, *,
               known_modules: set[str]) -> dict[str, Any] | None:
        return _samples.sample_runtime(config, pid, known_modules=known_modules)

    def append_sample(self, config: AppConfig, entry: dict[str, Any]) -> None:
        _samples.append(config, entry)

    def read_samples(self, config: AppConfig) -> list[dict[str, Any]]:
        return _samples.read_all(config)

    def summarise_samples(self, samples: list[dict[str, Any]]) -> str:
        return _samples.summarise(samples)

    def arm_game_start(self, config: AppConfig, pid: int, *,
                       command_line: str, log: Logger) -> None:
        _timeline.arm_game_start(config, pid, command_line=command_line, log=log)

    def record_phase(self, config: AppConfig, phase: str, *,
                     pid: int | None, note: str, log: Logger) -> None:
        _timeline.record_phase(config, phase, pid=pid, note=note, log=log)

    def poll_game_start(self, config: AppConfig, pid: int, *, log: Logger) -> None:
        _timeline.poll_game_start(config, pid, log=log)

    def read_injection_trace(self, config: AppConfig) -> list[dict[str, Any]]:
        return _timeline.read_all(config)

    def render_injection_trace(self, entries: list[dict[str, Any]]) -> str:
        return _timeline.render(entries)


class MemoryAdapter:
    """崩溃记忆与两组台账。"""

    def read_crash_memory(self, config: AppConfig) -> list[dict[str, Any]]:
        return _memory_store.read_crash_memory(config)

    def write_crash_memory(self, config: AppConfig, entries: list[dict[str, Any]]) -> None:
        _memory_store.write_crash_memory(config, entries)

    def current_nrstyle(self, config: AppConfig) -> str:
        return _memory_store._current_nrstyle(config)

    def staging_mods(self, config: AppConfig, *,
                     include_dependencies: bool = False) -> list[str]:
        return _staging.staging_mods(config, include_dependencies=include_dependencies)

    def crash_memory_limit(self) -> int:
        return _constants.CRASH_MEMORY_LIMIT

    def proven_combos(self, config: AppConfig) -> list[list[str]]:
        return _proven.proven_combos(config)

    def write_proven_combos(self, config: AppConfig, combos: list[list[str]]) -> None:
        _proven.write_proven_combos(config, combos)


class FailuresAdapter:
    """「连续启动失败」台账。"""

    def read_launch_failures(self, config: AppConfig) -> dict[str, Any]:
        return _launch_failures.read_launch_failures(config)

    def write_launch_failures(self, config: AppConfig, state: dict[str, Any]) -> bool:
        return _launch_failures._write_launch_failures(config, state)


class ReportsAdapter:
    """往崩溃包里放东西的动作。"""

    def write_text(self, path: Path, text: str) -> None:
        path.write_text(text, encoding="utf-8")

    def copy_file(self, src: Path, dest: Path) -> bool:
        try:
            shutil.copy2(src, dest)
            return True
        except OSError:
            return False

    def size_of(self, path: Path) -> int:
        return _bundle_zip.size_of(path)

    def ensure_dir(self, path: Path) -> None:
        _bundle_zip.ensure_dir(path)

    def make_zip(self, bundle_dir: Path, zip_path: Path) -> bool:
        return _bundle_zip.make_zip(bundle_dir, zip_path)

    def unique_dir(self, base: Path) -> Path:
        return _bundle_zip.unique_dir(base)

    def controller_logs(self, config: AppConfig) -> list[Path]:
        return sorted((config.runtime_path / "logs").glob("EndfieldModController-*.log"))

    def environment_text(self, config: AppConfig) -> str:
        return _bundle_env._environment_text(config)

    def runtime_inventory_text(self, config: AppConfig) -> str:
        return runtime_assets.inventory_text(config)

    def collect_game_logs(self, config: AppConfig, dest: Path) -> list[str]:
        return _bundle_game.collect_game_logs(config, dest)

    def collect_full_game_logs(self, config: AppConfig, dest: Path) -> None:
        _bundle_game._collect_full_game_logs(config, dest)

    def collect_crash_dumps(self, config: AppConfig, dest: Path) -> int:
        return _bundle_game._collect_crash_dumps(config, dest)

    def collect_game_config(self, config: AppConfig, dest: Path) -> None:
        _bundle_game._collect_game_config(config, dest)

    def collect_injection_files(self, config: AppConfig, dest: Path) -> None:
        _bundle_game._collect_injection_files(config, dest)

    def collect_mods_tree(self, config: AppConfig, dest: Path) -> int:
        return _bundle_side._collect_mods_tree(config, dest)

    def collect_event_log(self, config: AppConfig, dest: Path,
                          started_at: float | None) -> None:
        _bundle_side._collect_event_log(config, dest, started_at)

    def collect_xxmi_log(self, config: AppConfig, dest: Path) -> None:
        _bundle_side._collect_xxmi_log(config, dest)

    def collect_extra_evidence(self, config: AppConfig, dest: Path) -> None:
        _bundle_env._collect_extra_evidence(config, dest)

    def collect_diagnosis_files(self, config: AppConfig, dest: Path, *,
                                log: Logger | None = None) -> list[str]:
        return _diag_files.collect_diagnosis_files(config, dest, log=log)

    def latest_bundle(self, config: AppConfig) -> dict[str, Any]:
        return _bundle_zip.latest_bundle(config)


class DiagnosticsAdapter:
    """自检侧的既有结论。"""

    def mod_conflict_state(self, config: AppConfig) -> dict[str, Any]:
        return diagnostics.mod_conflict_state(config)

    def describe_exit_code(self, code: int) -> str:
        return diagnostics.describe_exit_code(code)


class LogAdapter:
    """崩溃类日志。"""

    def log(self, config: AppConfig, message: str) -> None:
        _log._log(config, message)
