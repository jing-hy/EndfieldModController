# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃取证门面：调用方与测试按 crashwatch.X 取用。

分层：本文件 = 组合根 + 兼容面。顺序与判断在 usecases/crash/（只经端口），
读/写原语在 crash/，端口实现是 adapters/crash_ports.py。

为什么还是 *args/**kwargs：这是 60+ 处调用方与 15 个测试文件的兼容面，
签名漂移会变成运行时 TypeError；真正的签名在用例层（单测直接调那里）。
"""
from __future__ import annotations

from typing import Any

from .adapters.crash_ports import build_ports as _build_ports

from .crash.addon_log import (  # noqa: F401
    _addon_log_paths,
    addon_exit_kind,
    reshade_log_verdict,
)

from .crash.advice import (  # noqa: F401
    _crash_player_logs,
    gpu_driver_vulkan_crash,
)

from .crash.bundle_env import (  # noqa: F401
    _collect_extra_evidence,
    _environment_text,
)

from .crash.bundle_game import (  # noqa: F401
    _collect_crash_dumps,
    _collect_full_game_logs,
    _collect_game_config,
    _collect_injection_files,
    collect_game_logs,
)

from .crash.bundle_side import (  # noqa: F401
    _collect_event_log,
    _collect_mods_tree,
    _collect_xxmi_log,
)

from .crash.bundle_zip import (  # noqa: F401
    latest_bundle,
    make_zip,
    unique_dir,
)

from .crash.constants import (  # noqa: F401
    BUNDLE_DIR_NAME,
    COMBO_SUCCESS_ALIVE_SECONDS,
    CRASH_MEMORY_LIMIT,
    CRASH_MEMORY_NAME,
    GAME_PROCESS,
    GRAPHICS_FAULT_MODULES,
    LAUNCH_FAILURE_NAME,
    PROVEN_COMBOS_LIMIT,
    PROVEN_COMBOS_NAME,
    STRONG_REPAIR_THRESHOLD,
    _ADDON_LOG_NAME,
    _CONTROLLER_DIRS,
    _CRASH_RECORD_RE,
    _CRT_DIALOG_HINTS,
    _DIALOG_CLASS,
    _EXCEPTION_NAMES,
    _GAME_ERR_RE,
    _GPU_DRIVER_VULKAN_MARKERS,
    _LAUNCH_FAILURE_HISTORY,
    _NRSTYLE_BAD_VALUE,
    _NR_DRIVER_BAD_MIN,
    _NR_ENGINE_BAD_MAX,
    _RIVAL_NR_PROVIDERS,
    _STREAMLINE_MANIFEST_MARKERS,
    _THIRD_PARTY_HINT,
    _WER_PAIR_RE,
)

from .crash.crashsight import (  # noqa: F401
    _crash_sight_lines,
    _crash_sight_upload_lines,
)

from .crash.crt_dialog import (  # noqa: F401
    _visible_windows,
    stuck_on_crt_dialog,
)

from .crash.diag_files import (  # noqa: F401
    collect_diagnosis_files,
)

from .crash.dlss5_record import (  # noqa: F401
    dlss5_crash_record,
)

from .crash.game_errors import (  # noqa: F401
    _error_signature,
    _extract_game_errors,
)

from .crash.launch_failures import (  # noqa: F401
    _write_launch_failures,
    read_launch_failures,
)

from .crash.log import (  # noqa: F401
    _log,
)

from .crash.memory_store import (  # noqa: F401
    _current_nrstyle,
    read_crash_memory,
    write_crash_memory,
)

from .crash.nr import (  # noqa: F401
    _driver_branch,
    current_driver_branch,
    nr_engine_driver_mismatch,
    nr_engine_version,
    nr_evaluate_crash,
    nr_provider_conflict,
    nr_ran_ok,
    nr_settings_snapshot,
    nr_toggle_flap,
)

from .crash.paths import (  # noqa: F401
    _crash_root,
    _endfield_local_low,
    _player_log_candidates,
    bundles_root,
    crash_memory_path,
    diagnostics_game_dir,
    launch_failure_path,
    nvidia_config_roots,
    proven_combos_path,
)

from .crash.player_log import (  # noqa: F401
    _normal_exit_marker,
    _player_log_crash_section,
    player_log_text,
)

from .crash.procs import (  # noqa: F401
    _process_ids,
)

from .crash.proven import (  # noqa: F401
    proven_combos,
    write_proven_combos,
)

from .crash.samples import (  # noqa: F401
    append,
    read_all,
    reset,
    sample_runtime,
    summarise,
)

from .crash.snapshot import (  # noqa: F401
    _xxmi_inject_lines,
    injection_snapshot,
)

from .crash.staging import (  # noqa: F401
    _is_dependency_dir,
    staging_mods,
)

from .crash.streamline import (  # noqa: F401
    _broken_config_file,
    repair_streamline_manifest,
    streamline_manifest_broken,
    streamline_ota_files,
)

from .crash.timeline import (  # noqa: F401
    arm_game_start,
    poll_game_start,
    read_all,
    record_phase,
    render,
)

from .crash.wer import (  # noqa: F401
    _recent_wer_texts,
    _wer_named_fields,
    _wer_text,
    wer_crash_modules,
    wer_exception_detail,
)

from .usecases.crash.verdict import (  # noqa: F401
    _same_combo,
    combo_succeeded,
    is_crash,
    same_combo,
)

from .usecases.crash.watch_state import (  # noqa: F401
    _WATCH,
    take_bundle,
    watch_state,
)

from .usecases.crash.advice import (  # noqa: F401
    crash_advice as _crash_advice,
    fault_modules as _fault_modules,
)

from .usecases.crash.bundle import (  # noqa: F401
    latest_bundle as _latest_bundle,
    make_bundle as _make_bundle,
)

from .usecases.crash.classify import (  # noqa: F401
    classify_cause as _classify_cause,
)

from .usecases.crash.evidence import (  # noqa: F401
    collect_evidence as _collect_evidence,
)

from .usecases.crash.forensics import (  # noqa: F401
    crash_forensics as _crash_forensics,
)

from .usecases.crash.launch_failures import (  # noqa: F401
    mark_strong_repair_prompted as _mark_strong_repair_prompted,
    read_launch_failures as _read_launch_failures,
    record_launch_result as _record_launch_result,
    reset_launch_failures as _reset_launch_failures,
    strong_repair_status as _strong_repair_status,
)

from .usecases.crash.memory import (  # noqa: F401
    conflict_pair_proven as _conflict_pair_proven,
    forget_crashes_for_combo as _forget_crashes_for_combo,
    proven_combos as _proven_combos,
    record_proven_combo as _record_proven_combo,
    remember_crash as _remember_crash,
)

from .usecases.crash.report import (  # noqa: F401
    write_report as _write_report,
)

from .usecases.crash.report_text import (  # noqa: F401
    _render_report as __render_report,
)

from .usecases.crash.risks import (  # noqa: F401
    prelaunch_risks as _prelaunch_risks,
)

from .usecases.crash.watch import (  # noqa: F401
    arm_runtime_watch as _arm_runtime_watch,
    on_game_exit as _on_game_exit,
    poll_runtime_watch as _poll_runtime_watch,
    start_watch as _start_watch,
)


def crash_advice(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _crash_advice(_build_ports(), *args, **kwargs)


def fault_modules(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _fault_modules(_build_ports(), *args, **kwargs)


def latest_bundle(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _latest_bundle(_build_ports(), *args, **kwargs)


def make_bundle(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _make_bundle(_build_ports(), *args, **kwargs)


def classify_cause(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _classify_cause(_build_ports(), *args, **kwargs)


def collect_evidence(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _collect_evidence(_build_ports(), *args, **kwargs)


def crash_forensics(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _crash_forensics(_build_ports(), *args, **kwargs)


def mark_strong_repair_prompted(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _mark_strong_repair_prompted(_build_ports(), *args, **kwargs)


def read_launch_failures(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _read_launch_failures(_build_ports(), *args, **kwargs)


def record_launch_result(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _record_launch_result(_build_ports(), *args, **kwargs)


def reset_launch_failures(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _reset_launch_failures(_build_ports(), *args, **kwargs)


def strong_repair_status(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _strong_repair_status(_build_ports(), *args, **kwargs)


def conflict_pair_proven(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _conflict_pair_proven(_build_ports(), *args, **kwargs)


def forget_crashes_for_combo(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _forget_crashes_for_combo(_build_ports(), *args, **kwargs)


def proven_combos(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _proven_combos(_build_ports(), *args, **kwargs)


def record_proven_combo(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _record_proven_combo(_build_ports(), *args, **kwargs)


def remember_crash(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _remember_crash(_build_ports(), *args, **kwargs)


def write_report(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _write_report(_build_ports(), *args, **kwargs)


def _render_report(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return __render_report(_build_ports(), *args, **kwargs)


def prelaunch_risks(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _prelaunch_risks(_build_ports(), *args, **kwargs)


def arm_runtime_watch(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _arm_runtime_watch(_build_ports(), *args, **kwargs)


def on_game_exit(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _on_game_exit(_build_ports(), *args, **kwargs)


def poll_runtime_watch(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _poll_runtime_watch(_build_ports(), *args, **kwargs)


def start_watch(*args: Any, **kwargs: Any) -> Any:
    """组合根：注入端口后交给用例层（顺序不在这里）。"""
    return _start_watch(_build_ports(), *args, **kwargs)


__all__ = [
    "BUNDLE_DIR_NAME",
    "COMBO_SUCCESS_ALIVE_SECONDS",
    "CRASH_MEMORY_LIMIT",
    "CRASH_MEMORY_NAME",
    "GAME_PROCESS",
    "GRAPHICS_FAULT_MODULES",
    "LAUNCH_FAILURE_NAME",
    "PROVEN_COMBOS_LIMIT",
    "PROVEN_COMBOS_NAME",
    "STRONG_REPAIR_THRESHOLD",
    "_ADDON_LOG_NAME",
    "_CONTROLLER_DIRS",
    "_CRASH_RECORD_RE",
    "_CRT_DIALOG_HINTS",
    "_DIALOG_CLASS",
    "_EXCEPTION_NAMES",
    "_GAME_ERR_RE",
    "_GPU_DRIVER_VULKAN_MARKERS",
    "_LAUNCH_FAILURE_HISTORY",
    "_NRSTYLE_BAD_VALUE",
    "_NR_DRIVER_BAD_MIN",
    "_NR_ENGINE_BAD_MAX",
    "_RIVAL_NR_PROVIDERS",
    "_STREAMLINE_MANIFEST_MARKERS",
    "_THIRD_PARTY_HINT",
    "_WATCH",
    "_WER_PAIR_RE",
    "_addon_log_paths",
    "_broken_config_file",
    "_collect_crash_dumps",
    "_collect_event_log",
    "_collect_extra_evidence",
    "_collect_full_game_logs",
    "_collect_game_config",
    "_collect_injection_files",
    "_collect_mods_tree",
    "_collect_xxmi_log",
    "_crash_player_logs",
    "_crash_root",
    "_crash_sight_lines",
    "_crash_sight_upload_lines",
    "_current_nrstyle",
    "_driver_branch",
    "_endfield_local_low",
    "_environment_text",
    "_error_signature",
    "_extract_game_errors",
    "_is_dependency_dir",
    "_log",
    "_normal_exit_marker",
    "_player_log_candidates",
    "_player_log_crash_section",
    "_process_ids",
    "_recent_wer_texts",
    "_render_report",
    "_same_combo",
    "_visible_windows",
    "_wer_named_fields",
    "_wer_text",
    "_write_launch_failures",
    "_xxmi_inject_lines",
    "addon_exit_kind",
    "append",
    "arm_game_start",
    "arm_runtime_watch",
    "bundles_root",
    "classify_cause",
    "collect_diagnosis_files",
    "collect_evidence",
    "collect_game_logs",
    "combo_succeeded",
    "conflict_pair_proven",
    "crash_advice",
    "crash_forensics",
    "crash_memory_path",
    "current_driver_branch",
    "diagnostics_game_dir",
    "dlss5_crash_record",
    "fault_modules",
    "forget_crashes_for_combo",
    "gpu_driver_vulkan_crash",
    "injection_snapshot",
    "is_crash",
    "latest_bundle",
    "launch_failure_path",
    "make_bundle",
    "make_zip",
    "mark_strong_repair_prompted",
    "nr_engine_driver_mismatch",
    "nr_engine_version",
    "nr_evaluate_crash",
    "nr_provider_conflict",
    "nr_ran_ok",
    "nr_settings_snapshot",
    "nr_toggle_flap",
    "nvidia_config_roots",
    "on_game_exit",
    "player_log_text",
    "poll_game_start",
    "poll_runtime_watch",
    "prelaunch_risks",
    "proven_combos",
    "proven_combos_path",
    "read_all",
    "read_crash_memory",
    "read_launch_failures",
    "record_launch_result",
    "record_phase",
    "record_proven_combo",
    "remember_crash",
    "render",
    "repair_streamline_manifest",
    "reset",
    "reset_launch_failures",
    "reshade_log_verdict",
    "same_combo",
    "sample_runtime",
    "staging_mods",
    "start_watch",
    "streamline_manifest_broken",
    "streamline_ota_files",
    "strong_repair_status",
    "stuck_on_crt_dialog",
    "summarise",
    "take_bundle",
    "unique_dir",
    "watch_state",
    "wer_crash_modules",
    "wer_exception_detail",
    "write_crash_memory",
    "write_proven_combos",
    "write_report",
]
