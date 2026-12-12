# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 组件（`dlss5/` + `usecases/dlss5/`）拆完后的**结构守护**（2026-12-06，卡 #44）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `dlss5_fetcher.py` 730 行 / 34 个定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/dlss5/` 里没有 os / subprocess / winreg / urllib；
3. **依赖单向** —— 接口层（`dlss5/`）不 import usecases / adapters / 门面；用例层只允许
   import 纯数据（`dlss5.constants`）、纯解析（`version`）、数据模型（`config`）与同层兄弟；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/dlss5_ports.py 实现，
   门面里的每个编排 wrapper 都真的注入了 build_ports()。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import dlss5_fetcher
from endfieldmodcontroller.adapters import dlss5_ports as adapters_module
from endfieldmodcontroller.dlss5 import files as interface_files
from endfieldmodcontroller.usecases.dlss5 import catalog as uc_catalog
from endfieldmodcontroller.usecases.dlss5 import ports as ports_module

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "dlss5"
UC = PKG / "usecases" / "dlss5"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"archives", "constants", "files", "runtime", "sources", "upstream"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"batch", "catalog", "install", "plan", "ports", "state", "versions"}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许 import 的上层模块：纯解析（version）、数据模型（config）、纯文案包（messages）。
UC_ALLOWED_MODULES = {(3, "version"), (3, "config"), (3, "messages")}
#: 用例层允许认识的接口层纯数据：只有 `dlss5.constants`（URL 与变体表，零 IO）。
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
    """(level, module, names)：`from ...dlss5 import constants` ⇒ (3, "dlss5", ["constants"])。"""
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
        "dlss5/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/dlss5/ 的文件与分层表对不上：多出 %s，缺少 %s"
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


def test_usecases_only_touch_pure_modules():
    """用例层只许认识 `version` / `config` / `dlss5.constants` 与同层兄弟，其余走端口。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1 and not module:
            return set(names) <= UC_MODULES
        if (level, module) in UC_ALLOWED_MODULES:
            return True
        if module == "dlss5" and set(names) <= UC_ALLOWED_IFACE:
            return True
        parts = module.split(".")
        if len(parts) > 1 and parts[0] == "dlss5" and parts[1] in UC_ALLOWED_IFACE:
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
        if "dlss5_fetcher" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["dlss5_fetcher"]))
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
    assert not cycles, "dlss5/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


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


def test_adapters_hold_no_business_rules():
    """适配器只转发：方法体里不许出现领域层的判定/编排函数名。"""
    tree = _tree(PKG / "adapters" / "dlss5_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"pick_asset", "up_to_date", "newer_than", "has_architecture",
              "component_state", "component_report", "downloadable_file_names",
              "ensure_all", "check_updates", "version_tuple"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "dlss5_fetcher.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_build_ports()" in segment:
                wrappers.add(node.name)
    # 门面包装名与用例层入口的对应（拆包前的旧名 → 现在的实现）
    entries = {
        "component_report": "component_report",
        "check_updates": "check_updates",
        "install": "install",
        "install_reshade_base": "install_reshade_base",
        "install_dlss5_feed": "install_dlss5_feed",
        "install_immersse": "install_immersse",
        "install_dlssnr_variant": "install_dlssnr_variant",
        "ensure_all": "ensure_all",
        "downloadable_file_names": "downloadable_file_names",
        "dlssnr_variant_component": "dlssnr_variant_component",
    }
    known = set()
    for path in _py_files(UC):
        for node in _tree(path).body:
            if isinstance(node, ast.FunctionDef) and node.args.args and node.args.args[0].arg == "ports":
                known.add(node.name)
    missing = sorted(f"{wrapper}({fn})" for wrapper, fn in entries.items()
                     if fn not in known or wrapper not in wrappers)
    assert not missing, "这些编排入口没做到「用例层端口化 + 门面注入」：%s" % missing
    # `reshade_latest_version` 是**接口层的抓取原语**（含"退回内置基线"的兜底），
    # 用例层不重复实现它；但门面必须经端口取用同一份实现 —— 否则 `updates` 打桩
    # 门面就不再生效，两条更新路径会各读一处。
    assert "reshade_latest_version" in wrappers, "门面没有经端口取用 ReShade 版本号"
    assert ".upstream.reshade_latest_version(" in source, (
        "门面的 reshade_latest_version 必须走端口 upstream.reshade_latest_version")


def test_facade_reexports_the_same_objects():
    """非编排函数/数据是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert dlss5_fetcher.COMPONENTS is uc_catalog.COMPONENTS
    assert dlss5_fetcher._BY_KEY is uc_catalog.BY_KEY
    assert dlss5_fetcher.read_marker is interface_files.read_marker
    missing = [name for name in dlss5_fetcher.__all__ if not hasattr(dlss5_fetcher, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing
