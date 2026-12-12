# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载（`moddownload/` + `usecases/moddl/`）拆完后的**结构守护**（2026-12-12，卡 #45）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `moddl.py` 710 行 / 30 多个定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/moddl/` 里没有 os / subprocess / winreg / urllib，
   也没有裸 `open()`（下载、认文件头、建目录全走端口）；
3. **依赖单向** —— 接口层（`moddownload/`）不 import usecases / adapters / 门面；
   用例层只允许认识 `moddownload.constants`（纯数据），其余一律走端口；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/moddl_ports.py 实现，
   门面里的每个编排 wrapper 都真的注入了 build_ports()。

判据只看**真实文件与 AST**，不看结构树。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import moddl
from endfieldmodcontroller.adapters import moddl_ports as adapters_module
from endfieldmodcontroller.moddownload import constants as iface_constants
from endfieldmodcontroller.usecases.moddl import errors as uc_errors
from endfieldmodcontroller.usecases.moddl import ports as ports_module

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "moddownload"
UC = PKG / "usecases" / "moddl"
FACADE = PKG / "moddl.py"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"constants", "download_file", "gamebanana", "http", "naming", "paths",
                 "sidecar", "sniff"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"download", "errors", "formats", "gamebanana", "models", "ports", "tasks", "urls"}
MAX_LINES = 700
#: 门面上限：它只剩"注入 + 按旧名 re-export"，超过就说明判断又回流了。
FACADE_MAX_LINES = 200
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许认识的接口层模块：只有纯数据（后缀表、magic、香蕉网地址与分类 id、卡死秒数）。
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
    """(level, module, names)：`from ...moddownload import constants` ⇒ (3, "moddownload", [...]）。"""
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
        "moddownload/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/moddl/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(UC)} - UC_MODULES,
           UC_MODULES - {p.stem for p in _py_files(UC)}))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(IFACE)) + list(_py_files(UC)) + [FACADE]:
        lines = len(path.read_text(encoding="utf-8").splitlines())
        limit = FACADE_MAX_LINES if path == FACADE else MAX_LINES
        if lines > limit:
            too_big[path.name] = lines
    assert not too_big, "超过上限，应当继续拆分：%s" % too_big


# ─────────────── ② 红线：领域不摸 OS + 依赖单向 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        bad = _abs_imports(_tree(path)) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_have_no_bare_open():
    """领域层不许自己开文件：认文件头 / 写侧车 / 建目录都要经端口。"""
    offenders = []
    for path in _py_files(UC):
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == "open":
                offenders.append("%s:%d" % (path.name, node.lineno))
    assert not offenders, "用例层出现裸 open()（应改走端口）：\n  " + "\n  ".join(offenders)


def test_usecases_only_touch_pure_interface_data():
    """用例层只许认识 `moddownload.constants` 与同层兄弟，其余走端口。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1 and not module:
            return set(names) <= UC_MODULES
        if level == 1 and module:
            return module in UC_MODULES          # from .errors import X / from .models import Y
        if level == 3 and module in ("moddownload.constants", "messages"):
            return True
        parts = module.split(".")
        return level == 3 and parts[0] == "moddownload" and parts[1] in UC_ALLOWED_IFACE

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
        if "moddl" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["moddl"]))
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
    assert not cycles, "moddownload/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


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


def test_adapters_hold_no_business_rules():
    """适配器只转发：方法体里不许出现领域层的判定/编排函数名。"""
    tree = _tree(PKG / "adapters" / "moddl_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"parse_urls", "file_name_from", "is_extractable", "ensure_known_suffix",
              "resolve_policy", "resolve_target", "split_mod_files", "looks_like_slow",
              "gamebanana_id", "category", "updates", "profile", "summarize"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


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
        "parse_urls": "parse_urls",
        "file_name_from": "file_name_from",
        "ensure_known_suffix": "ensure_known_suffix",
        "download": "download",
        "gamebanana_id": "gamebanana_id",
        "gamebanana_updates": "updates",
        "gamebanana_profile": "profile",
        "download_cover": "download_cover",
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
    assert moddl.EXTRACTABLE_SUFFIXES is iface_constants.EXTRACTABLE_SUFFIXES
    assert moddl.MOD_DOWNLOAD_STALL_SECONDS == iface_constants.MOD_DOWNLOAD_STALL_SECONDS
    assert moddl.GAMEBANANA_ROOT_CATEGORIES is iface_constants.GAMEBANANA_ROOT_CATEGORIES
    assert moddl.GameBananaUnreachable is uc_errors.GameBananaUnreachable
    assert moddl.looks_like_slow is uc_errors.looks_like_slow
    assert moddl.gamebanana_category.__name__ == "category"
    missing = [name for name in moddl.__all__ if not hasattr(moddl, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_facade_keeps_every_name_callers_use():
    """api/mixins/download.py 与 store.py 按名字取用 20+ 处：一个都不许缺。"""
    required = [
        "downloads_dir", "parse_urls", "file_name_from", "unique_path", "suffix_of",
        "is_extractable", "sniff_suffix", "ensure_known_suffix", "looks_like_slow", "download",
        "write_download_info", "summarize", "gamebanana_id", "gamebanana_category",
        "gamebanana_updates", "gamebanana_profile", "split_mod_files", "download_cover",
        "GameBananaUnreachable", "DOWNLOAD_INFO_NAME", "EXTRACTABLE_SUFFIXES",
        "GAMEBANANA_ROOT_CATEGORIES", "MOD_DOWNLOAD_STALL_SECONDS",
    ]
    missing = [name for name in required if not hasattr(moddl, name)]
    assert not missing, "门面弄丢了调用方按名字取用的入口：%s" % missing
