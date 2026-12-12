# SPDX-License-Identifier: AGPL-3.0-only
"""激活与中转（staging/ + usecases/activation/）拆完后的**结构守护**（2026-12-12，卡 #36）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 activation.py 956 行 / 21 个顶层定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— usecases/activation/ 里没有 os / subprocess / winreg / urllib /
   ctypes / webview，也没有裸 open()；
3. **依赖单向** —— 接口层（staging/）不 import usecases / adapters / 门面；用例层只允许
   import 纯数据（mods.constants）、纯解析（mods.text）、数据模型（config）与同层兄弟；
   跨域类型（库域的 ModInfo / PatchRecord）只能在 TYPE_CHECKING 下引用；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/activation_ports.py 实现，
   适配器零判断，门面里的每个编排 wrapper 都真的注入了 build_ports()；
5. **门面同一对象** —— 纯数据与纯文本函数是同一个对象（patch 与状态共享才不会失真），
   报告 dataclass 的字段顺序一个不改（调用方按字段拼界面）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import dataclasses
import sys
from pathlib import Path

from endfieldmodcontroller import activation
from endfieldmodcontroller.adapters import activation_ports as adapters_module
from endfieldmodcontroller.staging import ini as interface_ini
from endfieldmodcontroller.usecases.activation import dependency as uc_dependency
from endfieldmodcontroller.usecases.activation import guard as uc_guard
from endfieldmodcontroller.usecases.activation import models as uc_models
from endfieldmodcontroller.usecases.activation import ports as ports_module

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "staging"
UC = PKG / "usecases" / "activation"
FACADE = PKG / "activation.py"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"files", "ini", "probe"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"active_set", "cleanup", "defaults", "dependency", "fingerprint",
              "guard", "manual", "models", "ports", "stage"}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib", "ctypes", "webview"}
#: 用例层允许 import 的上层模块：数据模型（config）、库域纯数据（mods.constants）、
#: 纯解析（mods.text）。
UC_ALLOWED_MODULES = {(3, "config"), (3, "mods.constants"), (3, "mods.text"),
                       (3, "messages")}
#: 用例层允许认识的**跨域类型**：只有库域的纯数据模型，且只能在 TYPE_CHECKING 下。
UC_TYPE_ONLY_IMPORTS = {(2, "library.models")}

#: 门面必须保持同名的对外符号（调用方按旧名取用，含被外部引用的私有名）。
FACADE_PUBLIC = {"LibraryGuardError", "cleanup_staging", "dependency_note",
                 "import_manual_mods", "stage_and_prepare"}
#: 报告 dataclass 的字段顺序（调用方按字段拼界面，一个都不许动）。
REPORT_FIELDS = ["selected", "dropped", "dependencies", "missing_dependencies",
                 "dependency_choices", "blocked_dependencies"]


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


def _type_checking_nodes(tree: ast.Module) -> set[int]:
    """if TYPE_CHECKING: 块里所有节点的 id（这些 import 运行时根本不执行）。"""
    found: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        test = node.test
        name = getattr(test, "id", None) or getattr(test, "attr", None)
        if name != "TYPE_CHECKING":
            continue
        for inner in ast.walk(node):
            found.add(id(inner))
    return found


def _relative_froms(tree: ast.Module) -> list[tuple[int, str, list[str]]]:
    """运行时的相对 import：(level, module, names)。TYPE_CHECKING 块里的不算。"""
    guarded = _type_checking_nodes(tree)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            if id(node) in guarded:
                continue
            out.append((node.level, node.module or "", [alias.name for alias in node.names]))
    return out


def _type_checking_froms(tree: ast.Module) -> list[tuple[int, str, list[str]]]:
    """只出现在 TYPE_CHECKING 块里的相对 import。"""
    guarded = _type_checking_nodes(tree)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1 and id(node) in guarded:
            out.append((node.level, node.module or "", [alias.name for alias in node.names]))
    return out


def _sibling_imports(tree: ast.Module) -> set[str]:
    """同层依赖的边：from . import X 与 from .X import Y 都算。"""
    found = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level != 1:
            continue
        if node.module is None:
            found.update(alias.name for alias in node.names)
        else:
            found.add(node.module.split(".")[0])
    return found


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    iface = {p.stem for p in _py_files(IFACE)}
    assert iface == IFACE_MODULES, (
        "staging/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (iface - IFACE_MODULES, IFACE_MODULES - iface))
    uc = {p.stem for p in _py_files(UC)}
    assert uc == UC_MODULES, (
        "usecases/activation/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (uc - UC_MODULES, UC_MODULES - uc))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(IFACE)) + list(_py_files(UC)) + [FACADE]:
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
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_never_call_open():
    """领域层不许裸 open() —— 读写一律走 files 端口。"""
    offenders = []
    for path in _py_files(UC):
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "open":
                offenders.append("%s: open()" % path.name)
    assert not offenders, "用例层出现裸 open()（应当走端口）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连读/写/建目录/列目录/搬运 = 第二份实现（改一处漏一处）。

    判据抽在 _fs_guard.py（#65 各域共用同一条；各域再各写一份 AST 扫描就会漂移）。
    """
    assert_no_direct_fs_calls(UC, "激活与中转")


def test_usecases_only_touch_pure_modules():
    """用例层只许认识 mods.constants / mods.text / config / 同层兄弟，其余走端口。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1:
            if not module:
                return set(names) <= UC_MODULES
            return module.split(".")[0] in UC_MODULES
        return (level, module) in UC_ALLOWED_MODULES

    offenders = []
    for path in _py_files(UC):
        for level, module, names in _relative_froms(_tree(path)):
            if not allowed(level, module, names):
                offenders.append("%s -> %s（level=%d）" % (path.name, module or "?", level))
    assert not offenders, "用例层 import 了不该认识的东西（应改走端口）：\n  " + "\n  ".join(offenders)


def test_cross_domain_types_are_type_checking_only():
    """库域的类型（ModInfo / PatchRecord）运行时零依赖，只能在 TYPE_CHECKING 下引用。"""
    offenders = []
    for path in _py_files(UC):
        tree = _tree(path)
        for level, module, _names in _relative_froms(tree):
            if module.split(".")[0] == "library":
                offenders.append("%s -> %s（level=%d，运行时会真 import）"
                                 % (path.name, module, level))
        for level, module, _names in _type_checking_froms(tree):
            if (level, module) not in UC_TYPE_ONLY_IMPORTS:
                offenders.append("%s -> %s（level=%d，不在白名单）"
                                 % (path.name, module, level))
    assert not offenders, "跨域类型引用越界：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_adapters_or_facade():
    offenders = []
    for path in _py_files(IFACE):
        tree = _tree(path)
        bad = {module for level, module, _names in _relative_froms(tree)
               if level >= 2 and module.split(".")[0] in {"usecases", "adapters"}}
        if "activation" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["activation"]))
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
    assert not cycles, "staging/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


# ─────────────── ③ 端口实现、组合根、适配器零判断 ───────────────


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
    assert checked >= 8, "端口识别得太少（%d 个）" % checked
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
    """适配器只转发：不许出现领域层的判定/编排函数名，也不许有分支。"""
    tree = _tree(PKG / "adapters" / "activation_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"plan_dependencies", "resolve_active_set", "dependency_note", "unchanged",
              "compose", "read_table", "write_table", "table_path", "cleanup_staging",
              "empty_selection", "find_manual_mods", "same_mod", "import_manual_mods",
              "apply_default_action_states", "stage_and_prepare", "refuse_staging",
              "refuse_clearing", "_is_internal_dependency"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)
    branches = [node for node in ast.walk(tree) if isinstance(node, ast.If)]
    assert not branches, "适配器里出现了 if（判断应留在领域层）"


# ─────────────── ④ 门面：注入 + 同一对象 ───────────────


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = FACADE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_build_ports()" in segment:
                wrappers.add(node.name)
    # 门面包装名与用例层入口的对应（拆包前的旧名 → 现在的实现）
    entries = {
        "stage_and_prepare": "stage_and_prepare",
        "cleanup_staging": "cleanup_staging",
        "plan_dependencies": "plan_dependencies",
        "resolve_active_set": "resolve_active_set",
        "find_manual_mods": "find_manual_mods",
        "import_manual_mods": "import_manual_mods",
        "apply_default_action_states": "apply_default_action_states",
    }
    known = set()
    for path in _py_files(UC):
        for node in _tree(path).body:
            if isinstance(node, ast.FunctionDef) and node.args.args and node.args.args[0].arg == "ports":
                known.add(node.name)
    missing = sorted(f"{wrapper}({fn})" for wrapper, fn in entries.items()
                     if fn not in known or wrapper not in wrappers)
    assert not missing, "这些编排入口没做到「用例层端口化 + 门面注入」：%s" % missing


def test_facade_reexports_the_same_objects():
    """纯数据与纯文本函数是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert activation.LibraryGuardError is uc_guard.LibraryGuardError
    assert activation.CONTROLLER_OWNED_NAMES is uc_models.CONTROLLER_OWNED_NAMES
    assert activation.ActivationReport is uc_models.ActivationReport
    assert activation.MANAGED_DIR_NAME == uc_models.MANAGED_DIR_NAME
    assert activation.dependency_note is uc_dependency.dependency_note
    assert activation._mod_signature is interface_ini.read_namespaces
    order = [item.name for item in dataclasses.fields(activation.ActivationReport)]
    assert order == REPORT_FIELDS, "报告字段被改了（调用方按字段拼界面）：%s" % order
    missing = sorted(name for name in activation.__all__ if not hasattr(activation, name))
    assert not missing, "门面导出了不存在的名字：%s" % missing
    lost = sorted(FACADE_PUBLIC - set(activation.__all__))
    assert not lost, "门面漏掉了必须保持同名的对外符号：%s" % lost
