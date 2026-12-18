# SPDX-License-Identifier: AGPL-3.0-only
"""内置组件（`builtin/` + `usecases/builtin/`）拆完后的**结构守护**（2026-12-12，卡 #34）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `runtime_deps.py` 1192 行 / 33 个顶层定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/builtin/` 里没有 os / subprocess / winreg / urllib；
3. **依赖单向** —— 接口层（`builtin/`）不 import usecases / adapters / 门面；用例层只允许
   import 纯数据（`builtin.constants`）、数据模型（`config`）与同层兄弟；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/builtin_ports.py 实现，
   门面里的每个编排 wrapper 都真的注入了 build_ports()；
5. **门面对外符号还在** —— 5 个生产模块、`scripts/build_deps_bundle.py` 与 10 个测试
   按旧名取用，名字漂移会变成运行时 AttributeError。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import runtime_deps
from endfieldmodcontroller.adapters import builtin_ports as adapters_module
from endfieldmodcontroller.builtin import constants as iface_constants
from endfieldmodcontroller.builtin import files as iface_files
from endfieldmodcontroller.builtin import upstream as iface_upstream
from endfieldmodcontroller.usecases.builtin import catalog as uc_catalog
from endfieldmodcontroller.usecases.builtin import ports as ports_module

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "builtin"
UC = PKG / "usecases" / "builtin"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"archives", "constants", "files", "notes", "offline", "procs", "targets",
                 "upstream", "vcruntime"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"catalog", "install", "orchestrate", "plan", "ports", "report", "streamline"}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许 import 的上层模块：数据模型（config）、纯文案包（messages）、
#: 以及配置域的**中转目录判据**（`usecases/config/staging`：装完 EFMI 要按同一个
#: "生效 EFMI"把中转目录对齐，判据只有一份 —— 这里拿的是那一条，不是另抄一份）。
UC_ALLOWED_MODULES = {(3, "config"), (3, "messages"), (2, "config")}
#: 用例层允许认识的接口层纯数据：只有 `builtin.constants`（仓库名 / 资产模式 / marker 名，零 IO）。
UC_ALLOWED_IFACE = {"constants"}
#: 端口协议名 → 注入载体里的属性名（多词的那个要显式映射）。
PORT_ATTRS = {"VcRuntime": "vc_runtime"}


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
    """(level, module, names)：`from ...builtin import constants` ⇒ (3, "builtin", ["constants"])。"""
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
        "builtin/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/builtin/ 的文件与分层表对不上：多出 %s，缺少 %s"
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
    """用例层只许认识 `config` / `builtin.constants` 与同层兄弟，其余走端口。"""
    #: 唯一放行的兄弟域：配置域的"中转目录 = 生效 EFMI 的 Mods"判据。
    ALLOWED_SIBLING_DOMAINS = {(2, "config"): {"staging"}}

    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1 and not module:
            return set(names) <= UC_MODULES
        sibling = ALLOWED_SIBLING_DOMAINS.get((level, module))
        if sibling is not None:
            return set(names) <= sibling
        if (level, module) in UC_ALLOWED_MODULES:
            return True
        if module == "builtin" and set(names) <= UC_ALLOWED_IFACE:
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
        if "runtime_deps" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["runtime_deps"]))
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
    assert checked >= 11, "端口识别得太少（%d 个）" % checked
    assert not missing, "端口方法没实现（运行时 AttributeError）：\n  " + "\n  ".join(missing)


def test_composition_root_injects_a_full_port_set():
    ports = adapters_module.build_ports()
    for name, protocol in _protocol_classes().items():
        wanted = _methods(protocol)
        if not wanted:
            continue
        attr = PORT_ATTRS.get(name, name.lower())
        actual = getattr(ports, attr, None)
        assert actual is not None, "注入的端口集里没有 %s" % attr
        missing = sorted(item for item in wanted if not hasattr(actual, item))
        assert not missing, "注入的端口缺方法：%s.%s" % (attr, missing)


def test_adapters_hold_no_business_rules():
    """适配器只转发：方法体里不许出现领域层的判定/编排函数名。"""
    tree = _tree(PKG / "adapters" / "builtin_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"points_at_builtin", "auto_update_enabled", "xxmi_target_root",
              "efmi_target_root", "skip_online_check", "needs_download",
              "streamline_download_required", "resolve_builtin_asset", "xxmi_libs_zip",
              "manifest_asset", "streamline_members", "ensure_xxmi", "ensure_xxmi_libs",
              "ensure_efmi", "ensure_eff", "ensure_poser", "ensure_streamline", "ensure_all",
              "deploy_streamline_libs", "builtin_report", "dry_run_results",
              "vc_runtime_result", "vc_runtime_state"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


# ─────────────── ④ 门面 ───────────────


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "runtime_deps.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_build_ports()" in segment:
                wrappers.add(node.name)
    entries = {
        "ensure_xxmi": "ensure_xxmi",
        "ensure_xxmi_libs": "ensure_xxmi_libs",
        "ensure_efmi": "ensure_efmi",
        "ensure_eff": "ensure_eff",
        "ensure_poser": "ensure_poser",
        "ensure_streamline": "ensure_streamline",
        "ensure_all": "ensure_all",
        "deploy_streamline_libs": "deploy_streamline_libs",
        "builtin_report": "builtin_report",
        "dry_run_results": "dry_run_results",
        "vc_runtime_result": "vc_runtime_result",
        "xxmi_target_root": "xxmi_target_root",
        "efmi_target_root": "efmi_target_root",
        "streamline_download_required": "streamline_download_required",
        "_resolve_builtin_asset": "resolve_builtin_asset",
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
    assert runtime_deps.BuiltinResult is uc_catalog.BuiltinResult
    assert runtime_deps._points_at_builtin is uc_catalog.points_at_builtin
    assert runtime_deps._read_marker is iface_files.read_marker
    assert runtime_deps._write_marker is iface_files.write_marker
    assert runtime_deps._latest_release_asset is iface_upstream.latest_release_asset
    assert runtime_deps._streamline_asset is iface_upstream.streamline_asset
    assert runtime_deps.MARKER_NAME == iface_constants.MARKER_NAME
    assert runtime_deps.STREAMLINE_WANTED == iface_constants.STREAMLINE_WANTED
    missing = [name for name in runtime_deps.__all__ if not hasattr(runtime_deps, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_facade_keeps_the_symbols_the_rest_of_the_app_calls():
    """外部按旧名取用的符号一个都不能少（少了就是运行时 AttributeError）。"""
    required = {
        "MARKER_NAME", "XXMI_REPO", "XXMI_LIBS_REPO", "EFMI_REPO", "XXMI_ASSET_PATTERN",
        "XXMI_LIBS_ASSET_PATTERN", "EFMI_ASSET_PATTERN", "_latest_release_asset",
        "_read_marker", "_write_marker", "xxmi_target_root", "efmi_target_root",
        "ensure_xxmi", "ensure_all", "ensure_poser", "deploy_streamline_libs",
        "builtin_report", "dry_run_results", "BuiltinResult", "STREAMLINE_WANTED",
        "POSER_REPO", "POSER_ASSET_PATTERN", "EFF_REPO", "EFF_ASSET_PATTERN",
        "xxmi_launcher_running", "_download_extract",
        "_release_info", "_asset_url", "_streamline_asset", "vc_runtime_result",
        "ensure_streamline", "ensure_eff", "ensure_efmi", "ensure_xxmi_libs", "_note",
    }
    missing = sorted(name for name in required if not hasattr(runtime_deps, name))
    assert not missing, "门面丢了外部在用的符号：%s" % missing
    assert required <= set(runtime_deps.__all__), (
        "这些名字没登记进 __all__：%s" % sorted(required - set(runtime_deps.__all__)))
