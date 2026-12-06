# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃取证门面：调用方与测试按 crashwatch.X 取用。

实现在 crash/ 子包（一个模块一件事）；这里只做 re-export（同一个对象，不是复制品）。
"""
from __future__ import annotations

from .crash.constants import (  # noqa: F401
    GAME_PROCESS,
    _THIRD_PARTY_HINT,
    _CRASH_RECORD_RE,
    _NRSTYLE_BAD_VALUE,
    _ADDON_LOG_NAME,
    _EXCEPTION_NAMES,
    _WER_PAIR_RE,
    _DIALOG_CLASS,
    _CRT_DIALOG_HINTS,
    _RIVAL_NR_PROVIDERS,
    _NR_ENGINE_BAD_MAX,
    _NR_DRIVER_BAD_MIN,
    _STREAMLINE_MANIFEST_MARKERS,
    CRASH_MEMORY_NAME,
    CRASH_MEMORY_LIMIT,
    _CONTROLLER_DIRS,
    LAUNCH_FAILURE_NAME,
    STRONG_REPAIR_THRESHOLD,
    _LAUNCH_FAILURE_HISTORY,
    PROVEN_COMBOS_NAME,
    PROVEN_COMBOS_LIMIT,
    GRAPHICS_FAULT_MODULES,
    _GPU_DRIVER_VULKAN_MARKERS,
    _GAME_ERR_RE,
    BUNDLE_DIR_NAME,
    COMBO_SUCCESS_ALIVE_SECONDS,
)
from .crash.log import (  # noqa: F401
    _log,
)
from .crash.procs import (  # noqa: F401
    _process_ids,
)
from .crash.paths import (  # noqa: F401
    _endfield_local_low,
    _crash_root,
    bundles_root,
    crash_memory_path,
    launch_failure_path,
    proven_combos_path,
    diagnostics_game_dir,
    _player_log_candidates,
    nvidia_config_roots,
)
from .crash.wer import (  # noqa: F401
    _wer_text,
    _wer_named_fields,
    _recent_wer_texts,
    wer_crash_modules,
    wer_exception_detail,
)
from .crash.crashsight import (  # noqa: F401
    _crash_sight_lines,
    _crash_sight_upload_lines,
)
from .crash.player_log import (  # noqa: F401
    _normal_exit_marker,
    _player_log_crash_section,
)
from .crash.game_errors import (  # noqa: F401
    _error_signature,
    _extract_game_errors,
)
from .crash.addon_log import (  # noqa: F401
    _addon_log_paths,
    addon_exit_kind,
    reshade_log_verdict,
)
from .crash.crt_dialog import (  # noqa: F401
    _visible_windows,
    stuck_on_crt_dialog,
)
from .crash.nr import (  # noqa: F401
    nr_settings_snapshot,
    _driver_branch,
    current_driver_branch,
    nr_engine_version,
    nr_ran_ok,
    nr_engine_driver_mismatch,
    nr_provider_conflict,
    nr_evaluate_crash,
    nr_toggle_flap,
)
from .crash.streamline import (  # noqa: F401
    _broken_config_file,
    streamline_manifest_broken,
    streamline_ota_files,
    repair_streamline_manifest,
)
from .crash.dlss5_record import (  # noqa: F401
    dlss5_crash_record,
)
from .crash.snapshot import (  # noqa: F401
    injection_snapshot,
    _xxmi_inject_lines,
)
from .crash.verdict import (  # noqa: F401
    is_crash,
    combo_succeeded,
)
from .crash.classify import (  # noqa: F401
    classify_cause,
)
from .crash.advice import (  # noqa: F401
    fault_modules,
    _crash_player_logs,
    gpu_driver_vulkan_crash,
    crash_advice,
)
from .crash.forensics import (  # noqa: F401
    crash_forensics,
)
from .crash.staging import (  # noqa: F401
    _is_dependency_dir,
    staging_mods,
)
from .crash.memory_store import (  # noqa: F401
    read_crash_memory,
    _current_nrstyle,
    remember_crash,
)
from .crash.combo import (  # noqa: F401
    _same_combo,
    same_combo,
)
from .crash.memory_forget import (  # noqa: F401
    forget_crashes_for_combo,
)
from .crash.proven import (  # noqa: F401
    proven_combos,
    record_proven_combo,
    conflict_pair_proven,
)
from .crash.launch_failures import (  # noqa: F401
    read_launch_failures,
    _write_launch_failures,
    record_launch_result,
    strong_repair_status,
    mark_strong_repair_prompted,
    reset_launch_failures,
)
from .crash.risks import (  # noqa: F401
    prelaunch_risks,
)
from .crash.evidence import (  # noqa: F401
    collect_evidence,
)
from .crash.report_text import (  # noqa: F401
    _render_report,
)
from .crash.report_io import (  # noqa: F401
    write_report,
)
from .crash.bundle_game import (  # noqa: F401
    collect_game_logs,
    _collect_full_game_logs,
    _collect_crash_dumps,
    _collect_game_config,
    _collect_injection_files,
)
from .crash.bundle_env import (  # noqa: F401
    _environment_text,
    _collect_extra_evidence,
)
from .crash.bundle_side import (  # noqa: F401
    _collect_mods_tree,
    _collect_event_log,
    _collect_xxmi_log,
)
from .crash.diag_files import (  # noqa: F401
    collect_diagnosis_files,
)
from .crash.bundle import (  # noqa: F401
    make_bundle,
    latest_bundle,
)
from .crash.watch_state import (  # noqa: F401
    _WATCH,
    watch_state,
    take_bundle,
)
from .crash.watch import (  # noqa: F401
    arm_runtime_watch,
    poll_runtime_watch,
    on_game_exit,
    start_watch,
)

__all__ = [
    "GAME_PROCESS",
    "_THIRD_PARTY_HINT",
    "_CRASH_RECORD_RE",
    "_NRSTYLE_BAD_VALUE",
    "_ADDON_LOG_NAME",
    "_EXCEPTION_NAMES",
    "_WER_PAIR_RE",
    "_DIALOG_CLASS",
    "_CRT_DIALOG_HINTS",
    "_RIVAL_NR_PROVIDERS",
    "_NR_ENGINE_BAD_MAX",
    "_NR_DRIVER_BAD_MIN",
    "_STREAMLINE_MANIFEST_MARKERS",
    "CRASH_MEMORY_NAME",
    "CRASH_MEMORY_LIMIT",
    "_CONTROLLER_DIRS",
    "LAUNCH_FAILURE_NAME",
    "STRONG_REPAIR_THRESHOLD",
    "_LAUNCH_FAILURE_HISTORY",
    "PROVEN_COMBOS_NAME",
    "PROVEN_COMBOS_LIMIT",
    "GRAPHICS_FAULT_MODULES",
    "_GPU_DRIVER_VULKAN_MARKERS",
    "_GAME_ERR_RE",
    "BUNDLE_DIR_NAME",
    "COMBO_SUCCESS_ALIVE_SECONDS",
    "_log",
    "_process_ids",
    "_endfield_local_low",
    "_crash_root",
    "bundles_root",
    "crash_memory_path",
    "launch_failure_path",
    "proven_combos_path",
    "diagnostics_game_dir",
    "_player_log_candidates",
    "nvidia_config_roots",
    "_wer_text",
    "_wer_named_fields",
    "_recent_wer_texts",
    "wer_crash_modules",
    "wer_exception_detail",
    "_crash_sight_lines",
    "_crash_sight_upload_lines",
    "_normal_exit_marker",
    "_player_log_crash_section",
    "_error_signature",
    "_extract_game_errors",
    "_addon_log_paths",
    "addon_exit_kind",
    "reshade_log_verdict",
    "_visible_windows",
    "stuck_on_crt_dialog",
    "nr_settings_snapshot",
    "_driver_branch",
    "current_driver_branch",
    "nr_engine_version",
    "nr_ran_ok",
    "nr_engine_driver_mismatch",
    "nr_provider_conflict",
    "nr_evaluate_crash",
    "nr_toggle_flap",
    "_broken_config_file",
    "streamline_manifest_broken",
    "streamline_ota_files",
    "repair_streamline_manifest",
    "dlss5_crash_record",
    "injection_snapshot",
    "_xxmi_inject_lines",
    "is_crash",
    "combo_succeeded",
    "classify_cause",
    "fault_modules",
    "_crash_player_logs",
    "gpu_driver_vulkan_crash",
    "crash_advice",
    "crash_forensics",
    "_is_dependency_dir",
    "staging_mods",
    "read_crash_memory",
    "_current_nrstyle",
    "remember_crash",
    "_same_combo",
    "same_combo",
    "forget_crashes_for_combo",
    "proven_combos",
    "record_proven_combo",
    "conflict_pair_proven",
    "read_launch_failures",
    "_write_launch_failures",
    "record_launch_result",
    "strong_repair_status",
    "mark_strong_repair_prompted",
    "reset_launch_failures",
    "prelaunch_risks",
    "collect_evidence",
    "_render_report",
    "write_report",
    "collect_game_logs",
    "_collect_full_game_logs",
    "_collect_crash_dumps",
    "_collect_game_config",
    "_collect_injection_files",
    "_environment_text",
    "_collect_extra_evidence",
    "_collect_mods_tree",
    "_collect_event_log",
    "_collect_xxmi_log",
    "collect_diagnosis_files",
    "make_bundle",
    "latest_bundle",
    "_WATCH",
    "watch_state",
    "take_bundle",
    "arm_runtime_watch",
    "poll_runtime_watch",
    "on_game_exit",
    "start_watch",
]
