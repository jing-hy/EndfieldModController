# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade 部署与探测（reshade/ + usecases/reshade/）拆完后的**结构守护**（2026-12-07）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 拆前 reshade_integration.py 1987 行 / 64 个定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— usecases/reshade/ 里没有 os / subprocess / winreg / urllib；
3. **依赖单向** —— 接口层（reshade/）不 import usecases / adapters / 门面；用例层只允许
   import 纯数据（reshade.constants）与同层兄弟；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/reshade_ports.py 实现，
   门面的每个编排 wrapper 都真的注入了端口；
5. **导出完整** —— 门面导出的名字一个不少（30 多个调用点按名字取用，少一个就是
   AttributeError），built_addon_path 打桩点仍然生效（它是接口层原语、由组合根注入）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from endfieldmodcontroller import reshade_integration
from endfieldmodcontroller.adapters import reshade_ports as adapters_module
from endfieldmodcontroller.reshade import constants as iface_constants
from endfieldmodcontroller.reshade import files as iface_files
from endfieldmodcontroller.reshade import layout as iface_layout
from endfieldmodcontroller.usecases.reshade import ports as ports_module

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "reshade"
UC = PKG / "usecases" / "reshade"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"constants", "download", "files", "layout"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"deploy", "detect", "ini_rules", "injection", "panel", "paths",
              "ports", "reshade_ini", "safe_mode"}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许认识的上层模块：数据模型（config）、文案包（messages，纯数据零 import）。
UC_ALLOWED_MODULES = {(2, "config"), (3, "messages")}
#: 用例层允许认识的接口层模块：纯数据（constants）。
UC_ALLOWED_IFACE = {"constants"}
#: 拆包前的公开面（快照）：这些名字一旦消失就是运行时 AttributeError。
LEGACY_EXPORTS = {
    "ADDON_NAME", "CONFLICTING_ADDON_NAMES", "D3D12_SWAP_MANIFEST_NAME", "GAME_EXE_PATH_RE",
    "GAME_INJECTION_ARTIFACTS", "GAME_INJECTION_MANIFEST", "GAME_INJECTION_SCAN_DIRS",
    "GLOBAL_RESHADE_MANIFEST_NAME", "INJECTOR_DATA_NAMES", "LEGACY_ADDON_NAMES",
    "LOADER_PROXY_DISABLED_SUFFIX", "LOADER_PROXY_MODULES", "MANIFEST_NAME",
    "NATIVE_DLSS_FILES", "PLUGIN_DIR_NAME", "PLUGIN_DISABLED_SUFFIX",
    "SAFE_MODE_MANIFEST_NAME", "_BOOTSTRAP_MARKERS", "_OPTISCALER_MARKERS", "_OUR_MARKER",
    "_POSER_PROXY_MARKER", "_SBM_PROXY_MARKERS", "_backup_name", "_file_digest",
    "_find_endfield_dir_below", "_game_reshade_dll_candidates", "_install_file",
    "_looks_like_ours", "_looks_like_reshade_dll", "_parse_global_reshade_apps",
    "_read_d3d12_swap_manifest", "_read_manifest", "_read_safe_mode_manifest",
    "_resolve_game_dir", "_same_dir", "_strip_disable_suffix", "_system_module_path",
    "_write_d3d12_swap_manifest", "_write_safe_mode_manifest", "adopt_game_reshade_dll",
    "audit_game_dir_injections", "built_addon_path", "cleanup_legacy_panels",
    "clear_safe_mode_manifest", "d3d12_swap_manifest_path", "deploy_existing_reshade",
    "deploy_panel", "detect_existing_reshade", "detect_game_dir", "detect_render_api",
    "disable_conflicting_addons", "disable_game_dir_injections",
    "disable_game_reshade_proxies", "disable_global_reshade_for_game",
    "duplicate_of_system_module", "ensure_panel_font", "firstperson_camera_wanted",
    "game_dir_from_xxmi_log", "game_injection_manifest_path",
    "global_reshade_apps_path", "global_reshade_manifest_path", "integration_state",
    "injection_scan_roots", "is_third_party_proxy", "loader_kind",
    "looks_like_loader_proxy", "looks_like_optiscaler", "manifest_path",
    "native_dlss_present", "optiscaler_present", "panel_base_dirs", "panel_status",
    "remove_existing_reshade", "reshade_base_wanted", "restore_conflicting_addons",
    "restore_dxgi_from_d3d12", "restore_game_dir_injections",
    "restore_game_reshade_proxies", "restore_global_reshade_apps", "safe_mode_active",
    "safe_mode_manifest_path", "swap_dxgi_to_d3d12", "system_module_differs",
    "takeover_possible", "xxmi_config_path", "xxmi_effective_game_dir",
}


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
    """(level, module, names)：from ...reshade import constants -> (3, 'reshade', ['constants'])。"""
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


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    assert {p.stem for p in _py_files(IFACE)} == IFACE_MODULES, (
        "reshade/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/reshade/ 的文件与分层表对不上：多出 %s，缺少 %s"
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
        bad = _abs_imports(_tree(path)) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连读/写/建目录/列目录/搬运 = 第二份实现（改一处漏一处）。

    判据抽在 _fs_guard.py（#65 各域共用同一条；各域再各写一份 AST 扫描就会漂移）。
    """
    assert_no_direct_fs_calls(UC, "ReShade 部署与探测")


def test_usecases_only_touch_pure_modules():
    """用例层只许认识 config（数据模型）/ reshade.constants（纯数据）与同层兄弟。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1 and not module:
            return set(names) <= UC_MODULES
        if (level, module) in UC_ALLOWED_MODULES:
            return True
        if module == "reshade" and set(names) <= UC_ALLOWED_IFACE:
            return True
        parts = module.split(".")
        if len(parts) > 1 and parts[0] == "reshade" and parts[1] in UC_ALLOWED_IFACE:
            return True
        return False

    offenders = []
    for path in _py_files(UC):
        for level, module, names in _relative_froms(_tree(path)):
            if not allowed(level, module, names):
                offenders.append("%s -> %s（level=%d）" % (path.name, module or "?", level))
    assert not offenders, "用例层 import 了不该认识的东西（应改走端口）：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_adapters_or_facade():
    offenders = []
    for path in _py_files(IFACE):
        tree = _tree(path)
        bad = {module for level, module, _names in _relative_froms(tree)
               if level >= 2 and module.split(".")[0] in {"usecases", "adapters"}}
        if "reshade_integration" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["reshade_integration"]))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def test_interface_package_is_acyclic():
    graph = {p.stem: _sibling_imports(_tree(p)) for p in _py_files(IFACE)}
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
    assert not cycles, "reshade/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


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
    assert checked >= 4, "端口识别得太少（%d 个）" % checked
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


def test_adapters_hold_no_business_rules():
    """适配器只转发：方法体里不许出现用例层的判定/编排函数名。"""
    tree = _tree(PKG / "adapters" / "reshade_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"takeover_possible", "reshade_base_wanted", "panel_status", "deploy_panel",
              "detect_game_dir", "detect_render_api", "detect_existing_reshade",
              "deploy_existing_reshade", "remove_existing_reshade", "ensure_panel_font",
              "firstperson_camera_wanted", "safe_mode_active", "swap_dxgi_to_d3d12",
              "audit_game_dir_injections", "is_third_party_proxy", "system_module_differs",
              "optiscaler_present", "native_dlss_present", "loader_kind"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "reshade_integration.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_ports()" in segment:
                wrappers.add(node.name)
    entries = {
        "panel_base_dirs": "panel_base_dirs",
        "reshade_base_wanted": "reshade_base_wanted",
        "takeover_possible": "takeover_possible",
        "panel_status": "panel_status",
        "deploy_panel": "deploy_panel",
        "cleanup_legacy_panels": "cleanup_legacy_panels",
        "ensure_panel_font": "ensure_panel_font",
        "firstperson_camera_wanted": "firstperson_camera_wanted",
        "detect_game_dir": "detect_game_dir",
        "detect_render_api": "detect_render_api",
        "detect_existing_reshade": "detect_existing_reshade",
        "xxmi_effective_game_dir": "xxmi_effective_game_dir",
        "game_dir_from_xxmi_log": "game_dir_from_xxmi_log",
        "deploy_existing_reshade": "deploy_existing_reshade",
        "remove_existing_reshade": "remove_existing_reshade",
        "integration_state": "integration_state",
        "safe_mode_active": "safe_mode_active",
        "swap_dxgi_to_d3d12": "swap_dxgi_to_d3d12",
        "restore_dxgi_from_d3d12": "restore_dxgi_from_d3d12",
        "adopt_game_reshade_dll": "adopt_game_reshade_dll",
        "disable_game_reshade_proxies": "disable_game_reshade_proxies",
        "restore_game_reshade_proxies": "restore_game_reshade_proxies",
        "disable_global_reshade_for_game": "disable_global_reshade_for_game",
        "restore_global_reshade_apps": "restore_global_reshade_apps",
        "audit_game_dir_injections": "audit_game_dir_injections",
        "disable_game_dir_injections": "disable_game_dir_injections",
        "restore_game_dir_injections": "restore_game_dir_injections",
        "loader_kind": "loader_kind",
        "looks_like_loader_proxy": "looks_like_loader_proxy",
        "looks_like_optiscaler": "looks_like_optiscaler",
        "optiscaler_present": "optiscaler_present",
        "native_dlss_present": "native_dlss_present",
        "system_module_differs": "system_module_differs",
        "duplicate_of_system_module": "duplicate_of_system_module",
        "is_third_party_proxy": "is_third_party_proxy",
    }
    known = set()
    for path in _py_files(UC):
        for node in _tree(path).body:
            if isinstance(node, ast.FunctionDef) and node.args.args and node.args.args[0].arg == "ports":
                known.add(node.name)
    missing = sorted("%s(%s)" % (wrapper, fn) for wrapper, fn in entries.items()
                     if fn not in known or wrapper not in wrappers)
    assert not missing, "这些编排入口没做到「用例层端口化 + 门面注入」：%s" % missing


def test_facade_reexports_the_same_objects():
    """非编排函数/数据是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert reshade_integration.ADDON_NAME is iface_constants.ADDON_NAME
    assert reshade_integration.LOADER_PROXY_MODULES is iface_constants.LOADER_PROXY_MODULES
    assert reshade_integration._POSER_PROXY_MARKER is iface_constants._POSER_PROXY_MARKER
    assert reshade_integration.built_addon_path is iface_layout.built_addon_path
    assert reshade_integration._find_endfield_dir_below is iface_layout.find_endfield_dir_below
    missing = [name for name in reshade_integration.__all__ if not hasattr(reshade_integration, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_facade_keeps_every_legacy_name():
    """30 多个调用点按名字取用 —— 少一个就是运行时 AttributeError。"""
    missing = sorted(name for name in LEGACY_EXPORTS if not hasattr(reshade_integration, name))
    assert not missing, "门面丢了拆包前的名字：%s" % missing


def test_built_addon_path_still_patchable_at_the_facade():
    """built_addon_path 是接口层原语、由组合根注入 —— 按门面属性打桩必须生效。

    这是 2 个测试文件的既有打桩点（mock.patch('...reshade_integration.built_addon_path')）：
    一旦它改成"wrapper 里直接调接口层"，打桩静默失效，测试就会以为面板已经装好。
    """
    sentinel = Path("X:/sentinel/addon64")
    original = reshade_integration.built_addon_path
    try:
        reshade_integration.built_addon_path = lambda: sentinel
        assert reshade_integration._ports().layout.built_addon_path() == sentinel
    finally:
        reshade_integration.built_addon_path = original
    assert reshade_integration._ports().layout.built_addon_path() == iface_layout.built_addon_path()


def test_interface_files_are_all_used():
    """接口层每个模块都得有人用（不留死文件）。"""
    sources = "\n".join(
        p.read_text(encoding="utf-8")
        for p in [PKG / "reshade_integration.py", PKG / "adapters" / "reshade_ports.py"]
        + list(UC.glob("*.py"))
        + list(IFACE.glob("*.py"))
    )
    unused = sorted(stem for stem in IFACE_MODULES if ("." + stem) not in sources)
    assert not unused, "接口层有没人用的模块：%s" % unused


def test_files_module_exposes_the_shared_primitives():
    """四份清单与全部读写都走同一份原语（防止领域里各长一份私有实现）。"""
    public = {name for name, value in vars(iface_files).items()
              if callable(value) and not name.startswith("_")}
    assert {"is_file", "read_text", "write_text", "copy", "rename", "unlink", "mkdir",
            "sha256", "unique_sibling", "read_json", "write_json", "read_head",
            "read_tail", "stat_size", "glob", "list_dir", "resolve"} <= public
