# SPDX-License-Identifier: AGPL-3.0-only
"""依赖清单与下载（`deps/` + `usecases/deps/`）拆完后的**结构守护**（2026-12-12，卡 #43）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `dependencies.py` 768 行 / 十几个顶层定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/deps/` 里没有 os / subprocess / winreg / urllib，也不裸 `open()`；
3. **依赖单向** —— 接口层（`deps/`）不 import usecases / adapters / 门面；用例层只允许
   import 同层兄弟（其余走端口）；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/deps_ports.py 实现，
   门面里的每个编排 wrapper 都真的注入了 build_ports()；
5. **门面对外符号还在** —— 13 个生产模块与 10+ 个测试按旧名取用（`_http_get` /
   `extract_archive` 更是全项目公共原语），名字漂移会变成运行时 AttributeError；
6. **门面够薄** —— `dependencies.py` ≤200 行（只剩 re-export + 注入）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from endfieldmodcontroller import dependencies as facade
from endfieldmodcontroller.adapters import deps_ports as adapters_module
from endfieldmodcontroller.deps import archive as iface_archive
from endfieldmodcontroller.deps import cache_download as iface_cache
from endfieldmodcontroller.deps import constants as iface_constants
from endfieldmodcontroller.deps import http as iface_http
from endfieldmodcontroller.deps import tools_7z as iface_tools
from endfieldmodcontroller.deps import upstream as iface_upstream
from endfieldmodcontroller.usecases.deps import models as uc_models
from endfieldmodcontroller.usecases.deps import paths as uc_paths
from endfieldmodcontroller.usecases.deps import ports as ports_module

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "deps"
UC = PKG / "usecases" / "deps"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"archive", "cache_download", "constants", "http", "install_files",
                 "manifest", "tools_7z", "upstream"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"batch", "missing", "models", "paths", "plan", "ports", "report", "update"}
MAX_LINES = 700
FACADE_MAX_LINES = 200
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}


def _py_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*.py") if p.name != "__init__.py")


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _abs_imports(tree: ast.Module) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found


def _relative_froms(tree: ast.Module) -> list[tuple[int, str, list[str]]]:
    """(level, module, names)：`from ...deps import constants` ⇒ (3, "deps", ["constants"])。"""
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
    assert {p.stem for p in _py_files(IFACE)} == IFACE_MODULES, (
        "deps/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/deps/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(UC)} - UC_MODULES,
           UC_MODULES - {p.stem for p in _py_files(UC)}))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(IFACE)) + list(_py_files(UC)):
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > MAX_LINES:
            too_big[path.name] = lines
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)


def test_facade_stays_thin():
    lines = len((PKG / "dependencies.py").read_text(encoding="utf-8").splitlines())
    assert lines <= FACADE_MAX_LINES, (
        "门面 `dependencies.py` 涨到 %d 行（上限 %d）：编排与判断应当留在 usecases/deps/"
        % (lines, FACADE_MAX_LINES))


# ─────────────── ② 红线：领域不摸 OS + 依赖单向 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        tree = _tree(path)
        bad = _abs_imports(tree) & FORBIDDEN_OS
        naked_open = [node.lineno for node in ast.walk(tree)
                      if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                      and node.func.id == "open"]
        if bad or naked_open:
            offenders.append("%s: os=%s open@%s" % (path.name, sorted(bad), naked_open))
    assert not offenders, "用例层出现 OS 依赖 / 裸 open（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连读/写/建目录/列目录/搬运 = 第二份实现（改一处漏一处）。

    判据抽在 _fs_guard.py（#65 各域共用同一条；各域再各写一份 AST 扫描就会漂移）。
    """
    assert_no_direct_fs_calls(UC, "依赖清单与下载")


def test_usecases_only_touch_siblings():
    """用例层只许认识同层兄弟与纯文案包（messages），其余（文件、网络、库域查询）一律走端口。"""
    offenders = []
    for path in _py_files(UC):
        for level, module, names in _relative_froms(_tree(path)):
            if level == 1 and not module and set(names) <= UC_MODULES:
                continue
            if (level, module) == (3, "messages"):
                continue
            offenders.append("%s -> %s（level=%d）" % (path.name, module or "?", level))
    assert not offenders, "用例层 import 了不该认识的东西（应改走端口）：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_adapters_or_facade():
    offenders = []
    for path in _py_files(IFACE):
        tree = _tree(path)
        bad = {module for level, module, _names in _relative_froms(tree)
               if level >= 2 and module.split(".")[0] in {"usecases", "adapters", "dependencies"}}
        if "dependencies" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["dependencies"]))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def test_packages_are_acyclic():
    for directory in (IFACE, UC):
        graph = {p.stem: _sibling_imports(_tree(p)) for p in _py_files(directory)}
        cycles = _cycles(graph)
        assert not cycles, "%s 里出现了循环依赖：\n  %s" % (directory.name, "\n  ".join(cycles))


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
    assert checked >= 3, "端口识别得太少（%d 个）" % checked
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
    """适配器只转发：方法体里不许出现领域层的判定/编排函数名。"""
    tree = _tree(PKG / "adapters" / "deps_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"safe_install_dir", "install_dir_looks_valid", "is_up_to_date", "skip_message",
              "dry_run_status", "is_supported_source", "previous_version", "update_dependency",
              "update_all", "select_missing_dependencies", "dependency_report", "load_manifest",
              "run_batch_with_retry"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


# ─────────────── ④ 门面注入与导出 ───────────────


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "dependencies.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_build_ports()" in segment:
                wrappers.add(node.name)
    # 门面包装名与用例层入口的对应（拆包前的旧名 → 现在的实现）
    entries = {
        "load_manifest": "load_manifest",
        "update_dependency": "update_dependency",
        "update_all": "update_all",
        "dependency_report": "dependency_report",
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
    assert facade.DependencySpec is uc_models.DependencySpec
    assert facade.UpdateResult is uc_models.UpdateResult
    assert facade._http_get is iface_http.http_get
    assert facade._fetch_json is iface_http.fetch_json
    assert facade._download is iface_cache.download
    assert facade.extract_archive is iface_archive.extract_archive
    assert facade._latest_gamebanana_file is iface_upstream.latest_gamebanana_file
    assert facade.find_archive_tool is iface_tools.find_archive_tool
    assert facade._safe_install_dir is uc_paths.safe_install_dir
    assert facade.DEFAULT_TIMEOUT == iface_constants.DEFAULT_TIMEOUT
    assert facade.USER_AGENT == iface_constants.USER_AGENT
    missing = [name for name in facade.__all__ if not hasattr(facade, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_facade_keeps_the_symbols_the_rest_of_the_app_calls():
    """外部按旧名取用的符号一个都不能少（少了就是运行时 AttributeError）。"""
    required = {
        "_http_get", "_http_get_legacy", "_fetch_json", "_cache_dir", "_download",
        "_latest_gamebanana_file", "_sha256_file", "load_manifest",
        "select_missing_dependencies", "update_dependency", "update_all",
        "dependency_report", "run_batch_with_retry", "install_from_archive",
        "extract_archive", "find_archive_tool", "_safe_install_dir",
        "_install_dir_looks_valid", "DependencySpec", "UpdateResult",
        "MAX_BATCH_RETRIES", "DEFAULT_TIMEOUT", "USER_AGENT",
    }
    missing = sorted(name for name in required if not hasattr(facade, name))
    assert not missing, "门面丢了外部在用的符号：%s" % missing
    assert required <= set(facade.__all__), (
        "这些名字没登记进 __all__：%s" % sorted(required - set(facade.__all__)))
