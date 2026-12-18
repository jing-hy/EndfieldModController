# SPDX-License-Identifier: AGPL-3.0-only
"""组件更新与修复备份（`componentupdate/` + `usecases/componentupdate/`）拆完后的**结构守护**
（2026-12-12，卡 #42）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `updates.py` 771 行 / 20 多个顶层定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— `usecases/componentupdate/` 里没有 os / subprocess / winreg / urllib，
   也不裸 `open()`；
3. **依赖单向** —— 接口层（`componentupdate/`）不 import usecases / adapters / 门面；
   用例层只允许 import 纯数据（`componentupdate.constants`）、数据模型（`config`）、
   纯解析（`version`）与同层兄弟；
4. **端口与组合根** —— ports.py 声明的每个方法都由 `adapters/componentupdate_ports.py` 实现，
   门面里的每个编排 wrapper 都真的注入了 `_build_ports()`；
5. **门面不长大** —— `updates.py` ≤200 行，且拆包前的旧公开名一个不少。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from endfieldmodcontroller import updates
from endfieldmodcontroller.adapters import componentupdate_ports as adapters_module
from endfieldmodcontroller.componentupdate import constants as iface_constants
from endfieldmodcontroller.componentupdate import files as iface_files
from endfieldmodcontroller.componentupdate import pe as iface_pe
from endfieldmodcontroller.componentupdate import upstream as iface_upstream
from endfieldmodcontroller.usecases.componentupdate import models as uc_models
from endfieldmodcontroller.usecases.componentupdate import ports as ports_module

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "componentupdate"
UC = PKG / "usecases" / "componentupdate"
FACADE = PKG / "updates.py"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"archives", "constants", "download", "files", "pe", "upstream"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"batch", "check", "install", "models", "ports", "versions"}
MAX_LINES = 700
MAX_FACADE_LINES = 200
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许 import 的上层模块：数据模型（config）、纯解析（version）。
UC_ALLOWED_MODULES = {(3, "config"), (3, "version"), (3, "messages")}
#: 用例层允许认识的接口层纯数据：只有 `componentupdate.constants`（URL / 仓库名，零 IO）。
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
    """(level, module, names)：`from ...componentupdate import constants` ⇒ (3, "componentupdate", ["constants"])。"""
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


def _cycles(graph: dict[str, set[str]]) -> list[str]:
    found: list[str] = []

    def walk(node: str, path: list[str], seen: set[str]) -> None:
        for nxt in graph.get(node, ()):
            if nxt in path:
                found.append(" -> ".join(path[path.index(nxt):] + [nxt]))
                continue
            if nxt in seen or nxt not in graph:
                continue
            seen.add(nxt)
            walk(nxt, path + [nxt], seen)

    for name in graph:
        walk(name, [name], {name})
    return sorted(set(found))


# ─────────────── ① 文件 ↔ 模块 + 单文件上限 ───────────────


def test_every_file_is_a_module():
    assert {p.stem for p in _py_files(IFACE)} == IFACE_MODULES, (
        "componentupdate/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/componentupdate/ 的文件与分层表对不上：多出 %s，缺少 %s"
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
    """门面只做 re-export + 注入：超过 200 行说明编排又回流了。"""
    lines = len(FACADE.read_text(encoding="utf-8").splitlines())
    assert lines <= MAX_FACADE_LINES, "updates.py 已经 %d 行（上限 %d）" % (lines, MAX_FACADE_LINES)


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


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连读写 = 第二份实现（改一处漏一处）。

    判据抽在 `_fs_guard.py`（各域共用同一条，各域自己再写一份 AST 扫描就会漂移）。
    """
    assert_no_direct_fs_calls(UC, "组件更新")


def test_usecases_only_touch_pure_modules():
    """用例层只许认识 `config` / `version` / `componentupdate.constants` 与同层兄弟。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1 and not module:
            return set(names) <= UC_MODULES
        if (level, module) in UC_ALLOWED_MODULES:
            return True
        if module == "componentupdate" and set(names) <= UC_ALLOWED_IFACE:
            return True
        parts = module.split(".")
        if len(parts) > 1 and parts[0] == "componentupdate" and parts[1] in UC_ALLOWED_IFACE:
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
        if "updates" in _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or ["updates"]))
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
    tree = _tree(PKG / "adapters" / "componentupdate_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"decide", "UpdateIntent", "secondary_motion_intent", "poser_intent",
              "eff_intent", "run_component_updates", "component_versions", "check_updates",
              "update_reshade_base", "update_secondary_motion", "update_poser", "update_eff",
              "newer_than", "parse_version"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


def test_adapters_have_no_branches():
    """适配器零判断：方法体里不许有 if / else。"""
    tree = _tree(PKG / "adapters" / "componentupdate_ports.py")
    offenders = [node.lineno for node in ast.walk(tree) if isinstance(node, ast.If)
                 and not isinstance(node.test, ast.Constant)]
    assert not offenders, "适配器里有分支（应当只有转发）：第 %s 行" % offenders


def test_facade_wrappers_inject_ports():
    """门面里的编排 wrapper 必须真的注入（否则顺序与判断会绕过用例层）。"""
    source = FACADE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            segment = ast.get_source_segment(source, node) or ""
            if "_ports()" in segment or "_build_ports()" in segment:
                wrappers.add(node.name)
    entries = {
        "component_versions": "component_versions",
        "check_updates": "check_updates",
        "update_reshade_base": "update_reshade_base",
        "update_secondary_motion": "update_secondary_motion",
        "update_poser": "update_poser",
        "update_eff": "update_eff",
        "run_component_updates": "run_component_updates",
    }
    known = set()
    for path in _py_files(UC):
        for node in _tree(path).body:
            if isinstance(node, ast.FunctionDef) and node.args.args and node.args.args[0].arg == "ports":
                known.add(node.name)
    missing = sorted("%s(%s)" % (wrapper, fn) for wrapper, fn in entries.items()
                     if fn not in known or wrapper not in wrappers)
    assert not missing, "这些编排入口没做到「用例层端口化 + 门面注入」：%s" % missing


# ─────────────── ④ 门面导出快照 ───────────────


#: 拆包前 `updates` 的公开名（调用方 + 10 组测试按名取用，一个都不许漂移）。
FACADE_EXPORTS = frozenset("""
RESHADE_HOMEPAGE RESHADE_SETUP_URL SBM_REPO USER_AGENT
_builtin_local_version _cache_dir _cache_target _dlssnr_variant_tag _fetch_json _find_7z
_log _poser_local_version _rabbitfx_install_dir
_rabbitfx_local_version _sbm_local_version _stamp _version_from_filename _xxmi_versions
check_updates component_versions download_file file_version poser_update_intent
run_component_updates secondary_motion_update_intent update_poser
update_reshade_base update_secondary_motion""".split())


def test_facade_keeps_every_old_export():
    missing = sorted(FACADE_EXPORTS - set(updates.__all__))
    assert not missing, "门面丢了这些旧导出名（调用方会 AttributeError）：%s" % missing
    absent = sorted(name for name in FACADE_EXPORTS if not hasattr(updates, name))
    assert not absent, "__all__ 里列了但没真的导出：%s" % absent


def test_intent_helpers_are_pure_reference_judgements():
    """★ 四态的**单项判断**不需要端口（输入就是一份报告），门面只做 re-export。"""
    from endfieldmodcontroller.usecases.componentupdate import batch as uc_batch

    assert updates.secondary_motion_update_intent is uc_batch.secondary_motion_intent
    assert updates.poser_update_intent is uc_batch.poser_intent
    report = {"secondary_motion": {"current": "", "latest": "3.1.2",
                                   "download_url": "http://x"}}
    assert updates.secondary_motion_update_intent(report).action == "install"


def test_facade_reexports_the_same_objects():
    """非编排的原语是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert updates.file_version is iface_pe.file_version
    assert updates._sbm_local_version is iface_files.sbm_local_version
    assert updates._poser_local_version is iface_files.poser_local_version
    assert updates._builtin_local_version is iface_files.builtin_local_version
    assert updates.SBM_REPO == iface_constants.SBM_REPO
    assert updates.RESHADE_SETUP_URL == iface_constants.RESHADE_SETUP_URL
    assert updates.USER_AGENT == iface_constants.USER_AGENT
    assert updates._RESHADE_VERSION_KEYS == iface_constants.RESHADE_VERSION_KEYS
    missing = [name for name in updates.__all__ if not hasattr(updates, name)]
    assert not missing, "门面导出了不存在的名字：%s" % missing


def test_four_state_judgement_lives_in_the_domain():
    """★ 一键更新的四态判断**只许**在用例层（原写在 `api/mixins/deps.py`）。"""
    assert uc_models.decide("", "3.1.2", available=False, key="k").action == "install"
    api_deps = (PKG / "api" / "mixins" / "deps.py").read_text(encoding="utf-8")
    code_lines = [line for line in api_deps.splitlines() if not line.lstrip().startswith("#")]
    code = "\n".join(code_lines)
    for phrase in ("need_install", "need_update", "待安装", "可更新"):
        assert phrase not in code, (
            "接口层又长回了四态判断（%r）—— 判据只在 usecases/componentupdate/batch.py" % phrase)
    assert "run_component_updates" in code, "接口层应当只调用例层那一句"
