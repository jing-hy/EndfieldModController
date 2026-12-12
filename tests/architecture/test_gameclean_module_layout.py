# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录审计与还原（`game_clean.py` + `gameclean/` + `usecases/gameclean/`）拆完后的
**独立结构守护**（2026-12-08 · 卡 #33）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 拆前 `game_clean.py` 1297 行，结构树上的
   「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/gameclean/` 里没有 os / subprocess / winreg / urllib；
3. **依赖单向** —— 接口层（`gameclean/`）不 import usecases / adapters / 门面；用例层
   只允许 import 纯数据（`gameclean.constants`）与同层兄弟；
4. **端口与组合根** —— ports.py 声明的每个方法都由 `adapters/gameclean_ports.py` 实现，
   门面的每个编排 wrapper 都真的注入了端口；
5. **门面打桩点仍然生效**（这是既有测试的命门，反向验证过的）：
   `_game_running` / `audit` / `backup_and_clean` / `list_backups`；
6. **导出完整** —— 拆包前的名字一个不少（调用点按名字取用，少一个就是 AttributeError）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace

from endfieldmodcontroller import game_clean, reshade_integration
from endfieldmodcontroller.adapters import gameclean_ports as adapters_module
from endfieldmodcontroller.gameclean import constants as iface_constants
from endfieldmodcontroller.gameclean import files as iface_files
from endfieldmodcontroller.usecases.gameclean import models as uc_models
from endfieldmodcontroller.usecases.gameclean import paths as uc_paths
from endfieldmodcontroller.usecases.gameclean import ports as ports_module

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "gameclean"
UC = PKG / "usecases" / "gameclean"

#: 接口层文件（怎么动手）。
IFACE_MODULES = {"constants", "files"}
#: 用例层文件（顺序 + 判断）。
UC_MODULES = {"backups", "clean", "models", "paths", "ports", "prelaunch",
              "restore", "rules", "scan"}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许认识的上层模块：数据模型（config）。
UC_ALLOWED_MODULES = {(2, "config"), (3, "messages")}
#: 用例层允许认识的接口层模块：**纯数据**（constants）。
UC_ALLOWED_IFACE = {"constants"}

#: 拆包前的公开面（快照）：这些名字一旦消失就是运行时 AttributeError。
LEGACY_EXPORTS = {
    "BACKUP_DIR_NAME", "MANIFEST_NAME", "PLUGIN_DATA_DIRS", "POSER_DATA_PATHS",
    "USER_CONFIG_PATHS", "USER_CONFIG_PATHS_LOWER", "RESHADE_MARKERS", "DLSS5_ONLY_LIBS",
    "NEW_NVNGX_SIZES", "CATEGORY_LABELS", "GAME_BUNDLED_SYSTEM_MODULES",
    "_GAME_BUNDLED_LOWER", "Log", "Finding", "audit", "injection_snapshot",
    "backup_and_clean", "quarantine_injector", "auto_clean_before_launch",
    "list_backups", "backup_files", "restore", "backup_root", "_game_running",
    "_log", "_sha256", "_relative_label", "_normalize_relative", "_looks_like_reshade_payload",
    "_candidate_snapshot_entry", "_baseline_entry", "_matches_baseline",
    "_may_be_game_bundled", "_stamp", "_copy_tree", "_move_finding",
    "_restore_system_module", "reshade_integration",
}

#: 门面 wrapper → 用例层函数（必须真的注入了端口）。
ENTRIES = {
    "audit": "audit",
    "injection_snapshot": "injection_snapshot",
    "backup_and_clean": "backup_and_clean",
    "quarantine_injector": "quarantine_injector",
    "auto_clean_before_launch": "auto_clean_before_launch",
    "list_backups": "list_backups",
    "backup_files": "backup_files",
    "restore": "restore",
}

#: 适配器里绝不该出现的判定/编排函数名（出现 = 业务规则回流到接口层）。
ADAPTER_BANNED = {
    "audit", "injection_snapshot", "backup_and_clean", "quarantine_injector",
    "auto_clean_before_launch", "list_backups", "backup_files", "restore",
    "loader_proxy_verdict", "may_be_game_bundled", "is_user_config",
    "plugin_item_category", "backup_kind", "is_restorable_kind", "reshade_marker_allowed",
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
    actual_iface = {p.stem for p in _py_files(IFACE)}
    assert actual_iface == IFACE_MODULES, (
        "gameclean/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (actual_iface - IFACE_MODULES, IFACE_MODULES - actual_iface))
    actual_uc = {p.stem for p in _py_files(UC)}
    assert actual_uc == UC_MODULES, (
        "usecases/gameclean/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (actual_uc - UC_MODULES, UC_MODULES - actual_uc))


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
    assert not offenders, (
        "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders))


def test_usecases_only_touch_pure_modules():
    """用例层只许认识 config（数据模型）/ gameclean.constants（纯数据）与同层兄弟。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1:
            # `from . import ports` 与 `from .ports import Ports` 都只是同层兄弟
            return module in UC_MODULES if module else set(names) <= UC_MODULES
        if (level, module) in UC_ALLOWED_MODULES:
            return True
        if module == "gameclean" and set(names) <= UC_ALLOWED_IFACE:
            return True
        parts = module.split(".")
        if len(parts) > 1 and parts[0] == "gameclean" and parts[1] in UC_ALLOWED_IFACE:
            return True
        return False

    offenders = []
    for path in _py_files(UC):
        for level, module, names in _relative_froms(_tree(path)):
            if not allowed(level, module, names):
                offenders.append("%s -> %s（level=%d）" % (path.name, module or "?", level))
    assert not offenders, (
        "用例层 import 了不该认识的东西（应改走端口）：\n  " + "\n  ".join(offenders))


def test_interface_does_not_import_usecases_adapters_or_facade():
    offenders = []
    for path in _py_files(IFACE):
        tree = _tree(path)
        bad = {module for level, module, _names in _relative_froms(tree)
               if level >= 2 and module.split(".")[0] in {"usecases", "adapters"}}
        if "game_clean" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["game_clean"]))
    assert not offenders, (
        "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders))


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
    assert not cycles, (
        "gameclean/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles))))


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
    assert not missing, (
        "端口方法没实现（运行时 AttributeError）：\n  " + "\n  ".join(missing))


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
    tree = _tree(PKG / "adapters" / "gameclean_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert not (names & ADAPTER_BANNED), "适配器里出现了业务判断：%s" % sorted(names & ADAPTER_BANNED)


def test_adapters_do_not_import_usecases():
    """接口不驱动用例（Protocol 是结构化的，不需要认识它）。"""
    offenders = [module for _level, module, _names in _relative_froms(
        _tree(PKG / "adapters" / "gameclean_ports.py")) if module.split(".")[0] == "usecases"]
    assert not offenders, "适配器反向依赖了用例层：%s" % offenders


# ─────────────── ④ 门面：注入、导出、打桩点 ───────────────


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "game_clean.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_ports()" in segment:
                wrappers.add(node.name)
    known = set()
    for path in _py_files(UC):
        for node in _tree(path).body:
            if (isinstance(node, ast.FunctionDef) and node.args.args
                    and node.args.args[0].arg == "ports"):
                known.add(node.name)
    missing = sorted("%s(%s)" % (wrapper, fn) for wrapper, fn in ENTRIES.items()
                     if fn not in known or wrapper not in wrappers)
    assert not missing, "这些编排入口没做到「用例层端口化 + 门面注入」：%s" % missing


def test_facade_keeps_every_legacy_name():
    """30 多个调用点按名字取用 —— 少一个就是运行时 AttributeError。"""
    missing = sorted(name for name in LEGACY_EXPORTS if not hasattr(game_clean, name))
    assert not missing, "门面丢了拆包前的名字：%s" % missing


def test_facade_all_names_resolve():
    missing = [name for name in game_clean.__all__ if not hasattr(game_clean, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_facade_reexports_the_same_objects():
    """非编排函数/数据是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert game_clean.BACKUP_DIR_NAME is iface_constants.BACKUP_DIR_NAME
    assert game_clean.RESHADE_MARKERS is iface_constants.RESHADE_MARKERS
    assert game_clean.GAME_BUNDLED_SYSTEM_MODULES is iface_constants.GAME_BUNDLED_SYSTEM_MODULES
    assert game_clean.Finding is uc_models.Finding
    assert game_clean.backup_root is uc_paths.backup_root
    assert game_clean._sha256 is iface_files.sha256
    assert game_clean.reshade_integration is reshade_integration


def test_game_running_patch_point_reaches_the_ports(monkeypatch):
    """`game_clean._game_running` 是既有测试的打桩点：注入的会话必须用它。"""
    monkeypatch.setattr(game_clean, "_game_running", lambda: True)
    assert game_clean._ports().processes.game_running() is True


def test_audit_patch_point_reaches_backup_and_clean(monkeypatch, tmp_path):
    """按门面 `audit` 打桩，净化必须真的走到被替换的那一份（否则测试假绿）。"""
    game = tmp_path / "game"
    game.mkdir()
    config = SimpleNamespace(runtime_path=str(tmp_path / "runtime"))
    seen: list[object] = []

    def fake_audit(cfg, *, log=None):
        seen.append(cfg)
        return {"ok": True, "clean": True, "game_dir": str(game), "findings": []}

    monkeypatch.setattr(game_clean, "audit", fake_audit)
    result = game_clean.backup_and_clean(config)
    assert seen == [config], "净化没走门面注入的那份 audit"
    assert result["message"] == "游戏目录已经是干净的（没有发现非原版文件）"


def test_list_backups_patch_point_reaches_restore(monkeypatch):
    monkeypatch.setattr(game_clean, "list_backups", lambda config: [])
    result = game_clean.restore(SimpleNamespace(runtime_path=""))
    assert result["message"] == "没有找到任何游戏目录备份"


def test_backup_and_clean_patch_point_reaches_auto_clean(monkeypatch):
    """`auto_clean_before_launch` 必须调**门面属性**上的 backup_and_clean（既有测试打桩）。"""
    calls: list[str] = []
    monkeypatch.setattr(game_clean, "_game_running", lambda: False)
    monkeypatch.setattr(game_clean, "backup_and_clean",
                        lambda config, log=None: calls.append("clean") or {"ok": True, "moved": []})
    config = SimpleNamespace(runtime_path="", clear_game_injections_on_launch=True,
                             reshade_disabled=False)
    result = game_clean.auto_clean_before_launch(config)
    assert calls == ["clean"]
    assert result["ok"] is True


# ─────────────── ⑤ 接口层每个模块都有人用 ───────────────


def test_interface_files_are_all_used():
    sources = "\n".join(
        p.read_text(encoding="utf-8")
        for p in [PKG / "game_clean.py", PKG / "adapters" / "gameclean_ports.py"]
        + list(UC.glob("*.py"))
        + list(IFACE.glob("*.py"))
    )
    unused = sorted(stem for stem in IFACE_MODULES if ("." + stem) not in sources
                    and ("import " + stem) not in sources)
    assert not unused, "接口层有没人用的模块：%s" % unused
