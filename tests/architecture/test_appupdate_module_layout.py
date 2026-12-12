# SPDX-License-Identifier: AGPL-3.0-only
r"""程序自更新（`selfupdate.py` + `appupdate/` + `usecases/appupdate/`）拆完后的
**独立结构守护**（2026-12-12 · 卡 #41）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 拆前 `selfupdate.py` 833 行，检查更新 / 只读窥视 /
   载荷挑选 / 待安装判据 / 下载 / 替换 / 启动清理全挤在一起，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/appupdate/` 里没有 os / subprocess / winreg / urllib，
   也没有裸 `open()`；
3. **依赖单向** —— 接口层（`appupdate/`）不 import usecases / adapters / 门面；用例层只允许
   import 纯解析（`version`）、数据模型与接口层纯数据（`appupdate.constants`）与同层兄弟；
4. **端口与组合根** —— ports.py 声明的每个方法都由 `adapters/appupdate_ports.py` 实现，
   门面的每个编排 wrapper 都真的注入了 `_ports()`；
5. **门面打桩点仍然生效** —— `_fetch_json` / `is_frozen` / `executable_path` / `_sha256` /
   `_read_cache` / `_read_applied` / `_cache_path` / `VBS_TEMPLATE`（既有测试就打在它们上面）；
6. **导出完整** —— 拆包前的名字一个不少（调用点按名字取用，少一个就是 AttributeError）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import selfupdate
from endfieldmodcontroller.adapters import appupdate_ports as adapters_module
from endfieldmodcontroller.appupdate import constants as iface_constants
from endfieldmodcontroller.appupdate import files as iface_files
from endfieldmodcontroller.appupdate import payload as iface_payload
from endfieldmodcontroller.appupdate import script as iface_script
from endfieldmodcontroller.usecases.appupdate import models as uc_models
from endfieldmodcontroller.usecases.appupdate import ports as ports_module

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "appupdate"
UC = PKG / "usecases" / "appupdate"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"constants", "download", "files", "payload", "runtime_env", "script", "upstream"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"apply", "channel", "check", "choose", "cleanup", "download", "models",
              "peek", "pending", "ports"}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许 import 的上层模块：纯解析（version）。
UC_ALLOWED_MODULES = {(3, "version"), (3, "messages")}
#: 用例层允许认识的接口层**纯数据**：只有 appupdate.constants（目录名 / 通道表，零 IO）。
UC_ALLOWED_IFACE = {"constants"}

#: 拆包前的公开面（快照）：这些名字一旦消失就是运行时 AttributeError。
LEGACY_EXPORTS = {
    "channel_of", "current_version", "is_frozen", "executable_path", "peek_cache",
    "check_update", "download_update", "apply_update", "pending_payload", "cleanup_stale",
    "CHECK_CACHE_SECONDS", "CHANNELS", "VBS_TEMPLATE",
    "_cache_path", "_read_cache", "_read_applied", "_pick_asset",
    "_payload_matches_edition", "_sha256", "_payload_stale_reason",
}

#: 门面 wrapper -> 用例层函数名（必须真的注入了端口）。
ENTRIES = {
    "peek_cache": "peek_cache",
    "check_update": "check_update",
    "download_update": "download_update",
    "apply_update": "apply_update",
    "pending_payload": "pending_payload",
    "cleanup_stale": "cleanup_stale",
}

#: 适配器里绝不该出现的判定/编排函数名（出现 = 业务规则回流到接口层）。
ADAPTER_BANNED = {
    "channel_of", "check_update", "peek_cache", "pick_asset", "pending_payload",
    "pending_payload_path", "payload_stale_reason", "download_update", "apply_update",
    "cleanup_stale", "update_candidates", "update_available", "payload_matches_edition",
    "asset_rank", "pending_version", "record_applied",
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
        "appupdate/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (actual_iface - IFACE_MODULES, IFACE_MODULES - actual_iface))
    actual_uc = {p.stem for p in _py_files(UC)}
    assert actual_uc == UC_MODULES, (
        "usecases/appupdate/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (actual_uc - UC_MODULES, UC_MODULES - actual_uc))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(IFACE)) + list(_py_files(UC)):
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > MAX_LINES:
            too_big[path.name] = lines
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)
    facade = (PKG / "selfupdate.py").read_text(encoding="utf-8")
    assert len(facade.splitlines()) <= 220, (
        "门面 selfupdate.py 又长回去了（%d 行）：顺序与判断请放 usecases/appupdate"
        % len(facade.splitlines()))


# ─────────────── ② 红线：领域不摸 OS + 依赖单向 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        bad = _abs_imports(_tree(path)) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, (
        "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders))


def test_usecases_do_not_call_bare_open():
    """领域层不裸 `open()` —— 读写都走端口（否则单测要真落盘）。"""
    offenders = []
    for path in _py_files(UC):
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == "open":
                offenders.append("%s:%d" % (path.name, node.lineno))
    assert not offenders, "用例层出现裸 open()：\n  " + "\n  ".join(offenders)


def test_usecases_only_touch_pure_modules():
    """用例层只许认识 version / appupdate.constants（纯数据）与同层兄弟。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1:
            return module in UC_MODULES if module else set(names) <= UC_MODULES
        if (level, module) in UC_ALLOWED_MODULES:
            return True
        if module == "appupdate" and set(names) <= UC_ALLOWED_IFACE:
            return True
        parts = module.split(".")
        if len(parts) > 1 and parts[0] == "appupdate" and parts[1] in UC_ALLOWED_IFACE:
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
        if "selfupdate" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["selfupdate"]))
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
        "appupdate/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles))))


# ─────────────── ③ 端口实现与组合根 ───────────────


def _protocol_classes() -> dict[str, type]:
    return {name: value for name, value in vars(ports_module).items()
            if isinstance(value, type) and getattr(value, "_is_protocol", False)}


def _attr_name(protocol_name: str) -> str:
    """协议名 -> 容器属性名：`RuntimeEnv` -> `runtime_env`（组合根注入时用的就是这个）。"""
    out = ""
    for index, char in enumerate(protocol_name):
        if char.isupper() and index:
            out += "_"
        out += char.lower()
    return out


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
    assert not missing, (
        "端口方法没实现（运行时 AttributeError）：\n  " + "\n  ".join(missing))


def test_composition_root_injects_a_full_port_set():
    ports = adapters_module.build_ports()
    for name, protocol in _protocol_classes().items():
        wanted = _methods(protocol)
        if not wanted:
            continue
        attribute = _attr_name(name)
        actual = getattr(ports, attribute, None)
        assert actual is not None, "注入的端口集里没有 %s" % attribute
        missing = sorted(item for item in wanted if not hasattr(actual, item))
        assert not missing, "注入的端口缺方法：%s.%s" % (attribute, missing)


def test_adapters_hold_no_business_rules():
    """适配器只转发：方法体里不许出现用例层的判定/编排函数名。"""
    tree = _tree(PKG / "adapters" / "appupdate_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert not (names & ADAPTER_BANNED), "适配器里出现了业务判断：%s" % sorted(names & ADAPTER_BANNED)


def test_adapters_do_not_import_usecases():
    """接口不驱动用例（Protocol 是结构化的，不需要认识它）。"""
    offenders = [module for _level, module, _names in _relative_froms(
        _tree(PKG / "adapters" / "appupdate_ports.py")) if module.split(".")[0] == "usecases"]
    assert not offenders, "适配器反向依赖了用例层：%s" % offenders


# ─────────────── ④ 门面：注入、导出、打桩点 ───────────────


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "selfupdate.py").read_text(encoding="utf-8")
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
    """10 多个调用点与既有测试按名字取用 —— 少一个就是运行时 AttributeError。"""
    missing = sorted(name for name in LEGACY_EXPORTS if not hasattr(selfupdate, name))
    assert not missing, "门面丢了拆包前的名字：%s" % missing


def test_facade_all_names_resolve():
    missing = [name for name in selfupdate.__all__ if not hasattr(selfupdate, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_facade_reexports_the_same_objects():
    """非编排函数/数据是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert selfupdate.CHECK_CACHE_SECONDS == iface_constants.CHECK_CACHE_SECONDS
    assert selfupdate.CHANNELS is iface_constants.CHANNELS
    assert selfupdate.VBS_TEMPLATE is iface_script.VBS_TEMPLATE
    assert selfupdate._sha256 is iface_payload.sha256
    assert selfupdate._cache_path is iface_files.cache_path
    assert selfupdate._read_cache is iface_files.read_cache
    assert selfupdate._read_applied is iface_files.read_applied


def test_facade_patch_points_reach_the_ports(monkeypatch):
    """门面上被既有测试打桩的名字，注入的必须是**当前属性**那一份。"""
    monkeypatch.setattr(selfupdate, "is_frozen", lambda: True)
    monkeypatch.setattr(selfupdate, "executable_path", lambda: "X:/fake.exe")
    monkeypatch.setattr(selfupdate, "_sha256", lambda path: "f" * 64)
    monkeypatch.setattr(selfupdate, "VBS_TEMPLATE", "fake-template")
    ports = selfupdate._ports()
    assert ports.runtime_env.is_frozen() is True
    assert ports.runtime_env.executable_path() == "X:/fake.exe"
    assert ports.payload.sha256("whatever") == "f" * 64
    assert ports.script.template() == "fake-template"


def test_fetch_json_patch_point_reaches_upstream(monkeypatch):
    """`selfupdate._fetch_json` 是 test_app_update_cache / test_web_fallback 的打桩点。"""
    seen: list[str] = []

    def fake_fetch(url, timeout=25):
        seen.append(url)
        return {}

    monkeypatch.setattr(selfupdate, "_fetch_json", fake_fetch)
    ports = selfupdate._ports()
    ports.upstream.enrich({"tag_name": "v9.9.9", "assets": []})
    assert seen, "补全没有走到门面注入的那份 _fetch_json（测试打桩会失效）"


def test_models_are_plain_values():
    """领域模型就是值对象：`StaleVerdict` 能直接当布尔用，`PayloadIdentity` 能比。"""
    assert bool(uc_models.StaleVerdict(True, "x")) is True
    assert bool(uc_models.StaleVerdict(False)) is False
    assert uc_models.PayloadIdentity(1, 2).as_tuple() == (1, 2)
