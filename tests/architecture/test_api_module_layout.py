# SPDX-License-Identifier: AGPL-3.0-only
"""前端接口层（api/ + usecases/session/）的结构守护（2026-12-09，卡 #23）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **文件 ↔ 分层表** —— 一个文件一个模块：api/mixins/ 的 16 个 mixin、
   usecases/session/ 的领域模块，多一个少一个都要报；
2. **单文件 ≤ 700 行**，且 mixin 里的**判断总数不许长回去**（验收看的是"还剩多少判断"，
   不是文件数）；
3. **领域不摸 OS、不反向依赖** —— usecases/session 里没有 os / subprocess / winreg /
   urllib / shutil / pathlib / socket，也不许 import adapters、api 或任何门面；
4. **端口由领域定、接口层实现** —— ports.py 声明的每个方法都由 adapters/session_ports.py
   实现，组合根（api/__init__.py）真的注入了；
5. **适配器零判断** —— 只转发，不许出现 if / for / while / BoolOp；
6. **js_api 表面快照** —— 公开方法名一个都不许增删改（前端按名字调）。

只看**真实文件与 AST**，不看结构树；结构树那边由主控在整合阶段统一做。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from endfieldmodcontroller import api as api_package
from endfieldmodcontroller.adapters import session_ports as adapters_module
from endfieldmodcontroller.usecases.session import ports as ports_module

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
MIXINS = PKG / "api" / "mixins"
SESSION = PKG / "usecases" / "session"
ADAPTER = PKG / "adapters" / "session_ports.py"

#: 接口层：16 个 mixin，一个文件一个领域（与 js_api 的方法分组一一对应）。
MIXIN_MODULES = {
    "archive_import", "core", "deps", "download", "download_prefetch", "inject_guard", "launch", "logs",
    "maintenance", "mods", "plugins", "risk", "settings", "state", "store",
    "ui_automation", "update",
}
#: 领域层：会话（状态 / 设置保存 / 组件开关 / 任务调度 / 导入会话 / 启动预检 / 诊断界面）。
SESSION_MODULES = {
    "ports", "state", "settings", "components", "tasks", "imports",
    "index_tasks", "modlib", "preflight", "diagnostics_ui",
}

MAX_LINES = 700
#: 本卡还没瘦身到的 mixin（第 2/3/4 批）：文件数上限先不套在它们身上。
#: ⚠️ 这不是永久豁免 —— 下一条测试断言"名单里的文件确实还超限"，
#: 一旦某个文件降到 700 行以内就必须把它从名单里删掉。
#: 本卡已把 16 个 mixin 全部纳入 700 行上限，白名单清零。
#: 以后再长回去就必须继续拆 —— 不许把文件加回这张表（那条测试会拦）。
PENDING_SLIMMING: dict[str, str] = {}
#: 单文件都 ≤700 还不够：判断总数也要钉住（否则换个文件堆回去）。
MAX_DECISION_NODES = 1250
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib", "shutil", "pathlib", "socket", "ctypes"}
DECISION_NODES = (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp, ast.IfExp)


def _py_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*.py") if p.name != "__init__.py")


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _decisions(tree: ast.Module) -> int:
    return sum(1 for node in ast.walk(tree) if isinstance(node, DECISION_NODES))


# ─────────────── ① 文件 ↔ 分层表 + 规模 ───────────────


def test_every_file_is_a_module():
    mixins = {p.stem for p in _py_files(MIXINS)}
    assert mixins == MIXIN_MODULES, (
        "api/mixins 的文件与分层表对不上：多出 %s，缺少 %s"
        % (mixins - MIXIN_MODULES, MIXIN_MODULES - mixins))
    session = {p.stem for p in _py_files(SESSION)}
    assert session == SESSION_MODULES, (
        "usecases/session 的文件与分层表对不上：多出 %s，缺少 %s"
        % (session - SESSION_MODULES, SESSION_MODULES - session))


def _line_count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in [*_py_files(MIXINS), *_py_files(SESSION), ADAPTER, PKG / "api" / "__init__.py"]:
        if path.stem in PENDING_SLIMMING:
            continue
        lines = _line_count(path)
        if lines > MAX_LINES:
            too_big[path.name] = lines
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)


def test_pending_slimming_list_does_not_become_permanent():
    """白名单只能是"还没做"，不能变成永久豁免：瘦下来的必须从名单里删掉。"""
    already_ok = {name: _line_count(MIXINS / (name + ".py"))
                  for name in PENDING_SLIMMING
                  if _line_count(MIXINS / (name + ".py")) <= MAX_LINES}
    assert not already_ok, (
        "这些 mixin 已经降到 %d 行以内，应当从 PENDING_SLIMMING 里删掉：%s"
        % (MAX_LINES, already_ok))


def test_mixins_do_not_grow_more_judgement():
    """接口层只做适配：判断放在用例层。总数钉住，往后只能减不能加。"""
    per_file = {p.stem: _decisions(_tree(p)) for p in _py_files(MIXINS)}
    total = sum(per_file.values())
    assert total <= MAX_DECISION_NODES, (
        "mixin 里的判断从 %d 条长到了 %d 条（该下沉到 usecases/session）：%s"
        % (MAX_DECISION_NODES, total, dict(sorted(per_file.items(), key=lambda kv: -kv[1]))))


# ─────────────── ② 红线：领域不摸 OS、不反向依赖 ───────────────


def test_session_layer_does_not_touch_os():
    offenders = []
    for path in _py_files(SESSION):
        found = set()
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.Import):
                found.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                found.add(node.module.split(".")[0])
        bad = found & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, "用例层出现 OS 依赖（应当由端口/接口层提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连读/写/建目录/列目录/搬运 = 第二份实现（改一处漏一处）。

    判据抽在 _fs_guard.py（#65 各域共用同一条；各域再各写一份 AST 扫描就会漂移）。
    """
    assert_no_direct_fs_calls(SESSION, "界面会话")


def test_session_layer_does_not_import_the_interface_side():
    """领域层只许认识自己的兄弟、ports 与纯数据文案包；不许摸 adapters / api / 任何门面。"""
    offenders = []
    for path in _py_files(SESSION):
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.ImportFrom):
                if node.level >= 2:
                    module = (node.module or "").split(".")[0]
                    if module == "messages":   # 纯数据文案包（零 import），任何层都可以取用
                        continue
                    offenders.append("%s -> level %d %s" % (path.name, node.level, node.module or ""))
                elif node.level == 0 and (node.module or "").startswith("endfieldmodcontroller"):
                    offenders.append("%s -> %s" % (path.name, node.module))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("endfieldmodcontroller"):
                        offenders.append("%s -> %s" % (path.name, alias.name))
    assert not offenders, "领域层反向依赖了接口层/门面：\n  " + "\n  ".join(offenders)


def test_adapters_only_forward_from_interface_side():
    """适配器只许往门面转发；不许 import 用例层（ports 除外）与 api。"""
    offenders = []
    for node in ast.walk(_tree(ADAPTER)):
        if isinstance(node, ast.ImportFrom) and node.level >= 2:
            module = (node.module or "").split(".")[0]
            if module in {"usecases", "api"}:
                offenders.append("adapters/session_ports.py -> %s" % node.module)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and (node.module or "").startswith("endfieldmodcontroller"):
            offenders.append("adapters/session_ports.py -> %s" % node.module)
    assert not offenders, "适配器反向依赖：\n  " + "\n  ".join(offenders)


def test_adapters_hold_no_business_rules():
    """适配器方法体里不许有判断（AST 级：if / for / while / try / BoolOp 全算）。"""
    tree = _tree(ADAPTER)
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for inner in ast.walk(node):
                if isinstance(inner, DECISION_NODES):
                    offenders.append("%s:%d %s" % (node.name, getattr(inner, "lineno", 0), type(inner).__name__))
    assert not offenders, "适配器里出现了判断（应搬进 usecases/session）：%s" % sorted(set(offenders))


# ─────────────── ③ 端口实现与组合根注入 ───────────────


def _protocol_classes() -> dict[str, type]:
    return {name: value for name, value in vars(ports_module).items()
            if isinstance(value, type) and getattr(value, "_is_protocol", False)}


def _methods(cls: type) -> set[str]:
    return {name for name, value in vars(cls).items()
            if not name.startswith("_") and callable(value)}


def test_every_port_method_is_implemented():
    missing: list[str] = []
    checked = 0
    for name, protocol in _protocol_classes().items():
        wanted = _methods(protocol)
        if not wanted:
            continue
        adapter = getattr(adapters_module, "%sAdapter" % name, None)
        assert adapter is not None, "没有 %sAdapter 实现 %s 端口" % (name, name)
        missing.extend("%s.%s" % (name, item) for item in sorted(wanted - _methods(adapter)))
        checked += 1
    assert checked >= 3, "端口识别得太少（%d 个）" % checked
    assert not missing, "端口方法没实现（运行时 AttributeError）：\n  " + "\n  ".join(missing)


def test_composition_root_injects_a_full_port_set():
    ports = adapters_module.build_session_ports(object())
    for name, protocol in _protocol_classes().items():
        wanted = _methods(protocol)
        if not wanted:
            continue
        actual = getattr(ports, name.lower(), None)
        assert actual is not None, "注入的端口集里没有 %s" % name.lower()
        missing = sorted(item for item in wanted if not hasattr(actual, item))
        assert not missing, "注入的端口缺方法：%s.%s" % (name.lower(), missing)


def test_composition_root_wires_the_ports():
    """组合根是**唯一**造端口的地方，mixin 只写 self.session_ports。"""
    source = (PKG / "api" / "__init__.py").read_text(encoding="utf-8")
    assert "build_session_ports" in source, "组合根没有注入会话端口"
    assert "session_ports" in source, "组合根没有暴露 self.session_ports"
    stray = [p.name for p in _py_files(MIXINS)
             if "build_session_ports" in p.read_text(encoding="utf-8")]
    assert not stray, "这些 mixin 自己造端口了（应当走组合根）：%s" % stray


# ─────────────── ④ js_api 表面快照 ───────────────

#: 拆包前钉下的公开方法名（前端按名字调用，一个都不许增删改）。
PUBLIC_METHODS = {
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
    "set_hotkey_takeover",
    "set_minimal_injection",
    "set_mod_backup_dir",
    "set_mod_backup_enabled",
    "set_panel_hotkey",
    "set_mod_character",
    "set_mod_cover",
    "set_mod_group",
    "set_eff_hotkey",
    "set_mod_kind",
    "set_panel_enabled",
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
    "overlay_call",
    "overlay_panel_state",
    "update_component",
    "update_dependencies",
    "vc_runtime_status",
    "xxmi_running",
}


def test_public_api_surface_is_unchanged():
    actual = {name for name in dir(api_package.EndfieldModControllerApi)
              if not name.startswith("_") and callable(getattr(api_package.EndfieldModControllerApi, name))}
    missing = sorted(PUBLIC_METHODS - actual)
    added = sorted(actual - PUBLIC_METHODS)
    assert not missing, "js_api 少了这些方法（前端会直接报 xx is not a function）：%s" % missing
    assert not added, "js_api 多了这些方法（前端不该被悄悄加接口；要加先在这里登记）：%s" % added


def test_backend_facades_stay_reachable_from_the_package():
    """api.launcher / api.core … 这些模块对象仍从包上导出：外部按 api.<门面>.xxx 用。"""
    for name in ("launcher", "core", "activation", "diagnostics", "modstore", "selfupdate"):
        assert hasattr(api_package, name), "api 包不再导出 %s（外部按 api.%s.xxx 用）" % (name, name)
