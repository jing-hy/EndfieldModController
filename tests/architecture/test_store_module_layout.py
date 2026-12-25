# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 商城（`store/` + `usecases/store/`）拆完后的**结构守护**（2026-12-08，卡 #32）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `modstore.py` 1356 行 / 一个文件装下目录、搜索、
   分类、详情、索引、图片准备，评审与单测都落不到具体职责上；
2. **领域不摸 OS** —— `usecases/store/` 里没有 os / subprocess / winreg / urllib；
3. **依赖单向** —— 接口层（`store/`）不 import usecases / adapters / 门面；用例层只允许
   import 纯数据（`store.constants`）、异常定义（`store.errors`）与纯路径推导（`store.paths`），
   其余一律走端口；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/store_ports.py 实现，
   门面里的每个编排 wrapper 都真的注入了 `_PORTS()`；
5. **共享对象不变** —— `modstore._SERVER` / `_IMAGE_SLOTS` / `_image_get` / `_INDEX_LOCK`
   与实现侧是**同一对象**：头像下载（`character_avatars`）与商城图片共用同一道 6 路闸门，
   换成新对象就等于把并发上限悄悄翻倍（2026-11-14 实测那样会让整批图全部失败）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import character_avatars, modstore
from endfieldmodcontroller.adapters import store_ports as adapters_module
from endfieldmodcontroller.store import errors as store_errors
from endfieldmodcontroller.store import images as store_images
from endfieldmodcontroller.usecases.store import index as uc_index
from endfieldmodcontroller.usecases.store import ports as ports_module

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
STORE = PKG / "store"
UC = PKG / "usecases" / "store"

#: 接口层文件（怎么动手）
STORE_MODULES = {"cache", "constants", "errors", "http", "paths", "images"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"catalog", "categories", "compat", "detail", "images", "index", "installed",
              "names", "ports", "records", "updates"}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许 import 的接口层模块（纯数据 / 异常定义 / 纯路径推导，都不碰 IO）。
UC_ALLOWED_STORE = {"constants", "errors", "paths"}
#: 门面 wrapper → 用例层入口（拆包前的旧名 → 现在的实现）。
FACADE_ENTRIES = {
    "list_mods": ("catalog", "list_mods"),
    "list_recent": ("catalog", "list_recent"),
    "search": ("catalog", "search"),
    "categories": ("categories", "categories"),
    "load_categories": ("categories", "load_categories"),
    "detail": ("detail", "detail"),
    "prepare_images": ("images", "prepare_images"),
    "load_index": ("index", "load_index"),
    "index_age": ("index", "index_age"),
    "build_index": ("index", "build_index"),
    "ensure_index": ("index", "ensure_index"),
    "head_refresh": ("index", "head_refresh"),
    "chinese_character": ("names", "chinese_character"),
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


def _relative_froms(tree: ast.Module) -> list[tuple[int, str]]:
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            out.append((node.level, node.module or ""))
    return out


def _sibling_imports(tree: ast.Module) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
            found.update(alias.name for alias in node.names)
    return found


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    files = {p.stem for p in _py_files(STORE)}
    assert files == STORE_MODULES, (
        "store/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (files - STORE_MODULES, STORE_MODULES - files))
    files = {p.stem for p in _py_files(UC)}
    assert files == UC_MODULES, (
        "usecases/store/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (files - UC_MODULES, UC_MODULES - files))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(STORE)) + list(_py_files(UC)):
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


def test_usecases_only_touch_pure_store_modules():
    """用例层只许认识 `store.constants` / `store.errors` / `store.paths`，其余走端口。"""
    offenders = []
    for path in _py_files(UC):
        for level, module in _relative_froms(_tree(path)):
            if level != 3 or not module.startswith("store."):
                continue
            sub = module.split(".")[1]
            if sub not in UC_ALLOWED_STORE:
                offenders.append("%s -> %s" % (path.name, module))
    assert not offenders, "用例层 import 了接口层实现（应改走端口）：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_adapters_or_facade():
    offenders = []
    for path in _py_files(STORE):
        tree = _tree(path)
        bad = {module for level, module in _relative_froms(tree)
               if level >= 2 and module.split(".")[0] in {"usecases", "adapters"}}
        if "modstore" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["modstore"]))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def test_interface_package_is_acyclic():
    graph = {p.stem: _sibling_imports(_tree(p)) for p in _py_files(STORE)}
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
    assert not cycles, "store/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


# ─────────────── ③ 端口实现与组合根 ───────────────


def _protocol_classes() -> dict[str, type]:
    return {name: value for name, value in vars(ports_module).items()
            if isinstance(value, type) and getattr(value, "_is_protocol", False)}


def _methods(cls: type) -> set[str]:
    return {name for name, value in vars(cls).items()
            if not name.startswith("_") and callable(value)}


def test_ports_container_declares_exactly_the_five_capabilities():
    container = ports_module.Ports
    hints = getattr(container, "__annotations__", {})
    assert set(hints) == {"http", "files", "images", "aliases", "tasks"}, (
        "端口容器变了：%s（组合根与假端口都按这五个注入）" % sorted(hints))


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
    """适配器只转发：方法体里不许出现领域层的判定函数名。"""
    tree = _tree(PKG / "adapters" / "store_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    banned = {"merge_index_items", "build_index", "ensure_index", "head_refresh",
              "compare_updates", "normalize", "index_state"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


# ─────────────── ④ 门面：注入、同对象、兼容面 ───────────────


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "modstore.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_PORTS()" in segment:
                wrappers.add(node.name)
    known: dict[str, set[str]] = {}
    for module in UC_MODULES:
        entries = set()
        for node in _tree(UC / f"{module}.py").body:
            if isinstance(node, ast.FunctionDef) and node.args.args \
                    and node.args.args[0].arg == "ports":
                entries.add(node.name)
        known[module] = entries
    missing = sorted(
        "%s(%s.%s)" % (wrapper, module, fn)
        for wrapper, (module, fn) in FACADE_ENTRIES.items()
        if fn not in known.get(module, set()) or wrapper not in wrappers)
    assert not missing, "这些编排入口没做到「用例层端口化 + 门面注入」：%s" % missing


def test_normalize_takes_the_injected_character_resolver():
    """`normalize` 是纯函数，但角色中文名要靠端口 —— 必须由门面注入，而不是自己去 import 角色表。"""
    source = (PKG / "modstore.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrapper = next(node for node in tree.body
                   if isinstance(node, ast.FunctionDef) and node.name == "normalize")
    segment = ast.get_source_segment(source, wrapper) or ""
    assert "_PORTS()" in segment and "character_zh" in segment
    normalize = next(node for node in _tree(UC / "records.py").body
                     if isinstance(node, ast.FunctionDef) and node.name == "normalize")
    assert "character_zh" in {arg.arg for arg in normalize.args.kwonlyargs}


def test_facade_reexports_the_same_objects():
    """非编排函数／共享状态是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert modstore._SERVER is store_images._SERVER
    assert modstore._IMAGE_SLOTS is store_images._IMAGE_SLOTS
    assert modstore._image_get is store_images.image_get
    assert modstore._INDEX_LOCK is uc_index._INDEX_LOCK
    assert modstore.StoreBadRequest is store_errors.StoreBadRequest
    assert modstore.StoreUnreachable is store_errors.StoreUnreachable
    missing = [name for name in modstore.__all__ if not hasattr(modstore, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_image_gate_is_shared_with_the_character_avatars():
    """头像与商城图片**共用同一道闸门**（换成两个信号量 = 并发翻倍 = 整批失败）。"""
    assert character_avatars.modstore is modstore, "头像下载拿到的必须是这个门面模块"
    avatars = (PKG / "character_avatars.py").read_text(encoding="utf-8")
    assert "modstore._IMAGE_SLOTS" in avatars, "头像下载没走商城那道全局闸门"
    assert "modstore._image_get" in avatars, "头像下载没复用商城的长连接取图"
    assert modstore._IMAGE_SLOTS is store_images._IMAGE_SLOTS, (
        "门面把闸门换成了新对象 —— 头像与商城图片就不再共用同一道 6 路上限")
