# SPDX-License-Identifier: AGPL-3.0-only
r"""自检与完整性（selfcheck/ + usecases/selfcheck/）拆完后的**结构守护**（2026-12，卡 #26）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 initialize.py 3270 行 / 55 个顶层定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— usecases/selfcheck/ 里没有 os / subprocess / winreg / urllib，
   也不出现内置 open()（读写一律走端口）；
3. **依赖单向** —— 接口层（selfcheck/）不 import usecases / adapters / 门面；用例层不 import
   其它领域门面（activation / secondary_motion / poser / game_original /
   rabbitfx / overlay_host / runtime_assets / crashwatch / launcher / deviceinfo / edition），
   唯一例外是纯数据 selfcheck.constants；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/selfcheck_ports.py 实现，
   门面里的每个编排 wrapper 都真的注入了 build_ports()；
5. **门面导出快照** —— 旧入口的 79 个名字一个不少（调用方 23 个模块 + 10 组测试按名取用）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from endfieldmodcontroller import initialize
from endfieldmodcontroller.adapters import selfcheck_ports as adapters_module
from endfieldmodcontroller.selfcheck import constants as iface_constants
from endfieldmodcontroller.usecases.selfcheck import ports as ports_module
from endfieldmodcontroller.usecases.selfcheck import report as uc_report

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "selfcheck"
UC = PKG / "usecases" / "selfcheck"

#: 接口层文件（怎么动手：磁盘 / ini / PE / 运行库版本 / 可下载清单 / 路径定位 / 纯数据）
IFACE_MODULES = {
    "constants", "files", "ini", "packages", "paths", "pe", "runtime",
}
#: 用例层文件（判断 + 唯一一份编排）
UC_MODULES = {
    "assets", "components", "dlss5_feed", "dlss5_files", "dlss5_preset",
    "dlss5_runtime", "game_dir", "mods", "orchestrate", "panel", "ports",
    "report", "reshade_ini", "runtime_libs", "staging",
}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层不认识的**其它领域门面**（跨域状态一律走 Components 端口）。
FORBIDDEN_FACADES = {
    "activation", "crashwatch", "deviceinfo", "diagnostics", "edition",
    "game_clean", "game_original", "launcher", "nr_autostart",
    "overlay_host", "poser", "rabbitfx", "reshade_integration", "runtime_assets",
    "secondary_motion", "updates", "dlss5_fetcher",
}
#: 用例层唯一允许 import 的接口层模块（纯数据，与 net/ 的 constants 同一判据）。
UC_ALLOWED_IFACE = {"constants"}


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
    r"""§(level, module, names)§：§from ...selfcheck.constants import X§ ⇒ (3, "selfcheck.constants", ["X"])。"""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            out.append((node.level, node.module or "", [alias.name for alias in node.names]))
    return out


def _sibling_imports(tree: ast.Module) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
            found.update(alias.name for alias in node.names)
    return found


def _has_builtin_open(tree: ast.Module) -> bool:
    return any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
               and node.func.id == "open" for node in ast.walk(tree))


# ─────────────── ① 文件 ↔ 模块 + 单文件上限 ───────────────


def test_every_file_is_a_module():
    assert {p.stem for p in _py_files(IFACE)} == IFACE_MODULES, (
        "selfcheck/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/selfcheck/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(UC)} - UC_MODULES,
           UC_MODULES - {p.stem for p in _py_files(UC)}))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(IFACE)) + list(_py_files(UC)):
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > MAX_LINES:
            too_big[path.name] = lines
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)


# ─────────────── ② 红线：领域不摸 OS + 依赖单向 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        tree = _tree(path)
        bad = _abs_imports(tree) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
        if _has_builtin_open(tree):
            offenders.append("%s: 直接调了 open()（应当走 Files 端口）" % path.name)
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连读写 = 第二份实现（改一处漏一处）。

    判据抽在 `_fs_guard.py`（#65 推广到各域时共用同一条，各域自己再写一份就会漂移）。
    「领域不摸 OS」只拦 import 是不够的：`x.write_text()` / `Path(...).mkdir()` /
    `x.iterdir()` / `shutil.copy2()` 让用例层自己动手写盘，等于把「怎么动手」搬回领域。
    """
    assert_no_direct_fs_calls(UC, "自检与完整性")


def test_usecases_do_not_import_other_domain_facades():
    r"""跨域状态一律走 Components 端口：用例层不认识那些门面本身。"""
    offenders = []
    for path in _py_files(UC):
        tree = _tree(path)
        for name in sorted(_abs_imports(tree) & FORBIDDEN_FACADES):
            offenders.append("%s: import %s" % (path.name, name))
        for level, module, names in _relative_froms(tree):
            if level >= 2 and module and module.split(".")[0] in FORBIDDEN_FACADES:
                offenders.append("%s -> %s" % (path.name, module))
            if level >= 2 and module == "selfcheck" and not set(names) <= UC_ALLOWED_IFACE:
                offenders.append("%s -> selfcheck.%s" % (path.name, ",".join(names)))
            if level >= 2 and module.startswith("selfcheck.") and module.split(".", 1)[1] not in UC_ALLOWED_IFACE:
                offenders.append("%s -> %s" % (path.name, module))
            if level >= 2 and module.split(".")[0] in {"adapters", "api", "launch", "usecases"}:
                offenders.append("%s -> %s" % (path.name, module))
    assert not offenders, "用例层反向依赖了外层（改用端口）：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_adapters_or_facade():
    offenders = []
    for path in _py_files(IFACE):
        tree = _tree(path)
        bad = {module for level, module, _names in _relative_froms(tree)
               if level >= 2 and module.split(".")[0] in {"usecases", "adapters"}}
        if "initialize" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["initialize"]))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def _cycles(graph: dict[str, set[str]]) -> list[str]:
    found: list[str] = []

    def walk(node: str, path: list[str], seen: set[str]) -> None:
        for nxt in graph.get(node, ()):
            if nxt in path:
                found.append(" -> ".join(path[path.index(nxt):] + [nxt]))
                continue
            if nxt in seen or nxt not in graph:
                continue
            seen.add(nxt)
            walk(nxt, path + [nxt], seen)

    for name in graph:
        walk(name, [name], {name})
    return sorted(set(found))


def test_packages_are_acyclic():
    assert not _cycles({p.stem: _sibling_imports(_tree(p)) for p in _py_files(IFACE)}), \
        "selfcheck/ 里出现了循环依赖"
    assert not _cycles({p.stem: _sibling_imports(_tree(p)) for p in _py_files(UC)}), \
        "usecases/selfcheck/ 里出现了循环依赖"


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
    assert checked >= 7, "端口识别得太少（%d 个）" % checked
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


def test_facade_wrappers_inject_ports():
    r"""门面里的每个编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "initialize.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_build_ports()" in segment:
                wrappers.add(node.name)
    #: 门面包装名 → 用例层入口所在的模块（拆包前的旧名必须都还在）
    entries = {
        "_check_bundled_assets": "assets",
        "_check_bundled_versions": "assets",
        "_check_dlss5_dir": "dlss5_files",
        "_check_dlss5_shaders": "dlss5_files",
        "_check_dlss5_preset": "dlss5_preset",
        "_check_dlss5_gpu_support": "dlss5_runtime",
        "_check_dlssnr_arch": "dlss5_runtime",
        "_check_dlss5_ngx_consumer": "dlss5_runtime",
        "_check_dlss5_nr_binding": "dlss5_runtime",
        "_check_dlss5_feed_redundant": "dlss5_feed",
        "_check_dlss5_nrstyle": "dlss5_feed",
        "_check_reshade_ini": "reshade_ini",
        "_check_defer_nr_until_camera_hook": "reshade_ini",
        "_check_vc_runtime": "runtime_libs",
        "_check_game_libs": "runtime_libs",
        "_check_panel_hotkey_conflicts": "panel",
        "_check_panel_protocol_lint": "panel",
        "_check_hotkey_panel": "panel",
        "_check_mod_conflicts": "mods",
        "_check_staging": "staging",
        "_check_controller": "components",
        "_check_poser": "components",
        "_check_eff": "components",
        "_check_secondary_motion": "components",
        "_check_jiggle_efmi": "components",
        "_check_game_path": "game_dir",
        "ensure_all": "orchestrate",
    }
    assert set(entries) <= wrappers, (
        "这些门面 wrapper 没注入端口：%s" % sorted(set(entries) - wrappers))
    known = set()
    for path in _py_files(UC):
        for node in _tree(path).body:
            if (isinstance(node, ast.FunctionDef) and node.args.args
                    and node.args.args[0].arg == "ports"):
                known.add(node.name)
    #: 门面旧名 → 用例层入口函数名
    names = {
        "_check_bundled_assets": "check_bundled_assets",
        "_check_bundled_versions": "check_bundled_versions",
        "_check_dlss5_dir": "check_dlss5_dir",
        "_check_dlss5_shaders": "check_dlss5_shaders",
        "_check_dlss5_preset": "check_dlss5_preset",
        "_check_dlss5_gpu_support": "check_dlss5_gpu_support",
        "_check_dlssnr_arch": "check_dlssnr_arch",
        "_check_dlss5_ngx_consumer": "check_dlss5_ngx_consumer",
        "_check_dlss5_nr_binding": "check_dlss5_nr_binding",
        "_check_dlss5_feed_redundant": "check_dlss5_feed_redundant",
        "_check_dlss5_nrstyle": "check_dlss5_nrstyle",
        "_check_reshade_ini": "check_reshade_ini",
        "_check_defer_nr_until_camera_hook": "check_defer_nr_until_camera_hook",
        "_check_vc_runtime": "check_vc_runtime",
        "_check_game_libs": "check_game_libs",
        "_check_panel_hotkey_conflicts": "check_panel_hotkey_conflicts",
        "_check_panel_protocol_lint": "check_panel_protocol_lint",
        "_check_hotkey_panel": "check_hotkey_panel",
        "_check_mod_conflicts": "check_mod_conflicts",
        "_check_staging": "check_staging",
        "_check_controller": "check_controller",
        "_check_poser": "check_poser",
        "_check_eff": "check_eff",
        "_check_secondary_motion": "check_secondary_motion",
        "_check_jiggle_efmi": "check_jiggle_efmi",
        "_check_game_path": "check_game_path",
        "ensure_all": "ensure_all",
    }
    missing = sorted("%s(%s)" % (w, f) for w, f in names.items() if f not in known)
    assert not missing, "这些门面入口在用例层没有同名端口化函数：%s" % missing


def test_adapters_hold_no_business_rules():
    r"""适配器只转发：方法体里不许出现领域层的判定痕迹。"""
    tree = _tree(PKG / "adapters" / "selfcheck_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    banned = {"report", "Report", "should", "decide", "verdict"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)
    # 适配器不许自己判断"要不要做"（出现 if/else 且条件里有业务量）
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and not isinstance(node.test, ast.Constant):
            raise AssertionError("适配器里有分支（应当只有转发）：第 %d 行" % node.lineno)


# ─────────────── ④ 门面导出快照 ───────────────


#: 拆包前 `initialize` 的全部顶层名字（一个都不许漂移）。
FACADE_EXPORTS = frozenset("""
BUILTIN_RESHADE_INI_BASE DLSS5_FEED_EFFECT DLSS5_MV_PROVIDER_LAUNCHPAD
DLSS5_PLUGIN_GLOBS DLSS5_PRESET_EFFECT_ORDER DLSS5_PRESET_TECHNIQUES
DLSS5_PROVIDER_EFFECT DLSS5_REQUIRED_FILES DLSS5_SHADER_FILES ENHANCER_SECTION
FIRSTPERSON_DEFAULT_SECTION FIRSTPERSON_LANGUAGE_EN FIRSTPERSON_LANGUAGE_ZH
GAME_LIBS GAME_LIBS_OPTIONAL MOD_CONFLICT_IGNORE_NAMES NRSTYLE_BAD_VALUE
NRSTYLE_SECTION NR_KEY NR_SECTION Report VC_RUNTIME_DLLS VC_RUNTIME_MIN
VC_RUNTIME_URL _RES_ID_PATTERNS _check_bundled_assets _check_bundled_versions
_check_controller _check_defer_nr_until_camera_hook _check_dlss5_dir
_check_dlss5_feed_redundant _check_dlss5_gpu_support _check_dlss5_ngx_consumer
_check_dlss5_nr_binding _check_dlss5_nrstyle _check_dlss5_preset _check_dlss5_shaders
_check_dlssnr_arch _check_game_libs _check_game_path _check_hotkey_panel
_check_jiggle_efmi _check_mod_conflicts _check_panel_hotkey_conflicts
_check_panel_protocol_lint _check_poser _check_reshade_ini
_check_secondary_motion _check_staging
_check_vc_runtime _component_key_for_file _default_path_for _downloadable_names
_effect_relative_path _ensure_chinese_language _ensure_mv_provider
_extractall_with_backup _find_file _find_plugin _jiggle_detail
_library_sources_broken _log _merge_preset_line _mod_conflict_summary
_mod_resource_hashes _pe_imports_name _pe_imports_name_bytes _rebuild_ini _set_ini_key
_staging_broken_inis _vc_runtime_versions _version_tuple ensure_all source_dirs
vc_runtime_outdated vc_runtime_summary""".split())


def test_facade_keeps_every_old_export():
    missing = sorted(FACADE_EXPORTS - set(initialize.__all__))
    assert not missing, "门面丢了这些旧导出名（调用方会 AttributeError）：%s" % missing
    absent = sorted(name for name in FACADE_EXPORTS if not hasattr(initialize, name))
    assert not absent, "__all__ 里列了但没真的导出：%s" % absent


def test_facade_reexports_the_same_objects():
    r"""非编排的量是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert initialize.Report is uc_report.Report
    assert initialize.DLSS5_SHADER_FILES is iface_constants.DLSS5_SHADER_FILES
    assert initialize.VC_RUNTIME_MIN == iface_constants.VC_RUNTIME_MIN
    assert initialize.MOD_CONFLICT_IGNORE_NAMES is iface_constants.MOD_CONFLICT_IGNORE_NAMES
    assert initialize.ensure_all.__module__.endswith("initialize")


def test_orchestrate_is_the_only_place_with_the_step_table():
    r"""编排唯一：步骤表只写在 orchestrate.py（门面不得再列一遍）。"""
    facade = (PKG / "initialize.py").read_text(encoding="utf-8")
    assert "check_bundled_assets(ports" not in facade, \
        "门面里出现了步骤表（顺序只许写在一处）"
    orchestrate = (UC / "orchestrate.py").read_text(encoding="utf-8")
    #: 那七条"必须排在 X 之后"的现场事实 —— 顺序注释原样搬到了编排模块。
    for phrase in ("Lite 不含 ReShade",
                   "必须排在**任何会写游戏目录的动作之前**",
                   "NR 必须等「第一人称插件的相机 hook」装好之后再开",
                   "shader 依赖要先补齐",
                   "必须在控制器生成之后",
                   "Endfield Poser 必须在乳摇**之前**",
                   "最后必须按开关把所有 addon 与面板归位一次"):
        assert phrase in orchestrate, "编排模块丢了顺序注释：%s" % phrase
