# SPDX-License-Identifier: AGPL-3.0-only
"""游戏原版基线（`game_original.py` + `baseline/` + `usecases/baseline/`）拆完后的
**独立结构守护**（2026-12-12 · 卡 #35「游戏原版基线」）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 拆前 `game_original.py` 1089 行 / 38 个顶层定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/baseline/` 里没有 os / subprocess / winreg / urllib；
3. **依赖单向** —— 接口层（`baseline/`）不 import usecases / adapters / 门面；用例层
   只允许 import 纯数据（`baseline.constants`）、数据模型（`config`）与同层兄弟；
4. **端口与组合根** —— ports.py 声明的每个方法都由 `adapters/baseline_ports.py` 实现，
   门面的每个编排 wrapper 都真的注入了端口；
5. **`preflight` 只读** —— 它的函数体里不许出现写盘/联网原语（用户红线：启动前核对
   **只读、绝不联网、不写任何文件**）；
6. **打桩点仍然生效** —— 既有测试按门面属性打桩的那几条（`read_candidate_snapshot` /
   `download_official_file`）必须真的走到被替换的那一份，否则用例假绿。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace

from endfieldmodcontroller import game_original
from endfieldmodcontroller.adapters import baseline_ports as adapters_module
from endfieldmodcontroller.baseline import constants as iface_constants
from endfieldmodcontroller.baseline import snapshot as iface_snapshot
from endfieldmodcontroller.baseline import upstream as iface_upstream
from endfieldmodcontroller.usecases.baseline import capture as uc_capture
from endfieldmodcontroller.usecases.baseline import paths as uc_paths
from endfieldmodcontroller.usecases.baseline import ports as ports_module
from endfieldmodcontroller.usecases.baseline import status as uc_status

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "baseline"
UC = PKG / "usecases" / "baseline"

#: 接口层文件（怎么动手）。
IFACE_MODULES = {"constants", "detect", "files", "snapshot", "upstream"}
#: 用例层文件（顺序 + 判断）。
UC_MODULES = {"anchors", "candidates", "capture", "official", "paths", "ports",
              "repair", "status"}
MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib", "ctypes", "webview"}
#: 用例层允许认识的上层模块：数据模型（config）。
UC_ALLOWED_MODULES = {(3, "config"), (3, "messages")}
#: 用例层允许认识的接口层模块：**纯数据**（constants）。
UC_ALLOWED_IFACE = {"constants"}
#: `preflight` 函数体里绝不许出现的原语（写盘 + 联网）。
PREFLIGHT_BANNED = {"write_json", "mkdir", "rmtree", "unlink", "replace", "copy2",
                    "copytree", "rotate_prev", "fetch_latest", "download_to", "probe"}

#: 拆包前的公开面（快照）：这些名字一旦消失就是运行时 AttributeError。
LEGACY_EXPORTS = {
    "ANCHOR_FILES", "BASE_DIR_NAME", "BASE_PROXY_MODULES", "CANDIDATE_FILES",
    "FILES_DIR_NAME", "Log", "MANIFEST_NAME", "NVNGX_MODULE", "OFFICIAL_APPCODE",
    "OFFICIAL_BASE", "OFFICIAL_CANDIDATES_NAME", "OFFICIAL_CHANNEL", "OFFICIAL_NAME",
    "OFFICIAL_SUB_CHANNEL", "OFFICIAL_TIMEOUT", "PREV_DIR_NAME",
    "anchors", "base_dir", "candidate_files", "candidate_snapshot_entry",
    "candidate_snapshot_path", "capture", "download_official_file", "fetch_official",
    "files_dir", "game_dir", "import_official", "managed_modules", "manifest_path",
    "official_file_url", "official_path", "official_probe", "plan_repair", "preflight",
    "purge_legacy_backup", "read_candidate_snapshot", "read_manifest", "read_official",
    "restore_module", "status", "summary_lines",
    # 被外部按私有名取用的（发版脚本 + 既有测试）
    "_official_opener", "_log",
}

#: 门面 wrapper → 用例层函数（必须真的注入了端口）。
ENTRIES = {
    "capture": "capture",
    "read_manifest": "read_manifest",
    "purge_legacy_backup": "purge_legacy_backup",
    "read_official": "read_official",
    "import_official": "import_official",
    "fetch_official": "fetch_official",
    "status": "status",
    "preflight": "preflight",
    "summary_lines": "summary_lines",
    "plan_repair": "plan_repair",
    "download_official_file": "download_official_file",
    "restore_module": "restore_module",
    "candidate_files": "candidate_files",
    "candidate_snapshot_entry": "candidate_snapshot_entry",
    "game_dir": "game_dir",
    "anchors": "anchors",
}

#: 适配器里绝不该出现的判定/编排函数名（出现 = 业务规则回流到接口层）。
ADAPTER_BANNED = {
    "looks_like_our_proxy", "classify", "plan_repair", "restore_module", "capture",
    "candidate_files", "candidate_snapshot_entry", "official_index", "official_coverage",
    "compare_official", "read_manifest", "preflight", "summary_lines",
    "purge_legacy_backup", "managed_modules", "download_official_file",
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
        "baseline/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % (actual_iface - IFACE_MODULES, IFACE_MODULES - actual_iface))
    actual_uc = {p.stem for p in _py_files(UC)}
    assert actual_uc == UC_MODULES, (
        "usecases/baseline/ 的文件与分层表对不上：多出 %s，缺少 %s"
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
    """用例层只许认识 config（数据模型）/ baseline.constants（纯数据）与同层兄弟。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1:
            # `from . import ports` 与 `from .ports import Ports` 都只是同层兄弟
            return module in UC_MODULES if module else set(names) <= UC_MODULES
        if (level, module) in UC_ALLOWED_MODULES:
            return True
        if module == "baseline" and set(names) <= UC_ALLOWED_IFACE:
            return True
        parts = module.split(".")
        if len(parts) > 1 and parts[0] == "baseline" and parts[1] in UC_ALLOWED_IFACE:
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
        if "game_original" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["game_original"]))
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
        "baseline/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles))))


def test_usecases_package_is_acyclic():
    graph = {p.stem: _sibling_imports(_tree(p)) for p in _py_files(UC)}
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
        "usecases/baseline/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles))))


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
    assert checked >= 5, "端口识别得太少（%d 个）" % checked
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
    tree = _tree(PKG / "adapters" / "baseline_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert not (names & ADAPTER_BANNED), (
        "适配器里出现了业务判断：%s" % sorted(names & ADAPTER_BANNED))


def test_adapters_do_not_import_usecases():
    """接口不驱动用例（Protocol 是结构化的，不需要认识它）。"""
    offenders = [module for _level, module, _names in _relative_froms(
        _tree(PKG / "adapters" / "baseline_ports.py")) if module.split(".")[0] == "usecases"]
    assert not offenders, "适配器反向依赖了用例层：%s" % offenders


# ─────────────── ④ 门面：注入、导出、打桩点 ───────────────


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = (PKG / "game_original.py").read_text(encoding="utf-8")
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
    """20 多个调用点与 4 个测试文件按名字取用 —— 少一个就是运行时 AttributeError。"""
    missing = sorted(name for name in LEGACY_EXPORTS if not hasattr(game_original, name))
    assert not missing, "门面丢了拆包前的名字：%s" % missing


def test_facade_all_names_resolve():
    missing = [name for name in game_original.__all__ if not hasattr(game_original, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_facade_reexports_the_same_objects():
    """非编排函数/数据是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert game_original.BASE_PROXY_MODULES is iface_constants.BASE_PROXY_MODULES
    assert game_original.CANDIDATE_FILES is iface_constants.CANDIDATE_FILES
    assert game_original.OFFICIAL_APPCODE is iface_constants.OFFICIAL_APPCODE
    assert game_original.base_dir is uc_paths.base_dir
    assert game_original.manifest_path is uc_paths.manifest_path
    assert game_original.official_path is uc_paths.official_path
    assert game_original.files_dir is uc_paths.files_dir
    assert game_original.official_probe is iface_upstream.probe
    assert game_original.official_file_url is iface_upstream.official_file_url
    assert game_original._official_opener is iface_upstream._official_opener
    assert game_original.read_candidate_snapshot is iface_snapshot.read_snapshot
    assert game_original.candidate_snapshot_path is iface_snapshot.snapshot_path
    assert game_original._classify is uc_status.classify


# ─────────────── ⑤ 红线：preflight 只读 ───────────────


def _function_node(path: Path, name: str) -> ast.FunctionDef:
    for node in _tree(path).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise AssertionError("%s 里没有函数 %s" % (path.name, name))


def test_preflight_touches_nothing_but_reads():
    """用户红线：启动前核对**只读、绝不联网、不写任何文件**。

    拆包后 preflight 在用例层，判据直接钉它的函数体：出现写盘/联网原语就是红线被踩。
    """
    node = _function_node(UC / "status.py", "preflight")
    used = {child.attr for child in ast.walk(node) if isinstance(child, ast.Attribute)}
    used |= {child.id for child in ast.walk(node) if isinstance(child, ast.Name)}
    bad = sorted(used & PREFLIGHT_BANNED)
    assert not bad, "preflight 里出现了写盘/联网原语（红线：只读、绝不联网）：%s" % bad
    assert "official_unknown" in (UC / "status.py").read_text(encoding="utf-8"), (
        "没有官方数据时必须如实返回 official_unknown")


def test_official_unknown_is_not_a_pass():
    """官方数据缺失 ⇒ 状态是 official_unknown（**任何人不得据此判定通过**）。"""
    node = _function_node(UC / "status.py", "preflight")
    source = ast.get_source_segment((UC / "status.py").read_text(encoding="utf-8"), node) or ""
    assert '"state": "official_unknown"' in source, (
        "preflight 缺官方基线时必须返回 official_unknown")
    assert "官方基线" in source, "缺官方基线时的提示文案被改掉了（用户按它去设置页取基线）"


# ─────────────── ⑥ 打桩点：门面替换必须真的生效 ───────────────


def test_snapshot_patch_point_reaches_the_domain(monkeypatch):
    """`game_original.read_candidate_snapshot` 是既有测试的打桩点（净化读的就是它）。"""
    payload = {"files": [{"relative": "CefView/vulkan-1.dll", "exists": True, "size": 5}]}
    monkeypatch.setattr(game_original, "read_candidate_snapshot", lambda: payload)
    entry = game_original.candidate_snapshot_entry("CefView\\vulkan-1.dll")
    assert entry == payload["files"][0], "快照打桩没走到用例层（用例会假绿）"


def test_download_patch_point_reaches_restore(monkeypatch, tmp_path):
    """`game_original.download_official_file` 是既有测试的打桩点：还原必须用它。"""
    game = tmp_path / "game"
    game.mkdir()
    monkeypatch.setattr(uc_paths, "game_dir", lambda *_a, **_k: game)
    monkeypatch.setattr(uc_capture, "read_manifest", lambda *_a, **_k: {
        "files": [{"relative": "d3dcompiler_47.dll", "size": 3, "sha256": ""}]})
    calls: list[str] = []

    def _fake_download(config, relpath, *, timeout=120, log=None, expected_size=0):
        calls.append(relpath)
        (game / relpath).write_bytes(b"abc")
        return {"ok": True, "message": "ok"}

    monkeypatch.setattr(game_original, "download_official_file", _fake_download)
    config = SimpleNamespace(base_dir=str(tmp_path))
    result = game_original.restore_module(config, "d3dcompiler_47.dll")

    assert calls == ["d3dcompiler_47.dll"], "还原没走门面注入的那份下载"
    assert result["ok"] is True, result
    assert (game / "d3dcompiler_47.dll").read_bytes() == b"abc"


def test_status_and_preflight_share_one_rule():
    """状态 / 诊断摘要 / 启动前核对三者同一口径：都经 `_official.read_official` 读官方基线。"""
    text = (UC / "status.py").read_text(encoding="utf-8")
    for func in ("def status(", "def preflight(", "def summary_lines("):
        assert func in text, "status.py 少了 %s" % func
    assert text.count("_official.read_official(") >= 2, (
        "status 与 preflight 必须读同一份官方清单")


# ─────────────── ⑦ 接口层每个模块都有人用 ───────────────


def test_interface_files_are_all_used():
    sources = "\n".join(
        p.read_text(encoding="utf-8")
        for p in [PKG / "game_original.py", PKG / "adapters" / "baseline_ports.py"]
        + list(UC.glob("*.py"))
        + list(IFACE.glob("*.py"))
    )
    unused = sorted(stem for stem in IFACE_MODULES
                    if ("." + stem) not in sources and ("import " + stem) not in sources)
    assert not unused, "接口层有没人用的模块：%s" % unused
