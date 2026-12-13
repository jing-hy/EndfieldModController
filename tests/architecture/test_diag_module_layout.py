# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃监控与诊断（diag/ + usecases/diag/）拆完后的**结构守护**（2026-12-09，卡 #24）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `diagnostics.py` 3707 行 / 118 个顶层定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/diag/` 里没有 os / subprocess / winreg / urllib；
3. **领域不认识别的域** —— 崩溃 / ReShade / 设备 / 运行库 / 启动器这些**一律走 Observe 端口**；
4. **依赖单向** —— 接口层（`diag/`）不 import usecases / adapters / 门面；两个包在
   **模块级**都不成环；
5. **端口与组合根** —— `ports.py` 声明的每个方法都由 `adapters/diag_ports.py` 实现，
   门面里每个碰领域的 wrapper 都真的注入了 `build_ports()`；
6. **编排唯一** —— 打包（zip）只在接口层一处、摘要顺序只在一个模块一处。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from endfieldmodcontroller import diagnostics
from endfieldmodcontroller.adapters import diag_ports as adapters_module
from endfieldmodcontroller.diag import archive as diag_archive
from endfieldmodcontroller.diag import constants as diag_constants
from endfieldmodcontroller.usecases.diag import exit_codes as uc_exit_codes
from endfieldmodcontroller.usecases.diag import ports as ports_module
from endfieldmodcontroller.usecases.diag import state as uc_state

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
DIAG = PKG / "diag"
UC = PKG / "usecases" / "diag"

#: 接口层文件（怎么动手）
DIAG_MODULES = {
    "archive", "candidates", "constants", "file_facts", "log_files", "paths", "procs",
    "reveal", "shell",
}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {
    "bundle", "bundle_collect", "bundle_summary", "clocks", "collect", "conflicts", "efmi",
    "environment", "events", "exit_codes", "graphics", "inventory", "logs", "monitor",
    "ports", "postmortem", "reveal", "snapshot", "state", "summary_addon", "summary_dirs",
    "summary_dlss5", "summary_inject", "summary_xxmi", "xxmi_config",
}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 领域层**不许认识**的其它域 / 门面（一律经 Observe 端口）。
CROSS_DOMAIN = {
    "crashwatch", "deviceinfo", "edition", "fsutil", "game_original", "injecttrace",
    "initialize", "kernel_instability", "launcher", "nr_autostart", "pedeps", "poser",
    "reshade_integration", "runtime_assets", "secondary_motion",
}
#: 用例层唯一允许 import 的接口层模块（纯数据，与 `crash.constants` 同一约定）。
UC_ALLOWED_DIAG = {"diag.constants"}

#: 外部（26 个文件 / 7 个测试）按名字取用的契约 —— 少一个就是运行时 AttributeError。
EXTERNAL_CONTRACT = {
    "_STILL_ACTIVE", "_after_game_exit", "_capture_postmortem", "_capture_tail",
    "_find_process_ids", "_game_injection_summary", "_gone_reason", "_injection_trace_summary",
    "_looks_like_our_game", "_monitor_process", "_new_capture_manifest",
    "_ngx_consumer_summary", "_normalize_open_target", "_nr_frames_summary",
    "_pe_deps_summary", "_reveal_target", "_xxmi_summary", "auto_clear_logs", "begin_launch",
    "capture_manifest_text", "clear_logs", "collect_environment_report",
    "create_diagnostic_bundle", "describe_exit_code", "efmi_log_candidates", "efmi_probe_paths",
    "game_dir_inventory_text", "graphics_stack_report", "log_efmi_state", "log_event",
    "log_exception", "log_runtime_snapshot", "mod_conflict_state", "mod_conflict_state_path",
    "open_path", "player_log_candidates", "read_diagnostic_log", "record_mod_conflicts",
    "reshade_log_candidates", "sanitized_xxmi_config", "start_process_monitor",
    "wer_report_paths",
}
#: **故意不在门面上的 5 个：全都是"可变运行期状态"。**
#: 它们已迁到用例层（§usecases/diag/state.py§）或接口层（§diag/procs.py§）；
#: 门面只剩转发，再留一份就是**改了没人看**的假绿 —— 要用请调那边的函数，
#: 例如 §state.mark_game_started(…)§ / §procs.command_line_error()§。
RETIRED_NAMES = {"_ENV_REPORT_CACHE", "_KERNEL32", "_LAST_COMMAND_LINE_ERROR",
                 "_LAST_GAME_START", "_MONITOR_THREAD"}


def _py_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*.py") if p.name != "__init__.py")


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _abs_imports(tree: ast.Module) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found


def _relative_froms(tree: ast.Module) -> list[tuple[int, str, list[str]]]:
    """`(level, module, names)`：`from ...diag.constants import X` ⇒ (3, "diag.constants", ["X"])。"""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            out.append((node.level, node.module or "", [alias.name for alias in node.names]))
    return out


def _sibling_imports(tree: ast.Module) -> set[str]:
    """同包兄弟（`from . import x`）。"""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
            found.update(alias.name for alias in node.names)
    return found


def _module_level_siblings(tree: ast.Module) -> set[str]:
    """**只在模块级**出现的同包 import。

    判断 import 环只看这一层 —— 函数内的延迟 import 不改变 Python 的导入顺序，
    把它算进来只会制造假环（本包 `postmortem → bundle` 就是这种"退出后取证 → 打包"）。
    """
    found: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            if node.module:
                found.add(node.module.split(".")[0])
            for alias in node.names:
                found.add(alias.name)
    return found


def _cycles(graph: dict[str, set[str]]) -> list[str]:
    cycles: list[str] = []

    def walk(node: str, path: list[str], seen: set[str]) -> None:
        for nxt in graph.get(node, ()):
            if nxt in path:
                cycles.append(" -> ".join(path[path.index(nxt):] + [nxt]))
                continue
            if nxt in seen or nxt not in graph:
                continue
            seen.add(nxt)
            walk(nxt, path + [nxt], seen)

    for name in graph:
        walk(name, [name], {name})
    return sorted(set(cycles))


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    assert {p.stem for p in _py_files(DIAG)} == DIAG_MODULES, (
        "diag/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(DIAG)} - DIAG_MODULES,
           DIAG_MODULES - {p.stem for p in _py_files(DIAG)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/diag/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(UC)} - UC_MODULES,
           UC_MODULES - {p.stem for p in _py_files(UC)}))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(DIAG)) + list(_py_files(UC)):
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > MAX_LINES:
            too_big[path.name] = lines
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)


def test_facade_is_only_a_thin_shell():
    """门面只留 re-export 与注入：**不能**再把实现搬回来。"""
    # 拆包前 3707 行；现在只留 re-export 与端口注入（约 450 行，其中一半是既有名的别名）。
    # 再多就说明有实现被搬回门面了（每加一行都要问：这判断/动作该住哪一层）。
    lines = len((PKG / "diagnostics.py").read_text(encoding="utf-8").splitlines())
    assert lines <= 480, "门面又变厚了（%d 行）：实现应当住在 diag/ 与 usecases/diag/" % lines


# ─────────────── ② 红线：领域不摸 OS、不认识别的域 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        bad = _abs_imports(_tree(path)) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_import_other_domains():
    """跨域事实**只走 Observe 端口** —— 连延迟 import 也不许（绕环 = 没分层）。"""
    offenders = []
    for path in _py_files(UC):
        tree = _tree(path)
        bad = _abs_imports(tree) & CROSS_DOMAIN
        for _level, module, names in _relative_froms(tree):
            if module and module.split(".")[0] in CROSS_DOMAIN:
                bad.add(module)
            hit = set(names) & CROSS_DOMAIN
            if hit:
                bad.add("/".join(sorted(hit)))
        if bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad)))
    assert not offenders, (
        "用例层直接 import 了别的域（应改走 Observe 端口）：\n  " + "\n  ".join(offenders))


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连读/写/建目录/列目录/搬运 = 第二份实现（改一处漏一处）。

    判据抽在 _fs_guard.py（#65 各域共用同一条；各域再各写一份 AST 扫描就会漂移）。
    """
    assert_no_direct_fs_calls(UC, "崩溃监控与诊断")


def test_usecases_only_touch_diag_constants():
    """用例层只许认识 `diag.constants`（纯数据），其余接口层实现一律走端口。"""
    offenders = []
    for path in _py_files(UC):
        for _level, module, _names in _relative_froms(_tree(path)):
            if not module:
                continue          # `from . import x` = 本包兄弟，不算接口层
            root = module.split(".")[0]
            if root in {"usecases", "adapters"}:
                offenders.append("%s -> %s" % (path.name, module))
                continue
            if root != "diag":
                continue
            if module in UC_ALLOWED_DIAG:
                continue
            offenders.append("%s -> %s" % (path.name, module))
    assert not offenders, "用例层 import 了接口层实现（应改走端口）：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_adapters_or_facade():
    offenders = []
    for path in _py_files(DIAG):
        tree = _tree(path)
        bad = {module for _level, module, _names in _relative_froms(tree)
               if module.split(".")[0] in {"usecases", "adapters"}}
        if "diagnostics" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["diagnostics"]))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def test_packages_are_acyclic():
    """两个包在**模块级**都不成环。"""
    for directory, label in ((DIAG, "diag/"), (UC, "usecases/diag/")):
        graph = {p.stem: _module_level_siblings(_tree(p)) for p in _py_files(directory)}
        cycles = _cycles(graph)
        assert not cycles, "%s 里出现了循环依赖：\n  %s" % (label, "\n  ".join(cycles))


# ─────────────── ③ 端口实现与组合根 ───────────────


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
    assert checked >= 6, "端口识别得太少（%d 个）" % checked
    assert not missing, "端口方法没实现（运行时 AttributeError）：\n  " + "\n  ".join(missing)


def test_composition_root_injects_a_full_port_set():
    ports = adapters_module.build_ports()
    for name, protocol in _protocol_classes().items():
        wanted = _methods(protocol)
        if not wanted:
            continue
        actual = getattr(ports, name.lower(), None)
        assert actual is not None, "注入的端口集里没有 %s" % name.lower()
        missing = sorted(item for item in wanted if not hasattr(actual, item))
        assert not missing, "注入的端口缺方法：%s.%s" % (name.lower(), missing)


def _domain_entries() -> set[str]:
    """用例层里"第一个参数是 ports"的函数 = 编排 / 判断入口。"""
    found: set[str] = set()
    for path in _py_files(UC):
        for node in _tree(path).body:
            if isinstance(node, ast.FunctionDef) and node.args.args:
                if node.args.args[0].arg == "ports":
                    found.add(node.name)
    return found


def test_every_facade_wrapper_injects_ports():
    """门面里凡是调用领域入口的 wrapper，**必须**真的注入端口（否则顺序与判断会被绕过）。"""
    source = (PKG / "diagnostics.py").read_text(encoding="utf-8")
    entries = _domain_entries()
    offenders = []
    covered = 0
    for node in ast.parse(source).body:
        if not isinstance(node, ast.FunctionDef):
            continue
        segment = ast.get_source_segment(source, node) or ""
        touched = {name for name in entries if ("." + name + "(") in segment}
        if not touched:
            continue
        covered += 1
        if "_build_ports()" not in segment:
            offenders.append(node.name)
    assert covered >= 25, "门面里接到的领域入口太少（%d 个）—— 判据可能被搬回去了" % covered
    assert not offenders, "这些 wrapper 没注入端口：%s" % offenders


def test_adapters_hold_no_business_rules():
    """适配器只转发：方法体里不许出现领域层的判定 / 编排函数名。"""
    tree = _tree(PKG / "adapters" / "diag_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    banned = {"is_normal_exit_reason", "describe_reason", "capture_postmortem",
              "create_diagnostic_bundle", "build_summary", "monitor_process",
              "game_injection_summary", "log_efmi_state", "capture_tail"}
    assert not (names & banned), "适配器里出现了业务判断/编排：%s" % sorted(names & banned)


#: 例外（2026-12-13）：启动适配器经 `adapters/config_ports` 拿一组**配置端口**，
#: 让"本次生效的 EFMI 是谁"这条判据只有一份（在 `usecases/config/staging.py`）。
#: 它 import 的是端口实现的构造器，不是用例逻辑。理由与位置见
#: `test_arch_layering._USECASE_PORT_IMPORTS_ALLOWED`。
_USECASE_PORT_IMPORTS_ALLOWED = {"adapters/launch_ports.py"}


def test_adapter_does_not_reach_into_usecases():
    """组合根只实现端口，**不许 import 用例层**（Protocol 是结构化的，不需要认识它）。"""
    offenders = [p.relative_to(PKG).as_posix() for p in _py_files(PKG / "adapters")
                 if any(module.split(".")[0] == "usecases"
                        for _level, module, _names in _relative_froms(_tree(p)))
                 and p.relative_to(PKG).as_posix() not in _USECASE_PORT_IMPORTS_ALLOWED]
    assert not offenders, "适配器 import 了用例层：\n  " + "\n  ".join(offenders)


# ─────────────── ④ 编排唯一 ───────────────


def test_zip_is_opened_only_in_the_interface_layer():
    """`zipfile` 只许出现在接口层归档模块（编排层只说"放什么"，不说"怎么写 zip"）。"""
    offenders = []
    for path in _py_files(UC):
        if "zipfile" in _abs_imports(_tree(path)):
            offenders.append(path.name)
    assert not offenders, "用例层直接用了 zipfile（应走 Archives 端口）：%s" % offenders
    assert "zipfile" in (PKG / "diag" / "archive.py").read_text(encoding="utf-8")


def test_summary_order_lives_in_one_place():
    """summary 的段落顺序只写一处（`bundle_summary` 里那串 summary.extend 调用）。"""
    callers = [path.name for path in _py_files(UC)
               if "summary.extend(" in path.read_text(encoding="utf-8")]
    assert callers == ["bundle_summary.py"], "summary 段序被写到了多处：%s" % callers


def test_diagnostic_bundle_orchestration_is_unique():
    """诊断包只有一个编排入口（别的模块不许自己再拼一遍包）。"""
    definers = [path.name for path in _py_files(UC)
                for node in _tree(path).body
                if isinstance(node, ast.FunctionDef) and node.name == "create_diagnostic_bundle"]
    assert definers == ["bundle.py"], "诊断包编排不唯一：%s" % definers


# ─────────────── ⑤ 门面契约 ───────────────


def test_facade_keeps_the_external_contract():
    """26 个文件 + 7 个测试按名字取用的那一批，一个都不许少。"""
    present = set(dir(diagnostics))
    missing = sorted(EXTERNAL_CONTRACT - present)
    assert not missing, "门面丢了这些既有名字（运行时 AttributeError）：%s" % missing
    assert not (RETIRED_NAMES & present), "这些名字已迁走，不该又在门面上出现：%s" % (
        RETIRED_NAMES & present)


def test_facade_exports_are_declared_and_present():
    missing = [name for name in diagnostics.__all__ if not hasattr(diagnostics, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing
    assert set(diagnostics.__all__) == EXPECTED_EXPORTS, (
        "门面导出集合变了（有意收缩/新增就同步本快照）：多出 %s，缺少 %s"
        % (set(diagnostics.__all__) - EXPECTED_EXPORTS,
           EXPECTED_EXPORTS - set(diagnostics.__all__)))


def test_facade_reexports_the_same_objects():
    """纯函数与运行期状态是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert diagnostics._STILL_ACTIVE == diag_constants.STILL_ACTIVE
    assert diagnostics._SESSION_ID == diag_constants.SESSION_ID
    assert diagnostics._MONITOR_STOP is uc_state.MONITOR_STOP
    assert diagnostics._LOCK is uc_state.LOG_LOCK
    assert diagnostics.describe_exit_code is uc_exit_codes.describe_exit_code
    assert diagnostics._safe_zip_write is diag_archive.safe_write
    assert diagnostics.player_log_candidates.__module__ == (
        "endfieldmodcontroller.diag.candidates")



EXPECTED_EXPORTS = frozenset({
    "ADDON_LOG_LEGACY_NAMES", "ADDON_LOG_NAME", "ADDON_SCAN_SUFFIXES", "GAME_ORIGINAL_MODULE_SIZES",
    "MOD_CONFLICT_STATE_NAME", "STILL_ACTIVE", "_ADDON_DUPLICATE", "_ADDON_LOAD_FAILED",
    "_ADDON_REGISTERED", "_ADDON_SCAN_DIR", "_ENV_REPORT_TTL", "_LOCK",
    "_MONITOR_LOCK", "_MONITOR_STOP", "_OPEN_PATH_TAIL", "_RESHADE_HOST",
    "_SESSION_ID", "_STILL_ACTIVE", "_XXMI_EXE_PATH", "_XXMI_INJECTED",
    "_XXMI_INJECT_FAILED", "_XXMI_STOPPED", "_XXMI_WORK_DIR", "_addon_log_summary",
    "_after_game_exit", "_append_line", "_capture_postmortem", "_capture_tail",
    "_capture_windows_events", "_close_handle", "_describe_reason", "_dlss5_dir_summary",
    "_external_xxmi_launcher", "_file_facts", "_file_info", "_find_named_files",
    "_find_process_ids", "_game_dir_reality_summary", "_game_injection_summary", "_gone_reason",
    "_injection_trace_summary", "_is_fresh", "_is_normal_exit_reason", "_is_reshade_artifact",
    "_kernel32", "_log_ini_section", "_looks_like_our_game", "_manifest_add",
    "_monitor_process", "_new_capture_manifest", "_ngx_consumer_summary", "_normalize_open_target",
    "_nr_frames_summary", "_nvngx_fingerprint", "_open_process_handle", "_pe_deps_summary",
    "_powershell", "_prefer_only", "_process_command_line", "_process_exit_code",
    "_process_exited", "_process_lines", "_read_text", "_record_trace_phase",
    "_reshade_addon_summary", "_reveal_target", "_running_process_modules", "_safe_zip_write",
    "_shader_summary", "_stamp", "_try_capture", "_user_dirs",
    "_xxmi_importer_fields", "_xxmi_injection_summary", "_xxmi_summary", "_zip_tracked",
    "addon_duplicate_report", "addon_log_candidates", "auto_clear_logs", "begin_launch",
    "capture_manifest_text", "clear_logs", "collect_environment_report", "crash_dump_candidates",
    "create_diagnostic_bundle", "daily_log_path", "describe_exit_code", "dir_listing",
    "efmi_log_candidates", "efmi_probe_paths", "game_dir_inventory_text", "graphics_stack_report",
    "launch_log_path", "log_efmi_state", "log_environment", "log_event",
    "log_exception", "log_runtime_snapshot", "log_system_info", "logs_dir",
    "mod_conflict_state", "mod_conflict_state_path", "open_path", "player_log_candidates",
    "read_diagnostic_log", "record_mod_conflicts", "reshade_log_candidates", "sanitized_xxmi_config",
    "session_log_path", "start_process_monitor", "stop_process_monitor", "unity_crash_logs",
    "wer_report_paths",
})
