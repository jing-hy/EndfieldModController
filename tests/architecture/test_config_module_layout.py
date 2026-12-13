# SPDX-License-Identifier: AGPL-3.0-only
"""配置与路径（config.py + config_*.py + usecases/config/）拆完后的**结构守护**（2026-12-08）。

拆包拿到的性质靠这个文件一直钉住（与 `test_reshade_module_layout.py`、`test_assets_module_layout.py` 同一套做法）：

1. **一个文件一个模块**：接口层六个文件、用例层八个文件，多一个少一个都说明分层表与代码对不上；
2. **单文件不回头变大**：配置模型要留在门面（字段注释就是字段语义），但判断与 IO 不许回流；
3. **红线**：用例层不碰 os / subprocess / winreg / urllib，也不许 import 接口层实现或适配器；
   接口层不许反向 import 用例层与门面；
4. **端口由领域定、接口实现、组合根注入**：ports.py 的每个 Protocol 方法，config_ports.py 的
   对应 Adapter 必须全部实现（少一个就是启动链路中途 AttributeError）；
5. **旧导出名一个不少**：200 多处 `from .config import AppConfig` 与 api mixins 的五个探测入口，
   少一个就是运行时 AttributeError；
6. **乳摇与配置的环已消除**：配置侧不再 import secondary_motion，两边共用 sbm_sources。

⚠️ 行为侧的守护（字段顺序 / asdict / 脏标记 / 保存失败 / 打桩点生效）在
`tests/config/test_config_behavior.py`：本文件只看源码形态，那边只跑真实入口。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

from endfieldmodcontroller import config
from endfieldmodcontroller.adapters import config_ports as adapters_module
from endfieldmodcontroller.usecases.config import ports as ports_module

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
UC = PKG / "usecases" / "config"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"config_defaults", "config_paths", "config_roots", "config_files",
                 "config_detect", "sbm_sources"}
#: 用例层文件（顺序与判断）
UC_MODULES = {"__init__", "ports", "load", "persist", "migrate", "relocate",
              "autofill", "validate", "paths", "staging"}
MAX_LINES = 760
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib"}
#: 用例层允许认识的纯模块（规则与数据，零 IO）+ 文案表（只取常量，不碰 IO）。
#: `messages` 是**纯字符串表**（没有文件/进程/网络），staging 那条给用户的对齐文案必须与
#: 其它提示同处，不能为了过分层再抄一份字面量。
UC_ALLOWED_PURE = {"config_defaults", "config_paths", "messages"}
#: 拆包前的公开面（快照）：这些名字一旦消失就是运行时 AttributeError。
LEGACY_EXPORTS = {
    "AppConfig", "auto_detect_game_dir", "auto_detect_migoto_loader",
    "auto_detect_official_launcher", "auto_detect_secondary_motion", "auto_detect_xxmi",
    "available_drives", "builtin_xxmi_launcher", "cached_detect", "PROJECT_ROOT",
    "DEFAULT_CONFIG_PATH", "DEFAULT_DATA_ROOT", "resource_root", "THEMES",
    "THEME_BASES", "THEME_ACCENTS", "LEGACY_THEMES",
    "_BUILTIN_XXMI_EXE_NAMES", "_DATA_ROOT_MARKERS", "_DATA_ROOT_RELATIVE_FIELDS",
    "_DETECT_CACHE", "_apply_gpu_defaults", "_apply_secondary_motion_policy",
    "_data_root_of", "_data_root_split", "_data_root_tail", "_detect_project_root",
    "_is_empty_shell", "_quarantine_broken_config", "_relocate_stale_paths",
    "_safe_save", "_scan_game_dir", "_scan_migoto_loader", "_scan_official_launcher",
    "_scan_xxmi", "_within",
}


def _py_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*.py") if p.name != "__pycache__")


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
    return [(node.level, node.module or "", [alias.name for alias in node.names])
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.level >= 1]


def _sibling_imports(tree: ast.Module) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
            found.update(alias.name for alias in node.names)
    return found


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    iface = {stem for stem in (q.stem for q in PKG.glob("*.py")) if stem.startswith("config_")} | {"sbm_sources"}
    assert iface == IFACE_MODULES, ("接口层文件与分层表对不上：多出 %s，缺少 %s"
                                    % (iface - IFACE_MODULES, IFACE_MODULES - iface))
    uc = {q.stem for q in _py_files(UC)}
    assert uc == UC_MODULES, "用例层文件与分层表对不上：多出 %s，缺少 %s" % (uc - UC_MODULES, UC_MODULES - uc)


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    targets = [q for q in PKG.glob("config*.py")] + list(_py_files(UC)) + [PKG / "sbm_sources.py"]
    for path in targets:
        count = len(path.read_text(encoding="utf-8").splitlines())
        if count > MAX_LINES:
            too_big[path.name] = count
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)


# ─────────────── ② 红线：用例层不摸 OS、依赖单向 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        bad = _abs_imports(_tree(path)) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_touch_the_filesystem_directly():
    """用例层只经端口碰文件系统 —— 直连读/写/建目录/列目录/搬运 = 第二份实现（改一处漏一处）。

    判据抽在 _fs_guard.py（#65 各域共用同一条；各域再各写一份 AST 扫描就会漂移）。
    """
    assert_no_direct_fs_calls(UC, "配置与路径")


def test_usecases_only_touch_pure_modules():
    def allowed(level: int, module: str, names: list[str]) -> bool:
        # usecases/config/x.py 里：level=1 是本包、level=2 是 usecases、level=3 是仓库根
        if level == 3 and not module:
            return set(names) <= UC_ALLOWED_PURE   # from ... import config_paths
        if level == 3 and module in UC_ALLOWED_PURE:
            return True          # from ...config_defaults / ...config_paths（纯数据/纯推导）
        if level == 1 and not module:
            return set(names) <= UC_MODULES   # 同层兄弟（逐个点名，别整包放行）
        if level == 1 and module in UC_MODULES:
            return True          # from .paths import x（同层具名模块）
        return False

    offenders = []
    for path in _py_files(UC):
        for level, module, names in _relative_froms(_tree(path)):
            if not allowed(level, module, names):
                offenders.append("%s -> %s（level=%d）" % (path.name, module or "?", level))
    assert not offenders, "用例层 import 了不该认识的东西（应改走端口）：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_adapters_or_facade():
    """接口层不许认识用例层、适配器与门面 —— 任何相对层级都算。

    ⚠️ 判据不能只看 `from ...x`（level>=2）：`from .usecases.config import ...` 是 level=1、
    同样能反向依赖，只判深层写法会漏（反向验证时实测撞到）。
    """
    offenders = []
    for name in sorted(IFACE_MODULES):
        tree = _tree(PKG / (name + ".py"))
        bad: set[str] = set()
        for level, module, _names in _relative_froms(tree):
            head = module.split(".")[0]
            if not head:
                continue
            if head in {"usecases", "adapters"} or (level <= 1 and head == "usecases"):
                bad.add(module)
        if "config" in _sibling_imports(tree):
            bad.add("config")
        if bad:
            offenders.append("%s -> %s" % (name, sorted(bad)))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def test_interface_modules_are_acyclic():
    graph = {name: {n for n in _sibling_imports(_tree(PKG / (name + ".py"))) if n in IFACE_MODULES}
             for name in IFACE_MODULES}
    cycles: list[str] = []

    def walk(node: str, path: list[str]) -> None:
        for nxt in graph.get(node, ()):
            if nxt in path:
                cycles.append(" -> ".join(path[path.index(nxt):] + [nxt]))
                continue
            walk(nxt, path + [nxt])

    for name in sorted(IFACE_MODULES):
        walk(name, [name])
    assert not cycles, "接口层出现循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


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
    tree = _tree(PKG / "adapters" / "config_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    banned = {"apply_gpu_defaults", "apply_secondary_motion_policy", "apply_value_whitelists",
              "relocate_stale_paths", "normalize_blank_paths", "validate", "autofill",
              "xxmi_launcher_path", "efmi_dir", "efmi_dll_path"}
    assert not (names & banned), "适配器里出现了业务判断：%s" % sorted(names & banned)


def test_facade_helpers_delegate_to_usecases():
    source = (PKG / "config.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wrappers = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("_"):
            wrappers[node.name] = ast.get_source_segment(source, node) or ""
    for name in ("_safe_save", "_apply_gpu_defaults", "_apply_secondary_motion_policy",
                 "_relocate_stale_paths", "_is_empty_shell"):
        assert name in wrappers, "门面丢了旧私有入口 %s" % name
        assert "_ports()" in wrappers[name], "%s 没注入端口（判断会绕过用例层）" % name


def test_facade_keeps_every_legacy_name():
    missing = sorted(name for name in LEGACY_EXPORTS if not hasattr(config, name))
    assert not missing, "门面丢了拆包前的名字：%s" % missing


# ─────────────── ④ 乳摇↔配置的环已消除 ───────────────


def test_config_never_imports_secondary_motion():
    offenders = []
    targets = [PKG / "config.py"] + [PKG / (name + ".py") for name in IFACE_MODULES] + list(_py_files(UC))
    for path in targets:
        tree = _tree(path)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").endswith("secondary_motion"):
                offenders.append("%s:%d" % (path.name, node.lineno))
            if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
                if any(alias.name == "secondary_motion" for alias in node.names):
                    offenders.append("%s:%d" % (path.name, node.lineno))
    assert not offenders, "配置侧又在 import 乳摇（环回来了）：%s" % offenders


def test_sbm_sources_is_pure_layout():
    tree = _tree(PKG / "sbm_sources.py")
    assert _abs_imports(tree) <= {"__future__", "pathlib"}
    assert not [level for level, _module in _relative_froms(tree) if level >= 1]


def test_secondary_motion_has_no_deferred_config_import():
    """乳摇侧只许**顶层**取 AppConfig，不许在函数里再 import 一次配置。

    两种写法都要抓：`from .config import AppConfig` 与 `from . import config`（后者的
    `module` 是 None、目标在 names 里 —— 只判 module 会漏）。延迟 import 就是把环藏起来。
    """
    tree = _tree(PKG / "secondary_motion.py")
    offenders: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level < 1:
            continue
        module = node.module or ""
        names = {alias.name for alias in node.names}
        hits_config = module.split(".")[0] == "config" or (not module and "config" in names)
        if hits_config and node.lineno > 30:      # 第 30 行之后 = 已经进了函数体
            offenders.append(node.lineno)
    assert not offenders, "乳摇侧又出现函数内 import config（那是为压环而藏的环）：%s" % offenders

