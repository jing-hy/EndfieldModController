# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃取证（crash/ + usecases/crash/）拆完后的**结构守护**（2026-12-06，卡 #25）。

拆包拿到的四条性质，靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 crashwatch.py 3461 行 / 90 个定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— usecases/crash/ 里没有 open / subprocess / winreg / urllib；
3. **依赖单向** —— 接口层（crash/）不 import usecases / adapters / 门面；用例层不 import
   crash/（唯一例外是纯数据的 crash.constants）；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/crash_ports.py 实现，
   门面里的每个编排 wrapper 都真的注入了 build_ports()。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import crashwatch
from endfieldmodcontroller.adapters import crash_ports as adapters_module
from endfieldmodcontroller.crash import constants as crash_constants
from endfieldmodcontroller.usecases.crash import ports as ports_module
from endfieldmodcontroller.usecases.crash import verdict as uc_verdict
from endfieldmodcontroller.usecases.crash import watch_state as uc_watch_state

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
CRASH = PKG / "crash"
UC = PKG / "usecases" / "crash"

#: 接口层文件（读/写原语与观测整装）
CRASH_MODULES = {
    "addon_log", "advice", "bundle_env", "bundle_game", "bundle_side", "bundle_zip",
    "constants", "crashsight", "crt_dialog", "diag_files", "dlss5_record",
    "game_errors", "launch_failures", "log", "memory_store", "nr", "paths",
    "player_log", "procs", "proven", "samples", "snapshot", "staging", "streamline",
    "timeline", "wer",
}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {
    "advice", "bundle", "classify", "evidence", "forensics", "launch_failures",
    "memory", "ports", "report", "report_text", "risks", "verdict", "watch", "watch_state",
}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib", "shutil"}
#: 用例层**不许直接碰文件系统**的调用名（读写、建目录、列目录都算「怎么动手」）。
#: 端口（ports.reports / ports.memory / ports.failures / ports.evidence）已经覆盖这些动作，
#: 领域里再写一遍 = 同一段逻辑两份实现（2026-12-12 整体审核在 bundle/memory/report/
#: launch_failures/evidence 五个文件里各抓到一处）。
FORBIDDEN_FS_CALLS = {
    "write_text", "write_bytes", "read_text", "read_bytes", "open",
    "mkdir", "iterdir", "glob", "rglob", "unlink", "rmdir",
    "make_zip", "make_archive", "copy2", "copyfile", "copytree",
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


def _relative_imports(tree: ast.Module) -> set[str]:
    """相对 import 的**完整模块名**（`from ...crash import constants` ⇒ crash.constants）。"""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1 and node.module:
            found.add(node.module)
    return found


def _sibling_imports(tree: ast.Module) -> set[str]:
    """同包兄弟（`from . import x`）。"""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
            found.update(alias.name for alias in node.names)
    return found


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    assert {p.stem for p in _py_files(CRASH)} == CRASH_MODULES, (
        "crash/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(CRASH)} - CRASH_MODULES,
           CRASH_MODULES - {p.stem for p in _py_files(CRASH)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(CRASH)) + list(_py_files(UC)):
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
    """用例层只经端口碰文件系统 —— 直连读写 = 第二份实现（改一处漏一处）。

    `x.write_text(...)` / `Path(...).mkdir()` 这类调用本身不 import 任何东西，
    上面那条 OS 依赖检查看不见它们；但领域层自己写盘，就是把「怎么动手」搬回了领域。
    """
    offenders = []
    for path in _py_files(UC):
        for node in ast.walk(_tree(path)):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if name not in FORBIDDEN_FS_CALLS:
                continue
            owner = ast.unparse(func.value) if isinstance(func, ast.Attribute) else ""
            if owner.startswith("ports"):
                continue
            offenders.append("%s:%d %s" % (path.name, node.lineno, ast.unparse(node)[:70]))
    assert not offenders, (
        "用例层绕过端口直接碰文件系统（应当加到 ports.py 并由 adapters 实现）：\n  "
        + "\n  ".join(offenders))


def _relative_froms(tree: ast.Module) -> list[tuple[str, list[str]]]:
    """(module, 名字列表)：`from ...crash import constants` ⇒ ("crash", ["constants"])。"""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            out.append((node.module or "", [alias.name for alias in node.names]))
    return out


def test_usecases_only_touch_crash_constants():
    """用例层不 import crash/ 的实现模块（纯数据的 constants 是唯一例外）。"""
    offenders = []
    for path in _py_files(UC):
        for module, names in _relative_froms(_tree(path)):
            if module == "crash" and set(names) <= {"constants"}:
                continue
            if module.startswith("crash"):
                offenders.append("%s -> %s" % (path.name, module))
    assert not offenders, "用例层 import 了接口层实现：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_or_facade():
    offenders = []
    for path in _py_files(CRASH):
        tree = _tree(path)
        bad = {module for module, _names in _relative_froms(tree)
               if module.startswith(("usecases", "adapters"))}
        if "crashwatch" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["crashwatch"]))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def test_interface_package_is_acyclic():
    graph = {p.stem: _sibling_imports(_tree(p)) for p in _py_files(CRASH)}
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
    assert not cycles, "crash/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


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
        assert not missing, "注入的端口缺方法：%s.%s" % (name, missing)


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    tree = _tree(PKG / "crashwatch.py")
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            source = ast.get_source_segment((PKG / "crashwatch.py").read_text(encoding="utf-8"), node) or ""
            if "_build_ports()" in source:
                wrappers.add(node.name)
    expected = set()
    for path in _py_files(UC):
        for node in _tree(path).body:
            if isinstance(node, ast.FunctionDef) and node.args.args and node.args.args[0].arg == "ports":
                expected.add(node.name)
    missing = expected - wrappers
    assert not missing, "这些编排函数门面没注入端口：%s" % sorted(missing)


def test_facade_reexports_the_same_objects():
    """非编排函数是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert crashwatch.is_crash is uc_verdict.is_crash
    assert crashwatch.same_combo is uc_verdict.same_combo
    assert crashwatch._WATCH is uc_watch_state._WATCH
    assert crashwatch.CRASH_MEMORY_LIMIT == crash_constants.CRASH_MEMORY_LIMIT
    missing = [name for name in crashwatch.__all__ if not hasattr(crashwatch, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing
