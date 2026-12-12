# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 库（`mods/` + `usecases/library/`）拆完后的**结构守护**（2026-12-09，卡 #27）。

拆包拿到的性质，靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `core.py` 2513 行 / 88 个顶层定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/library/` 里没有 `os / subprocess / winreg / urllib`，
   也没有 `open()` / `read_text()` / `write_text()`，更没有 `is_dir()` / `iterdir()` /
   `glob()` 这类直连探测（读写与探测一律走端口）；
3. **依赖单向** —— 接口层（`mods/`）不 import usecases / adapters / 门面；用例层只许
   import 纯数据（`mods.constants`）、纯解析（`mods.text` / `mods.ini_parse`）与纯异常
   （`mods.errors`），其余一律走端口；
4. **端口与组合根** —— `ports.py` 声明的每个方法都由 `adapters/library_ports.py` 实现，
   适配器里**没有判断**，门面里的每个编排入口都真的注入了端口；
5. **门面对外面不变** —— `dir(core)` 与拆包前逐字一致（164 个名字）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from endfieldmodcontroller import core
from endfieldmodcontroller.adapters import library_ports as adapters_module
from endfieldmodcontroller.usecases.library import ports as ports_module

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "mods"
UC = PKG / "usecases" / "library"

#: 接口层文件（怎么动手）
IFACE_MODULES = {
    "characters", "constants", "errors", "files", "hotkeys",
    "ini_health", "ini_parse", "ini_write", "log", "text",
}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {
    "actions", "characters", "classify", "controller", "deps", "hotkeys",
    "launchcmd", "models", "panel", "ports", "prepare", "scan", "touch_mod",
    "uservars",
}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 领域层允许认识的接口层模块：纯数据、纯解析、纯异常（零 IO）。
UC_ALLOWED_IFACE = {"constants", "text", "ini_parse", "errors"}
#: 不许被下层 import 的层（相对 import 的首段）：接口层反向依赖用例层 / 端口 / 门面。
FORBIDDEN_UPWARD = {"adapters", "api", "core", "usecases", "launch"}
#: 读写文件内容的函数名 —— 领域层一个都不许直接调（只能经端口）。
FORBIDDEN_IO_CALLS = {"open", "read_text", "read_bytes", "write_text", "write_bytes"}

#: 拆包前 `dir(core)` 的全部非 dunder 名字（对外面快照，2026-12-09 冻结）。
CORE_EXPORTS = {
    "ASSIST_FUNC_HINTS", "ASSIST_GROUP_HIDE", "ASSIST_GROUP_OTHER", "ASSIST_GROUP_TEXTURE",
    "ASSIST_GROUP_TOOL", "ASSIST_HINTS", "ASSIST_RESOURCE_DIRS", "ASSIST_RESOURCE_EXTS",
    "ASSIST_SKIP_RE", "Action", "Any", "CHARACTERS_JSON", "CHARACTERS_OVERRIDE",
    "CHARACTER_ALIASES", "CHARACTER_CONFLICT_MERGE", "CONTROLLER_ACTION_VAR",
    "CONTROLLER_NAMESPACE", "CONTROLLER_VALUE_VAR", "COVER_DIRS", "COVER_HINTS",
    "Callable", "ConstantDecl", "DEFAULT_DEPENDENCIES", "DEPENDENCY_NAME_HINTS",
    "EndfieldModControllerError", "GARMENT_HINTS", "HOTKEY_LOCK_ENABLED",
    "IMAGE_EXTENSIONS", "IniParseError", "IniSection", "Iterator",
    "KNOWN_BAD_DEPENDENCIES", "LEADING_NAME_LIMIT", "LOCKED_MOD_HOTKEY", "MESH_DIR_HINTS",
    "MESH_EXTS", "ModInfo", "PANEL_LIST_PREFIX", "PatchRecord", "Path", "PathGuard",
    "PathGuardError", "SKIP_WALK_DIRS", "Sequence", "TEXTURE_DIR_HINTS", "TEXTURE_EXTS",
    "TOUCH_INI_NAME", "TOUCH_MOD_HINTS", "UI_INPUT_HINTS", "UI_MENU_VARS",
    "WALLPAPER_DIR_HINTS", "WALLPAPER_GROUP", "WALLPAPER_NEGATIVE_HINTS",
    "_ASM_TEXT_LINE_SUFFIX", "_ASM_TEXT_SECTION_SUFFIXES", "_CHARACTER_ALIAS_CACHE",
    "_COMMANDLIST_REF", "_COMMENT", "_COMPACT_ALIAS_CACHE", "_COMPACT_DROP_RE",
    "_CONDITION_EQ_RE", "_CONDITION_RE", "_CONST_RE", "_GENDER_SUFFIX_RE",
    "_INI_SECTION_RE", "_KEY_RE", "_NAMESPACE_RE", "_PANEL_BEGIN", "_PANEL_END", "_RUN_RE",
    "_TYPE_RE", "_VAR_ASSIGN_RE", "_apply_gender_suffix", "_common_prefix",
    "_direct_images", "_enrich_action", "_format_user_var", "_group_action_label",
    "_group_option_label", "_humanize_action_label", "_is_group_layout", "_is_image",
    "_make_mod_info", "_match_in", "_namespace_from_ini_path", "_pick_cover_from_dir",
    "_short_var_of", "_user_var_key", "absolute_var", "annotations", "asdict",
    "assist_group_of", "build_reshade_launch_env", "build_xxmi_launch_command",
    "character_alias_pairs", "check_dependencies", "collect_required_dependency_names",
    "compact_alias_pairs", "compact_text", "condition_switches", "dataclass",
    "dependency_key_of", "direct_ini", "field", "find_cover", "find_unbalanced_asm_inis",
    "fsutil", "generate_controller_mod", "guess_character", "guess_mod_description",
    "has_any_ini", "has_mod_resources", "hashlib", "hotkey_for_mod", "hotkey_hints",
    "infer_character_detail", "infer_kind_and_group", "ini_asm_if_unbalanced",
    "inject_panel_lists", "inject_panel_lists_for_actions", "internal_marker_vars",
    "is_dependency_package", "is_touch_mod", "iter_ini_files", "json",
    "load_character_aliases", "load_sidecar", "locate_d3dx_user_ini", "looks_like_assist",
    "looks_like_texture_only", "looks_like_ui_mod", "looks_like_wallpaper",
    "match_character", "match_character_detail", "mod_fingerprint",
    "namespaced_section_reference", "next_step_lines", "normalized_var_name", "os",
    "panel_list_section", "parse_constants", "parse_mod_actions", "parse_namespace",
    "patch_mod_hotkeys", "prepare_runtime", "re", "read_text", "read_user_var",
    "restore_mod_hotkeys", "safe_name", "sanitize_ini_control_flow", "scan_library",
    "set_characters_override", "set_user_var", "set_user_var_full", "sha256_text",
    "site_category_character", "split_ini", "stable_id", "tempfile", "time", "tsv_cell",
    "uuid", "write_action_queue",
}

#: 门面里**允许**不是端口注入 wrapper 的顶层函数（角色表转发与模块钩子）。
CORE_NON_WRAPPER = {
    "__dir__", "__getattr__", "_ports", "_sync_character_state",
    "character_alias_pairs", "compact_alias_pairs", "load_character_aliases",
    "set_characters_override",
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
    """(level, module, names)：`from ...mods.constants import X` ⇒ (3, "mods.constants", ["X"])."""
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
        "mods/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/library/ 的文件与分层表对不上：多出 %s，缺少 %s"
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


def test_domain_does_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        bad = _abs_imports(_tree(path)) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连探测/读写 = 第二份实现（改一处漏一处）。

    判据抽在 `_fs_guard.py`（#65 推广到各域时共用同一条，各域自己再写一份就会漂移）。
    """
    assert_no_direct_fs_calls(UC, "Mod 库")


def _root_name(node: ast.AST) -> str:
    """`ports.files.write_text(...)` ⇒ "ports"；`path.read_text()` ⇒ "path"。"""
    while isinstance(node, ast.Attribute):
        node = node.value
    return node.id if isinstance(node, ast.Name) else ""


def test_domain_never_opens_files_directly():
    """领域层不许直接读写文件内容 —— 那是端口的职责。

    判据：**裸调用** `open()` / `read_text()` 一律不许；属性调用只放行接收者是端口的
    那些（`ports.ini.read_text` 是"经端口取用"，不是自己摸磁盘）。
    """
    offenders = []
    for path in _py_files(UC):
        for node in ast.walk(_tree(path)):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Name):
                if func.id in FORBIDDEN_IO_CALLS:
                    offenders.append("%s:%d %s()（裸调用）" % (path.name, node.lineno, func.id))
                continue
            if not isinstance(func, ast.Attribute):
                continue
            if func.attr not in FORBIDDEN_IO_CALLS:
                continue
            if _root_name(func) == "ports":
                continue                      # 经端口 = 正确姿势
            offenders.append("%s:%d %s.%s()（直接摸文件）"
                             % (path.name, node.lineno, _root_name(func) or "?", func.attr))
    assert not offenders, "用例层直接读写文件（应走端口）：\n  " + "\n  ".join(offenders)


def test_domain_only_touches_pure_iface_modules():
    """用例层只许认识纯数据/纯解析（mods.constants / text / ini_parse / errors）。"""
    offenders = []
    for path in _py_files(UC):
        for level, module, names in _relative_froms(_tree(path)):
            head = module.split(".")[0]
            if head in FORBIDDEN_UPWARD:
                offenders.append("%s -> %s（不许反向依赖）" % (path.name, module))
                continue
            if head != "mods":
                continue
            sub = module.split(".")[1] if "." in module else ",".join(sorted(names))
            for candidate in sub.split(","):
                if candidate and candidate not in UC_ALLOWED_IFACE:
                    offenders.append("%s -> %s（接口层实现，应走端口）" % (path.name, module))
                    break
    assert not offenders, "用例层 import 了不该认识的东西：\n  " + "\n  ".join(offenders)


def test_iface_does_not_import_usecases_adapters_or_facade():
    offenders = []
    for path in _py_files(IFACE):
        tree = _tree(path)
        bad = {module for level, module, _names in _relative_froms(tree)
               if level >= 2 and module.split(".")[0] in FORBIDDEN_UPWARD}
        if "core" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["core"]))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def test_iface_package_is_acyclic():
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
    assert not cycles, "mods/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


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
    assert checked >= 5, "端口识别得太少（%d 个）" % checked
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
    """适配器只转发：方法体里不许出现分支、循环、布尔运算或异常处理。"""
    tree = _tree(PKG / "adapters" / "library_ports.py")
    banned = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.BoolOp, ast.IfExp,
              ast.Compare, ast.AugAssign, ast.Global, ast.Nonlocal)
    offenders = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        for inner in ast.walk(node):
            if isinstance(inner, banned):
                offenders.append("%s:%d %s" % (node.name, inner.lineno, type(inner).__name__))
    assert not offenders, "适配器里出现了判断（应当只在用例层）：\n  " + "\n  ".join(offenders)


# ─────────────── ④ 门面：只注入，不实现 ───────────────


def test_facade_wrappers_inject_ports():
    """门面的编排入口必须真的注入端口（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "core.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    injected, not_injected = set(), set()
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        segment = ast.get_source_segment(source, node) or ""
        (injected if "_ports()" in segment else not_injected).add(node.name)
    unexpected = not_injected - CORE_NON_WRAPPER
    assert not unexpected, "这些门面函数既没注入端口、也不在白名单里：%s" % sorted(unexpected)
    assert len(injected) >= 20, "注入端口的门面入口太少（%d 个）" % len(injected)
    # `_ports()` 必须真的去造端口（不是空壳）
    ports_body = ast.get_source_segment(
        source, next(n for n in tree.body
                     if isinstance(n, ast.FunctionDef) and n.name == "_ports")) or ""
    assert "_build_ports()" in ports_body, "门面的 _ports() 没有调用 _build_ports()"


def test_facade_keeps_every_pre_refactor_export():
    """对外面快照：拆包前的 164 个名字一个都不能少（调用方按名字取用）。"""
    actual = {name for name in dir(core) if not name.startswith("__")}
    missing = sorted(CORE_EXPORTS - actual)
    assert not missing, "门面丢了这些名字（调用方会 AttributeError）：%s" % missing


def test_facade_reexports_the_same_objects():
    """非编排函数是**同一个对象**（patch 与状态共享才不会失真）。"""
    from endfieldmodcontroller.mods import characters as iface_characters
    from endfieldmodcontroller.mods import files as iface_files
    from endfieldmodcontroller.mods import ini_parse as iface_ini_parse
    from endfieldmodcontroller.mods import text as iface_text
    from endfieldmodcontroller.usecases.library import classify as uc_classify
    from endfieldmodcontroller.usecases.library import models as uc_models

    assert core.safe_name is iface_text.safe_name
    assert core.split_ini is iface_ini_parse.split_ini
    assert core.mod_fingerprint is iface_files.mod_fingerprint
    assert core.sanitize_ini_control_flow is __import__(
        "endfieldmodcontroller.mods.ini_health", fromlist=["sanitize_ini_control_flow"]
    ).sanitize_ini_control_flow
    assert core.PatchRecord is uc_models.PatchRecord
    assert core.ModInfo is uc_models.ModInfo
    # 触摸判据要**探目录**（`EndfieldJiggle.ini`）⇒ 门面必须是注入端口的 wrapper，
    # 不能再直接 re-export 同一个对象（否则领域层要自己摸盘）。
    assert core.is_touch_mod is not uc_classify.is_touch_mod
    # 角色表相关的三个入口**必须**是门面自己转发（先同步 CHARACTERS_OVERRIDE），
    # 不能直接 re-export 接口层那份 —— 否则 monkeypatch 在门面上的用例会失真。
    assert core.load_character_aliases is not iface_characters.load_character_aliases
    assert core.character_alias_pairs is not iface_characters.character_alias_pairs
    assert core.compact_alias_pairs is not iface_characters.compact_alias_pairs
