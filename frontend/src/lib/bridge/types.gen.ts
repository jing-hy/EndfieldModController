// SPDX-License-Identifier: AGPL-3.0-only
// ⚠️ 自动生成，勿手改：由 scripts/gen_bridge_types.py 从后端接口层生成。
// 改了后端接口层就跑一次脚本；忘了跑会被 tests/architecture/test_bridge_types_sync.py 拦下。

/** 后端接口层的公开方法名（共 195 个）。 */
export const API_METHODS = [
  "active_download_count",
  "alert_action",
  "announcements_seen",
  "antivirus_apply_exclusions",
  "antivirus_check",
  "antivirus_restore",
  "apply_app_update",
  "apply_selection",
  "audit_game_injections",
  "autodetect_paths",
  "cancel_mod_downloads",
  "character_avatar_status",
  "character_gallery",
  "character_sync_now",
  "check_app_update",
  "check_component_updates",
  "check_integrity",
  "choose_background_image",
  "choose_mod_backup_dir",
  "choose_path",
  "clean_game_injections",
  "clear_all_game_injections",
  "clear_all_logs",
  "clear_background_image",
  "clear_download_lines",
  "clear_launch_log",
  "clear_mod_downloads",
  "clear_run_logs",
  "collect_crash_report",
  "component_addon_status",
  "component_versions",
  "config",
  "confirm_exit",
  "conflict_groups",
  "crash_bundle_status",
  "crash_watch_state",
  "debug_info",
  "delete_mod",
  "dependency_status",
  "dismiss_injection_notice",
  "dlss5_status",
  "download_app_update",
  "download_character_avatars",
  "download_reshade",
  "downloads_active_count",
  "downloads_cancel",
  "downloads_clear",
  "downloads_pause",
  "downloads_resume",
  "downloads_snapshot",
  "eff_install",
  "eff_status",
  "enable_anti_cheat_safe_mode",
  "enable_d3d12_proxy_mode",
  "ensure_initialized",
  "export_diagnostics",
  "file_watchdog_ack",
  "first_run_state",
  "force_close_game",
  "force_repair",
  "game_backups",
  "game_clean_audit",
  "game_clean_backup_and_clean",
  "game_clean_backups",
  "game_clean_restore",
  "game_multi_instance_status",
  "game_original_apply_repair",
  "game_original_cancel_repair",
  "game_original_check",
  "game_original_fetch_official",
  "game_original_import_official",
  "game_original_open_dir",
  "game_original_plan_repair",
  "game_original_purge_backup",
  "game_original_status",
  "game_running",
  "get_app_info",
  "get_config",
  "get_dependency_progress",
  "get_download_settings",
  "get_mod_cover",
  "get_state",
  "has_active_downloads",
  "hot_reload",
  "import_assets_bundle",
  "import_deps_bundle",
  "import_manual_mods",
  "import_mod_archive",
  "import_mod_begin",
  "import_mod_chunk",
  "import_mod_finish",
  "install_all_new_components",
  "install_dlss5_component",
  "install_vc_runtime",
  "jiggle_efmi_status",
  "known_characters",
  "launch",
  "launch_failure_status",
  "launch_game",
  "launch_migoto_loader",
  "launch_official_gui",
  "launch_preview",
  "launch_secondary_motion",
  "log",
  "log_frontend_error",
  "mark_strong_repair_prompted",
  "mod_backup_status",
  "mod_download_progress",
  "mod_store_categories",
  "mod_store_check_updates",
  "mod_store_detail",
  "mod_store_head_refresh",
  "mod_store_installed_list",
  "mod_store_installed_map",
  "mod_store_list",
  "mod_store_prefetch",
  "mod_store_prepare_images",
  "mod_store_refresh_index",
  "mod_store_task_status",
  "mod_store_thumbnail",
  "mod_store_update_all",
  "open_download_dir",
  "open_external",
  "open_jiggle_efmi_upstream",
  "open_logs_dir",
  "open_mod_backup_dir",
  "open_path",
  "open_path_in_explorer",
  "open_poser_web_ui",
  "overlay_call",
  "overlay_panel_state",
  "pause_mod_downloads",
  "pending_characters",
  "pending_component_updates",
  "pending_update",
  "poser_install",
  "poser_log_tail",
  "poser_status",
  "poser_uninstall",
  "prelaunch_alerts",
  "prelaunch_risks",
  "prepare",
  "prepare_launch",
  "purge_mod",
  "read_diagnostic_log",
  "read_launch_log",
  "rename_mod",
  "repair_integrity",
  "reset_dependencies_and_redownload",
  "resolve_mod_conflicts",
  "restore_all_game_injections",
  "restore_anti_cheat_safe_mode",
  "restore_d3d12_proxy_mode",
  "restore_game_injections",
  "resume_mod_downloads",
  "rollback",
  "save_config",
  "sbm_data_status",
  "scan",
  "secondary_motion_install",
  "secondary_motion_status",
  "secondary_motion_uninstall",
  "set_component_addon",
  "set_dlss5_injection",
  "set_download_mirror",
  "set_download_settings",
  "set_eff_enabled",
  "set_eff_hotkey",
  "set_hotkey_takeover",
  "set_minimal_injection",
  "set_mod_backup_dir",
  "set_mod_backup_enabled",
  "set_mod_character",
  "set_mod_cover",
  "set_mod_group",
  "set_mod_kind",
  "set_panel_enabled",
  "set_panel_hotkey",
  "set_poser_enabled",
  "set_reshade_disabled",
  "shutdown",
  "start_app_update",
  "start_dependency_update",
  "start_full_update",
  "start_mod_download",
  "ui_api_status",
  "ui_automation_poll",
  "ui_automation_result",
  "ui_automation_status",
  "ui_ready",
  "undo_alert_safe_mode",
  "update_component",
  "update_dependencies",
  "vc_runtime_status",
  "xxmi_running",
] as const;

/** 合法桥接方法名。 */
export type ApiMethod = (typeof API_METHODS)[number];

/** 按接口层分组（排查时看哪个 mixin 负责）。 */
export const API_METHODS_BY_GROUP = {
  "archive_import": [
    "import_assets_bundle",
    "import_deps_bundle",
    "import_manual_mods",
    "import_mod_archive",
    "import_mod_begin",
    "import_mod_chunk",
    "import_mod_finish",
  ],
  "core": [
    "config",
    "confirm_exit",
    "log",
    "mark_strong_repair_prompted",
    "open_external",
    "open_path",
    "open_path_in_explorer",
    "shutdown",
    "ui_ready",
  ],
  "deps": [
    "dependency_status",
    "get_dependency_progress",
    "pending_component_updates",
    "start_dependency_update",
    "start_full_update",
    "update_dependencies",
  ],
  "download": [
    "active_download_count",
    "cancel_mod_downloads",
    "clear_mod_downloads",
    "downloads_active_count",
    "downloads_cancel",
    "downloads_clear",
    "downloads_pause",
    "downloads_resume",
    "downloads_snapshot",
    "has_active_downloads",
    "mod_download_progress",
    "open_download_dir",
    "pause_mod_downloads",
    "resume_mod_downloads",
    "start_mod_download",
  ],
  "inject_guard": [
    "audit_game_injections",
    "clean_game_injections",
    "clear_all_game_injections",
    "enable_anti_cheat_safe_mode",
    "enable_d3d12_proxy_mode",
    "game_backups",
    "game_clean_audit",
    "game_clean_backup_and_clean",
    "game_clean_backups",
    "game_clean_restore",
    "game_multi_instance_status",
    "game_original_apply_repair",
    "game_original_cancel_repair",
    "game_original_check",
    "game_original_fetch_official",
    "game_original_import_official",
    "game_original_open_dir",
    "game_original_plan_repair",
    "game_original_purge_backup",
    "game_original_status",
    "restore_all_game_injections",
    "restore_anti_cheat_safe_mode",
    "restore_d3d12_proxy_mode",
    "restore_game_injections",
  ],
  "launch": [
    "force_close_game",
    "game_running",
    "hot_reload",
    "launch",
    "launch_failure_status",
    "launch_game",
    "launch_migoto_loader",
    "launch_official_gui",
    "launch_preview",
    "launch_secondary_motion",
    "prepare",
    "prepare_launch",
    "xxmi_running",
  ],
  "logs": [
    "clear_all_logs",
    "clear_launch_log",
    "export_diagnostics",
    "log_frontend_error",
    "open_logs_dir",
    "read_diagnostic_log",
    "read_launch_log",
  ],
  "maintenance": [
    "check_integrity",
    "force_repair",
    "install_vc_runtime",
    "repair_integrity",
    "reset_dependencies_and_redownload",
    "rollback",
    "sbm_data_status",
    "vc_runtime_status",
  ],
  "mods": [
    "apply_selection",
    "delete_mod",
    "get_mod_cover",
    "known_characters",
    "pending_characters",
    "purge_mod",
    "rename_mod",
    "scan",
    "set_mod_character",
    "set_mod_cover",
    "set_mod_group",
    "set_mod_kind",
  ],
  "plugins": [
    "check_component_updates",
    "component_addon_status",
    "dlss5_status",
    "download_reshade",
    "eff_install",
    "eff_status",
    "install_all_new_components",
    "install_dlss5_component",
    "jiggle_efmi_status",
    "open_jiggle_efmi_upstream",
    "open_poser_web_ui",
    "poser_install",
    "poser_log_tail",
    "poser_status",
    "poser_uninstall",
    "secondary_motion_install",
    "secondary_motion_status",
    "secondary_motion_uninstall",
    "set_dlss5_injection",
    "set_eff_enabled",
    "set_poser_enabled",
    "update_component",
  ],
  "risk": [
    "alert_action",
    "announcements_seen",
    "antivirus_apply_exclusions",
    "antivirus_check",
    "antivirus_restore",
    "collect_crash_report",
    "conflict_groups",
    "crash_bundle_status",
    "crash_watch_state",
    "dismiss_injection_notice",
    "file_watchdog_ack",
    "prelaunch_alerts",
    "prelaunch_risks",
    "resolve_mod_conflicts",
    "undo_alert_safe_mode",
  ],
  "settings": [
    "choose_background_image",
    "choose_mod_backup_dir",
    "choose_path",
    "clear_background_image",
    "clear_download_lines",
    "clear_run_logs",
    "get_download_settings",
    "mod_backup_status",
    "open_mod_backup_dir",
    "overlay_call",
    "overlay_panel_state",
    "set_component_addon",
    "set_download_mirror",
    "set_download_settings",
    "set_eff_hotkey",
    "set_hotkey_takeover",
    "set_minimal_injection",
    "set_mod_backup_dir",
    "set_mod_backup_enabled",
    "set_panel_enabled",
    "set_panel_hotkey",
    "set_reshade_disabled",
  ],
  "state": [
    "autodetect_paths",
    "component_versions",
    "debug_info",
    "ensure_initialized",
    "first_run_state",
    "get_app_info",
    "get_config",
    "get_state",
    "pending_update",
    "save_config",
    "ui_api_status",
  ],
  "store": [
    "character_avatar_status",
    "character_gallery",
    "character_sync_now",
    "download_character_avatars",
    "mod_store_categories",
    "mod_store_check_updates",
    "mod_store_detail",
    "mod_store_head_refresh",
    "mod_store_installed_list",
    "mod_store_installed_map",
    "mod_store_list",
    "mod_store_prefetch",
    "mod_store_prepare_images",
    "mod_store_refresh_index",
    "mod_store_task_status",
    "mod_store_thumbnail",
    "mod_store_update_all",
  ],
  "ui_automation": [
    "ui_automation_poll",
    "ui_automation_result",
    "ui_automation_status",
  ],
  "update": [
    "apply_app_update",
    "check_app_update",
    "download_app_update",
    "start_app_update",
  ],
} as const;

/**
 * 每个方法的实际参数与返回（由后端方法的类型注解映射而来）。
 *
 * 只做保守映射：后端写 dict[str, Any] 就是 Record<string, unknown>，
 * 写 Any / 没写注解就是 unknown —— 算不清的地方不编，也不收紧现有调用点。
 */
export interface ApiSignatureMap {
  // ── archive_import ──
  "import_assets_bundle": { args: []; result: Record<string, unknown> };
  "import_deps_bundle": { args: []; result: Record<string, unknown> };
  "import_manual_mods": { args: []; result: Record<string, unknown> };
  "import_mod_archive": { args: [file_name: string, data_b64: string]; result: Record<string, unknown> };
  "import_mod_begin": { args: [file_name: string]; result: Record<string, unknown> };
  "import_mod_chunk": { args: [token: string, data_b64: string]; result: Record<string, unknown> };
  "import_mod_finish": { args: [token: string]; result: Record<string, unknown> };
  // ── core ──
  "config": { args: [value: unknown]; result: undefined };
  "confirm_exit": { args: []; result: Record<string, unknown> };
  "log": { args: []; result: Record<string, unknown> };
  "mark_strong_repair_prompted": { args: []; result: Record<string, unknown> };
  "open_external": { args: [url: string]; result: Record<string, unknown> };
  "open_path": { args: [path: string]; result: Record<string, unknown> };
  "open_path_in_explorer": { args: [target: string, fallback_parent?: boolean]; result: Record<string, unknown> };
  "shutdown": { args: []; result: Record<string, unknown> };
  "ui_ready": { args: []; result: Record<string, unknown> };
  // ── deps ──
  "dependency_status": { args: []; result: Record<string, unknown> };
  "get_dependency_progress": { args: []; result: Record<string, unknown> };
  "pending_component_updates": { args: []; result: Record<string, unknown> };
  "start_dependency_update": { args: [dry_run?: boolean, only_missing?: boolean, include_builtin?: boolean]; result: Record<string, unknown> };
  "start_full_update": { args: [dry_run?: boolean]; result: Record<string, unknown> };
  "update_dependencies": { args: [dry_run?: boolean]; result: Record<string, unknown> };
  // ── download ──
  "active_download_count": { args: []; result: number };
  "cancel_mod_downloads": { args: []; result: Record<string, unknown> };
  "clear_mod_downloads": { args: []; result: Record<string, unknown> };
  "downloads_active_count": { args: []; result: Record<string, unknown> };
  "downloads_cancel": { args: [task_id?: string]; result: Record<string, unknown> };
  "downloads_clear": { args: [task_id?: string]; result: Record<string, unknown> };
  "downloads_pause": { args: [task_id?: string]; result: Record<string, unknown> };
  "downloads_resume": { args: [task_id?: string]; result: Record<string, unknown> };
  "downloads_snapshot": { args: []; result: Record<string, unknown> };
  "has_active_downloads": { args: []; result: boolean };
  "mod_download_progress": { args: []; result: Record<string, unknown> };
  "open_download_dir": { args: []; result: Record<string, unknown> };
  "pause_mod_downloads": { args: []; result: Record<string, unknown> };
  "resume_mod_downloads": { args: []; result: Record<string, unknown> };
  "start_mod_download": { args: [urls: unknown]; result: Record<string, unknown> };
  // ── inject_guard ──
  "audit_game_injections": { args: []; result: Record<string, unknown> };
  "clean_game_injections": { args: []; result: Record<string, unknown> };
  "clear_all_game_injections": { args: []; result: Record<string, unknown> };
  "enable_anti_cheat_safe_mode": { args: []; result: Record<string, unknown> };
  "enable_d3d12_proxy_mode": { args: []; result: Record<string, unknown> };
  "game_backups": { args: []; result: Record<string, unknown> };
  "game_clean_audit": { args: []; result: Record<string, unknown> };
  "game_clean_backup_and_clean": { args: [include_plugin_data?: boolean]; result: Record<string, unknown> };
  "game_clean_backups": { args: []; result: Record<string, unknown> };
  "game_clean_restore": { args: [stamp?: string]; result: Record<string, unknown> };
  "game_multi_instance_status": { args: []; result: Record<string, unknown> };
  "game_original_apply_repair": { args: []; result: Record<string, unknown> };
  "game_original_cancel_repair": { args: []; result: Record<string, unknown> };
  "game_original_check": { args: []; result: Record<string, unknown> };
  "game_original_fetch_official": { args: []; result: Record<string, unknown> };
  "game_original_import_official": { args: [json_path?: string]; result: Record<string, unknown> };
  "game_original_open_dir": { args: []; result: Record<string, unknown> };
  "game_original_plan_repair": { args: []; result: Record<string, unknown> };
  "game_original_purge_backup": { args: []; result: Record<string, unknown> };
  "game_original_status": { args: []; result: Record<string, unknown> };
  "restore_all_game_injections": { args: []; result: Record<string, unknown> };
  "restore_anti_cheat_safe_mode": { args: []; result: Record<string, unknown> };
  "restore_d3d12_proxy_mode": { args: []; result: Record<string, unknown> };
  "restore_game_injections": { args: []; result: Record<string, unknown> };
  // ── launch ──
  "force_close_game": { args: []; result: Record<string, unknown> };
  "game_running": { args: []; result: Record<string, unknown> };
  "hot_reload": { args: []; result: Record<string, unknown> };
  "launch": { args: [start_game?: boolean]; result: Record<string, unknown> };
  "launch_failure_status": { args: []; result: Record<string, unknown> };
  "launch_game": { args: []; result: Record<string, unknown> };
  "launch_migoto_loader": { args: []; result: Record<string, unknown> };
  "launch_official_gui": { args: []; result: Record<string, unknown> };
  "launch_preview": { args: [start_game?: boolean]; result: Record<string, unknown> };
  "launch_secondary_motion": { args: []; result: Record<string, unknown> };
  "prepare": { args: [active_ids?: string[] | undefined]; result: Record<string, unknown> };
  "prepare_launch": { args: []; result: Record<string, unknown> };
  "xxmi_running": { args: []; result: Record<string, unknown> };
  // ── logs ──
  "clear_all_logs": { args: []; result: Record<string, unknown> };
  "clear_launch_log": { args: []; result: Record<string, unknown> };
  "export_diagnostics": { args: []; result: Record<string, unknown> };
  "log_frontend_error": { args: [message: string]; result: Record<string, unknown> };
  "open_logs_dir": { args: []; result: Record<string, unknown> };
  "read_diagnostic_log": { args: [tail?: number]; result: Record<string, unknown> };
  "read_launch_log": { args: [tail?: number]; result: Record<string, unknown> };
  // ── maintenance ──
  "check_integrity": { args: []; result: Record<string, unknown> };
  "force_repair": { args: []; result: Record<string, unknown> };
  "install_vc_runtime": { args: []; result: Record<string, unknown> };
  "repair_integrity": { args: []; result: Record<string, unknown> };
  "reset_dependencies_and_redownload": { args: [restore_first?: boolean, keep_game_backup?: boolean]; result: Record<string, unknown> };
  "rollback": { args: []; result: Record<string, unknown> };
  "sbm_data_status": { args: []; result: Record<string, unknown> };
  "vc_runtime_status": { args: []; result: Record<string, unknown> };
  // ── mods ──
  "apply_selection": { args: []; result: Record<string, unknown> };
  "delete_mod": { args: [mod_id: string]; result: Record<string, unknown> };
  "get_mod_cover": { args: [mod_id: string]; result: Record<string, unknown> };
  "known_characters": { args: []; result: string[] };
  "pending_characters": { args: []; result: Record<string, unknown> };
  "purge_mod": { args: [mod_id: string, confirm?: string]; result: Record<string, unknown> };
  "rename_mod": { args: [mod_id: string, new_name: string]; result: Record<string, unknown> };
  "scan": { args: []; result: Record<string, unknown> };
  "set_mod_character": { args: [mod_id: string, character: string]; result: Record<string, unknown> };
  "set_mod_cover": { args: [mod_id: string, picked_path?: string]; result: Record<string, unknown> };
  "set_mod_group": { args: [mod_id: string, group: string]; result: Record<string, unknown> };
  "set_mod_kind": { args: [mod_id: string, kind: string]; result: Record<string, unknown> };
  // ── plugins ──
  "check_component_updates": { args: []; result: Record<string, unknown> };
  "component_addon_status": { args: []; result: Record<string, unknown> };
  "dlss5_status": { args: []; result: Record<string, unknown> };
  "download_reshade": { args: [version?: string]; result: Record<string, unknown> };
  "eff_install": { args: []; result: Record<string, unknown> };
  "eff_status": { args: []; result: Record<string, unknown> };
  "install_all_new_components": { args: []; result: Record<string, unknown>[] };
  "install_dlss5_component": { args: [key: string, force?: boolean]; result: Record<string, unknown> };
  "jiggle_efmi_status": { args: []; result: Record<string, unknown> };
  "open_jiggle_efmi_upstream": { args: []; result: Record<string, unknown> };
  "open_poser_web_ui": { args: []; result: Record<string, unknown> };
  "poser_install": { args: []; result: Record<string, unknown> };
  "poser_log_tail": { args: [lines?: number]; result: Record<string, unknown> };
  "poser_status": { args: []; result: Record<string, unknown> };
  "poser_uninstall": { args: []; result: Record<string, unknown> };
  "secondary_motion_install": { args: []; result: Record<string, unknown> };
  "secondary_motion_status": { args: []; result: Record<string, unknown> };
  "secondary_motion_uninstall": { args: []; result: Record<string, unknown> };
  "set_dlss5_injection": { args: [enabled?: boolean]; result: Record<string, unknown> };
  "set_eff_enabled": { args: [enabled?: boolean]; result: Record<string, unknown> };
  "set_poser_enabled": { args: [enabled?: boolean]; result: Record<string, unknown> };
  "update_component": { args: [name: string, url?: string]; result: Record<string, unknown> };
  // ── risk ──
  "alert_action": { args: [alert_id?: string, action?: string]; result: Record<string, unknown> };
  "announcements_seen": { args: [ids?: string[] | undefined]; result: Record<string, unknown> };
  "antivirus_apply_exclusions": { args: []; result: Record<string, unknown> };
  "antivirus_check": { args: []; result: Record<string, unknown> };
  "antivirus_restore": { args: [path: string]; result: Record<string, unknown> };
  "collect_crash_report": { args: []; result: Record<string, unknown> };
  "conflict_groups": { args: []; result: Record<string, unknown> };
  "crash_bundle_status": { args: []; result: Record<string, unknown> };
  "crash_watch_state": { args: []; result: Record<string, unknown> };
  "dismiss_injection_notice": { args: [key?: string]; result: Record<string, unknown> };
  "file_watchdog_ack": { args: [keys?: string[] | undefined]; result: Record<string, unknown> };
  "prelaunch_alerts": { args: []; result: Record<string, unknown> };
  "prelaunch_risks": { args: []; result: Record<string, unknown> };
  "resolve_mod_conflicts": { args: [keep?: string[] | undefined]; result: Record<string, unknown> };
  "undo_alert_safe_mode": { args: []; result: Record<string, unknown> };
  // ── settings ──
  "choose_background_image": { args: []; result: Record<string, unknown> };
  "choose_mod_backup_dir": { args: []; result: Record<string, unknown> };
  "choose_path": { args: [directory?: boolean, title?: string, file_types?: unknown[], initial_dir?: string]; result: Record<string, unknown> };
  "clear_background_image": { args: []; result: Record<string, unknown> };
  "clear_download_lines": { args: []; result: Record<string, unknown> };
  "clear_run_logs": { args: []; result: Record<string, unknown> };
  "get_download_settings": { args: []; result: Record<string, unknown> };
  "mod_backup_status": { args: []; result: Record<string, unknown> };
  "open_mod_backup_dir": { args: []; result: Record<string, unknown> };
  "overlay_call": { args: [method?: string, ...args?: unknown[]]; result: unknown };
  "overlay_panel_state": { args: []; result: Record<string, unknown> };
  "set_component_addon": { args: [component: string, enabled: boolean]; result: Record<string, unknown> };
  "set_download_mirror": { args: [name?: string]; result: Record<string, unknown> };
  "set_download_settings": { args: [policy?: string, line_mode?: string, mirror?: string | undefined]; result: Record<string, unknown> };
  "set_eff_hotkey": { args: [hotkey?: string]; result: Record<string, unknown> };
  "set_hotkey_takeover": { args: [enabled: boolean]; result: Record<string, unknown> };
  "set_minimal_injection": { args: [enabled?: boolean]; result: Record<string, unknown> };
  "set_mod_backup_dir": { args: [value?: string]; result: Record<string, unknown> };
  "set_mod_backup_enabled": { args: [enabled?: boolean]; result: Record<string, unknown> };
  "set_panel_enabled": { args: [enabled?: boolean]; result: Record<string, unknown> };
  "set_panel_hotkey": { args: [hotkey?: string]; result: Record<string, unknown> };
  "set_reshade_disabled": { args: [enabled?: boolean]; result: Record<string, unknown> };
  // ── state ──
  "autodetect_paths": { args: []; result: Record<string, unknown> };
  "component_versions": { args: []; result: Record<string, unknown> };
  "debug_info": { args: []; result: Record<string, unknown> };
  "ensure_initialized": { args: []; result: Record<string, unknown> };
  "first_run_state": { args: []; result: Record<string, unknown> };
  "get_app_info": { args: []; result: Record<string, unknown> };
  "get_config": { args: []; result: Record<string, unknown> };
  "get_state": { args: []; result: Record<string, unknown> };
  "pending_update": { args: []; result: Record<string, unknown> };
  "save_config": { args: [data: Record<string, unknown>]; result: Record<string, unknown> };
  "ui_api_status": { args: []; result: Record<string, unknown> };
  // ── store ──
  "character_avatar_status": { args: []; result: Record<string, unknown> };
  "character_gallery": { args: []; result: Record<string, unknown> };
  "character_sync_now": { args: []; result: Record<string, unknown> };
  "download_character_avatars": { args: []; result: Record<string, unknown> };
  "mod_store_categories": { args: [force?: boolean]; result: Record<string, unknown> };
  "mod_store_check_updates": { args: []; result: Record<string, unknown> };
  "mod_store_detail": { args: [mod_id?: unknown]; result: Record<string, unknown> };
  "mod_store_head_refresh": { args: [nsfw?: string]; result: Record<string, unknown> };
  "mod_store_installed_list": { args: []; result: Record<string, unknown>[] };
  "mod_store_installed_map": { args: []; result: Record<string, unknown> };
  "mod_store_list": { args: [options?: unknown]; result: Record<string, unknown> };
  "mod_store_prefetch": { args: []; result: Record<string, unknown> };
  "mod_store_prepare_images": { args: [urls?: unknown]; result: Record<string, unknown> };
  "mod_store_refresh_index": { args: []; result: Record<string, unknown> };
  "mod_store_task_status": { args: []; result: Record<string, unknown> };
  "mod_store_thumbnail": { args: [url?: string, width?: unknown]; result: Record<string, unknown> };
  "mod_store_update_all": { args: [ids?: unknown]; result: Record<string, unknown> };
  // ── ui_automation ──
  "ui_automation_poll": { args: []; result: Record<string, unknown> };
  "ui_automation_result": { args: [command_id: string, payload: string]; result: Record<string, unknown> };
  "ui_automation_status": { args: []; result: Record<string, unknown> };
  // ── update ──
  "apply_app_update": { args: []; result: Record<string, unknown> };
  "check_app_update": { args: [use_cache?: boolean]; result: Record<string, unknown> };
  "download_app_update": { args: []; result: Record<string, unknown> };
  "start_app_update": { args: []; result: Record<string, unknown> };
}

/** 方法 K 的参数表（call() 的实参按它检查）。 */
export type ApiArgs<K extends ApiMethod> = ApiSignatureMap[K]["args"];

/** 方法 K 的返回（call() 的返回值按它推断）。 */
export type ApiResult<K extends ApiMethod> = ApiSignatureMap[K]["result"];
