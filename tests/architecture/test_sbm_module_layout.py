# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇（`sbm/` + `usecases/sbm/`）拆完后的**结构守护**（2026-12-12，卡 #37）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `secondary_motion.py` 825 行 / 一个文件里
   既有 IO 又有判断、还有两种注入形态，结构树上的「模块」只是行号区间；
2. **领域不摸 OS** —— `usecases/sbm/` 里没有 os / subprocess / winreg / urllib，也不裸 `open()`；
3. **依赖单向** —— 接口层（`sbm/`）不 import usecases / adapters / 门面；用例层只允许
   import 纯数据（`sbm.constants`）、数据模型（`config`）与同层兄弟；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/sbm_ports.py 实现，
   门面里的每个编排 wrapper 都真的注入了 build_ports()。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import secondary_motion
from endfieldmodcontroller.adapters import sbm_ports as adapters_module
from endfieldmodcontroller.sbm import constants as iface_constants
from endfieldmodcontroller.usecases.sbm import models as uc_models
from endfieldmodcontroller.usecases.sbm import ports as ports_module

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "sbm"
UC = PKG / "usecases" / "sbm"

#: 接口层文件（怎么动手）
IFACE_MODULES = {
    "archives", "constants", "files", "inject", "layout", "originals", "payload",
    "procs", "state",
}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {
    "data", "deploy", "inject", "manager", "models", "pack", "ports", "remove",
    "status", "version",
}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许 import 的上层模块：数据模型（config）、文案包（messages）。
UC_ALLOWED_MODULES = {(3, "config"), (3, "messages")}
#: 用例层允许认识的接口层纯数据：只有 `sbm.constants`（零 IO）。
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


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    assert {p.stem for p in _py_files(IFACE)} == IFACE_MODULES, (
        "sbm/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/sbm/ 的文件与分层表对不上：多出 %s，缺少 %s"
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
    """门面只做 re-export + 注入（≤200 行）；长出判断就说明又写回门面了。"""
    lines = len((PKG / "secondary_motion.py").read_text(encoding="utf-8").splitlines())
    assert lines <= 200, "门面 %d 行，超过 200 —— 逻辑应当回到 usecases/sbm" % lines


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


def test_usecases_only_touch_pure_modules():
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1 and not module:
            return set(names) <= UC_MODULES
        if (level, module) in UC_ALLOWED_MODULES:
            return True
        if module == "sbm" and set(names) <= UC_ALLOWED_IFACE:
            return True
        parts = module.split(".")
        if len(parts) > 1 and parts[0] == "sbm" and parts[1] in UC_ALLOWED_IFACE:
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
        if "secondary_motion" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["secondary_motion"]))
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
    assert not cycles, "sbm/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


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
        assert not missing, "注入的端口缺方法：%s.%s" % (name.lower(), missing)


def test_adapters_hold_no_business_rules():
    """适配器只转发：方法体里不许出现领域层的判定/编排函数名。"""
    tree = _tree(PKG / "adapters" / "sbm_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"describe_status", "plugin_status_of", "ensure_plugin_data",
              "ensure_manager_settings", "inject_once_if_running", "run_injection",
              "injection_state", "other_plugin_dlls"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "secondary_motion.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_build_ports()" in segment:
                wrappers.add(node.name)
    entries = {
        "status": "build",
        "ensure_injection": "ensure_all",
        "start_injection": "start_injection",
        "inject_once": "inject_once_if_running",
        "remove_injection": "remove",
        "ensure_manager_settings": "ensure_manager_settings",
        "launch_manager": "launch",
        "import_pack": "import_pack",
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
    from endfieldmodcontroller import sbm_sources

    assert secondary_motion.PLUGIN_NAME is sbm_sources.PLUGIN_NAME
    assert secondary_motion.PROXY_NAMES is iface_constants.PROXY_NAMES
    assert secondary_motion.PROXY_MAX_SIZE == iface_constants.PROXY_MAX_SIZE
    missing = [name for name in secondary_motion.__all__ if not hasattr(secondary_motion, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


# ─────────────── ④ 本卡的行为契约（结构侧） ───────────────


def test_injection_waits_for_il2cpp_before_injecting():
    """注入顺序：必须先等 `GameAssembly.dll` —— 解析不到 IL2CPP 就 DISABLED_SAFE 且不重试。"""
    source = (UC / "inject.py").read_text(encoding="utf-8")
    order = source.find("wait_for_module")
    inject = source.find("inject_dll")
    assert order != -1 and inject != -1, "用例层注入链缺关键步骤"
    assert order < inject, "必须先等 GameAssembly.dll 再 LoadLibraryW（顺序反了插件会自我禁用）"


def test_only_one_deploy_entry():
    """部署只有一处（`usecases/sbm/deploy.py`）：调用方不许自己再铺一遍 sbm.dll。"""
    importers = (PKG / "launch" / "importers.py").read_text(encoding="utf-8")
    assert "ensure_extra_library_dll" not in importers, "launch/importers 还在单独部署乳摇 DLL"
    assert "sbm_setting" not in (PKG / "launch" / "dlss5_targets.py").read_text(encoding="utf-8"), (
        "注入库还在列乳摇（应当只剩控制器直接注入）")


def test_status_fields_keep_legacy_names():
    """状态字段保留旧名（界面与自检按名取用），injected 语义改成「本次已注入」。"""
    source = (UC / "status.py").read_text(encoding="utf-8")
    for name in ('"mode"', '"injected"', '"dll_path"', '"dll_exists"', '"plugin_exists"',
                 '"data_ready"', '"runtime"', '"log_tail"', '"proxies"', '"loader_owner"',
                 '"other_plugins"'):
        assert name in source, "状态里丢了旧字段名：%s" % name
    assert "injection" in source and "plugin" in source, "状态里没有新增的注入结果/插件自报"


def test_disabled_loader_proxies_are_not_deployed():
    """随包两个 loader proxy **不删、也不再部署**（它们是 baseline 判"这份是不是我们铺的"的样本）。"""
    layout = (IFACE / "layout.py").read_text(encoding="utf-8")
    deploy = (UC / "deploy.py").read_text(encoding="utf-8")
    assert "PROXY_NAMES" in layout, "布局里没有 proxy 名单（识别/还原要用）"
    assert "d3dcompiler_47" not in deploy and "PROXY_NAMES" not in deploy, (
        "部署又去铺 loader proxy 了（本卡只保留了控制器直接注入）")
    remove = (UC / "remove.py").read_text(encoding="utf-8")
    assert "PROXY_NAMES" in remove, "卸载的 loader 护栏丢了"


def test_status_message_is_three_level():
    """三级文案（注入失败 / 注入成功但 DISABLED_SAFE / HOOKS_INSTALLED）只有一处判定。"""
    failed = uc_models.describe_status(
        switch_on=True, dll_present=True, data_ready=True,
        outcome=uc_models.InjectionOutcome(False, uc_models.RESULT_FAILED, "OpenProcess failed"),
        plugin=None)
    assert failed[0] is False and "注入失败" in failed[1]
    disabled = uc_models.describe_status(
        switch_on=True, dll_present=True, data_ready=True,
        outcome=uc_models.InjectionOutcome(False, uc_models.RESULT_DISABLED_SAFE),
        plugin=uc_models.PluginState(status=uc_models.STATUS_DISABLED))
    assert disabled[0] is False and "DISABLED_SAFE" in disabled[1]
    hooks = uc_models.describe_status(
        switch_on=True, dll_present=True, data_ready=True,
        outcome=uc_models.InjectionOutcome(True, uc_models.RESULT_OK, plugin_status="HOOKS_INSTALLED"),
        plugin=uc_models.PluginState(status=uc_models.STATUS_HOOKS))
    assert hooks[0] is True and "HOOKS_INSTALLED" in hooks[1]
