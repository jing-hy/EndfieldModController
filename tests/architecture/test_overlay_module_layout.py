# SPDX-License-Identifier: AGPL-3.0-only
"""游戏内覆盖层（`overlay/` + `usecases/overlay/` + `usecases/panel/`）拆完后的**结构守护**
（2026-12-12，卡 #39）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `overlay_host.py` 923 行 / `overlay_api.py` 361 行 /
   `panel_model.py` 335 行，"窗口 / 定位 / 输入"三件事挤在一个文件里，结构树上的「模块」
   只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— 两个用例层目录里没有 os / subprocess / winreg / urllib / ctypes / webview，
   也不出现内置 open()（读写一律走端口）；
3. **依赖单向** —— 接口层（`overlay/`）不 import usecases / adapters / 门面；用例层只许
   认识同层兄弟与数据模型 `config`，其余走端口；
4. **端口与组合根** —— 两个 ports.py 声明的方法都由 adapters/overlay_ports.py 实现，
   组合根注入的端口集一个不缺；
5. **门面是同一个对象 + 对外符号不变** —— 旧入口的 63 个名字一个不少（app.py、5 个调用方
   与 6 个测试文件按名取用），js_api 的方法名更是一个都不能漂（前端在调）。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from endfieldmodcontroller import overlay_api, overlay_host, panel_model
from endfieldmodcontroller.adapters import overlay_ports as adapters_module
from endfieldmodcontroller.overlay import html as iface_html
from endfieldmodcontroller.overlay import process as iface_process
from endfieldmodcontroller.usecases.overlay import gate as uc_gate
from endfieldmodcontroller.usecases.overlay import geometry as uc_geometry
from endfieldmodcontroller.usecases.overlay import host as uc_host
from endfieldmodcontroller.usecases.overlay import hotkey as uc_hotkey
from endfieldmodcontroller.usecases.overlay import ports as uc_overlay_ports
from endfieldmodcontroller.usecases.overlay import service as uc_service
from endfieldmodcontroller.usecases.overlay import style as uc_style
from endfieldmodcontroller.usecases.panel import api as uc_panel_api
from endfieldmodcontroller.usecases.panel import ports as uc_panel_ports
from endfieldmodcontroller.usecases.panel import state as uc_panel_state
from endfieldmodcontroller.usecases.panel import throttle as uc_throttle
from endfieldmodcontroller.usecases.panel import views as uc_panel_views

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fs_guard import assert_no_direct_fs_calls  # noqa: E402

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "overlay"
UC = PKG / "usecases" / "overlay"
PANEL = PKG / "usecases" / "panel"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"hotkey", "html", "process", "screen", "win32", "window"}
#: 覆盖层用例层（顺序 + 判断）
UC_MODULES = {"gate", "geometry", "host", "hotkey", "ports", "service", "style"}
#: 面板动作子域（视图 / 档位 / 写入 / 节流 / 重载 / js_api）
PANEL_MODULES = {"api", "apply", "ports", "reload", "state", "throttle", "views"}

MAX_LINES = 700
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib", "ctypes", "webview"}
#: 用例层允许 import 的上层模块：数据模型（config）、文案包（messages）。同层兄弟由 level==1 放行。
UC_ALLOWED_MODULES = {(2, "config"), (3, "messages")}
#: 接口层不许 import 的模块前缀（反向依赖用例层 / 适配器）。
IFACE_FORBIDDEN = {"usecases", "adapters"}
#: 接口层不许按名字认识的**门面**（同层但向上）。
FACADES = {"overlay_host", "overlay_api", "panel_model"}
#: 适配器里不许出现的领域判断函数名（出现即"判断搬进了转发层"）。
ADAPTER_BANNED = {
    "alpha_level", "apply_action", "build_views", "candidates", "clamp_alpha", "clamp_drag",
    "clamp_scale", "compute_bounds", "current_index", "evaluate_overlay_gate", "format_hotkey",
    "group_views", "overlay_ready", "parse_hotkey", "record_missing", "scaled_radius",
}
#: 门面必须保留的对外符号（app.py / api/mixins/core.py / integrity / launch.addons /
#: adapters/selfcheck_ports 与 5 个测试文件按名取用）。
FACADE_SYMBOLS = [
    "Bounds", "DEFAULT_HOTKEY", "FALLBACK_HOTKEY", "MOD_ALT", "MOD_CONTROL", "MOD_NOREPEAT",
    "MOD_SHIFT", "MOD_WIN", "OVERLAY_READY_DELAY", "OverlayHost", "OverlayService",
    "WS_EX_TOOLWINDOW", "_DEFAULT_MARGIN", "_DEFAULT_SIZE", "_PANEL_ALPHA",
    "_PANEL_ALPHA_LIGHT", "_PANEL_RADIUS", "_cursor_pos", "_dpi_scale", "_gdi32",
    "_scaled_radius", "_user32", "_virtual_screen", "apply_round_region", "compute_bounds",
    "create_service", "evaluate_overlay_gate", "force_foreground", "format_hotkey",
    "injected_in_process", "overlay_html_path", "overlay_ready", "parse_hotkey",
    "resolve_hwnd", "style_overlay_window", "work_area_of_foreground",
]
#: 覆盖层 js_api 的方法名（**前端在调，一个都不许漂**）。
JS_API_NAMES = {
    "ack_intro", "apply_action", "bind_host", "bootstrap", "close", "note_panel_shown",
    "panel_drag", "reload", "rescan", "shutdown", "status",
}
#: 面板兼容门面的对外名字（`tests/launch/test_panel_model.py` 按名取用）。
PANEL_FACADE_SYMBOLS = [
    "MANIFEST_NAME", "MIN_ACTION_INTERVAL_SECONDS", "ActionThrottle", "ActionView",
    "PanelDataError", "apply_action", "build_views", "current_index", "group_views",
    "load_views", "read_current", "record_missing",
]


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
    """(level, module, names)：`from ..overlay import html` ⇒ (2, "overlay", ["html"])。"""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            out.append((node.level, node.module or "", [alias.name for alias in node.names]))
    return out


def _sibling_imports(tree: ast.Module) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            if node.module:
                found.add(node.module.split(".")[0])
            else:
                found.update(alias.name for alias in node.names)
    return found


def _calls_plain_open(tree: ast.Module) -> bool:
    return any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
               and node.func.id == "open" for node in ast.walk(tree))


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    for directory, expected, label in ((IFACE, IFACE_MODULES, "overlay/"),
                                        (UC, UC_MODULES, "usecases/overlay/"),
                                        (PANEL, PANEL_MODULES, "usecases/panel/")):
        actual = {p.stem for p in _py_files(directory)}
        assert actual == expected, (
            "%s 的文件与分层表对不上：多出 %s，缺少 %s"
            % (label, actual - expected, expected - actual))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    targets = list(_py_files(IFACE)) + list(_py_files(UC)) + list(_py_files(PANEL))
    targets += [PKG / "overlay_host.py", PKG / "overlay_api.py", PKG / "panel_model.py",
                PKG / "adapters" / "overlay_ports.py"]
    for path in targets:
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > MAX_LINES:
            too_big[path.name] = lines
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)


# ─────────────── ② 红线：领域不摸 OS + 依赖单向 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for directory in (UC, PANEL):
        for path in _py_files(directory):
            tree = _tree(path)
            bad = _abs_imports(tree) & FORBIDDEN_OS
            if bad or _calls_plain_open(tree):
                offenders.append("%s: %s" % (path.name, sorted(bad) or ["open()"]))
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_touch_the_filesystem_directly():
    """两个用例层目录都只经端口碰文件系统（面板动作的直连 = 第二份实现）。

    判据抽在 `_fs_guard.py`（#65 推广到各域时共用同一条）。
    """
    assert_no_direct_fs_calls(UC, "覆盖层")
    assert_no_direct_fs_calls(PANEL, "面板动作")


def test_usecases_only_touch_siblings_and_data_models():
    """用例层只许认识同层兄弟与 `config` 的数据模型，其余一律走端口。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1:
            if not module:
                return set(names) <= UC_MODULES | PANEL_MODULES
            return module.split(".")[0] in UC_MODULES | PANEL_MODULES
        return (level, module) in UC_ALLOWED_MODULES

    offenders = []
    for directory in (UC, PANEL):
        for path in _py_files(directory):
            for level, module, names in _relative_froms(_tree(path)):
                if not allowed(level, module, names):
                    offenders.append("%s -> %s（level=%d）" % (path.name, module or "?", level))
    assert not offenders, "用例层 import 了不该认识的东西（应改走端口）：\n  " + "\n  ".join(offenders)


def test_interface_does_not_import_usecases_adapters_or_facades():
    offenders = []
    for path in _py_files(IFACE):
        tree = _tree(path)
        bad = {module for level, module, _names in _relative_froms(tree)
               if level >= 2 and module.split(".")[0] in IFACE_FORBIDDEN}
        if FACADES & _sibling_imports(tree) or bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad) or sorted(FACADES & _sibling_imports(tree))))
        absolute = _abs_imports(tree)
        if absolute & {"endfieldmodcontroller"}:
            offenders.append("%s -> endfieldmodcontroller（绝对导入会绕过方向约束）" % path.name)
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
    assert not cycles, "overlay/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


# ─────────────── ③ 端口实现与组合根 ───────────────


def _protocol_classes(module) -> dict[str, type]:
    return {name: value for name, value in vars(module).items()
            if isinstance(value, type) and getattr(value, "_is_protocol", False)}


def _methods(cls: type) -> set[str]:
    return {name for name, value in vars(cls).items()
            if not name.startswith("_") and callable(value)}


def test_every_port_method_is_implemented():
    missing: list[str] = []
    checked = 0
    for module in (uc_overlay_ports, uc_panel_ports):
        for name, protocol in _protocol_classes(module).items():
            wanted = _methods(protocol)
            if not wanted:
                continue
            adapter = getattr(adapters_module, "%sAdapter" % name, None)
            assert adapter is not None, "没有 %sAdapter 实现 %s 端口" % (name, name)
            missing.extend("%s.%s" % (name, item) for item in sorted(wanted - _methods(adapter)))
            checked += 1
    assert checked >= 9, "端口识别得太少（%d 个）" % checked
    assert not missing, "端口方法没实现（运行时 AttributeError）：\n  " + "\n  ".join(missing)


def test_composition_root_injects_a_full_port_set():
    cases = ((adapters_module.build_ports(), uc_overlay_ports, 6),
             (adapters_module.build_panel_ports(), uc_panel_ports, 4))
    for ports, module, least in cases:
        counts = 0
        for name, protocol in _protocol_classes(module).items():
            wanted = _methods(protocol)
            if not wanted:
                continue
            actual = getattr(ports, name.lower(), None)
            assert actual is not None, "注入的端口集里没有 %s" % name.lower()
            missing = sorted(item for item in wanted if not hasattr(actual, item))
            assert not missing, "注入的端口缺方法：%s.%s" % (name.lower(), missing)
            counts += 1
        assert counts >= least, "组合根注入的端口太少（%d 个）" % counts


def test_adapters_hold_no_business_rules():
    """适配器只转发：方法体里不许出现领域层的判定/编排函数名。"""
    tree = _tree(PKG / "adapters" / "overlay_ports.py")
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert not (names & ADAPTER_BANNED), "适配器里出现了业务判断：%s" % sorted(names & ADAPTER_BANNED)


def test_facades_inject_ports_and_stay_thin():
    """门面只做"端口从哪来"：不许自己摸 Win32 / 线程 / 文件（看 AST，不看注释）。"""
    #: 门面里出现即"逻辑搬进了门面"的**调用**（等价于直接动手，绕过了端口）。
    banned_calls = {"open", "read_text", "WinDLL", "GetWindowLongW", "SetWindowLongW",
                    "GetWindowLongA", "SendInput", "PostMessageW", "SetWindowPos"}
    for name in ("overlay_host.py", "overlay_api.py", "panel_model.py"):
        tree = _tree(PKG / name)
        calls = {node.func.attr for node in ast.walk(tree)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)}
        calls |= {node.func.id for node in ast.walk(tree)
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
        assert not (calls & banned_calls), (
            "%s 里出现了直接动手的调用：%s" % (name, sorted(calls & banned_calls)))
        imported = _abs_imports(tree)
        assert not (imported & {"ctypes", "threading", "subprocess", "winreg", "webview"}), (
            "%s 直接导入了 OS/GUI 模块：%s" % (name, sorted(imported)))
    host_src = (PKG / "overlay_host.py").read_text(encoding="utf-8")
    api_src = (PKG / "overlay_api.py").read_text(encoding="utf-8")
    model_src = (PKG / "panel_model.py").read_text(encoding="utf-8")
    assert "_build_ports()" in host_src, "OverlayHost 门面没有注入端口"
    assert "_build_panel_ports(" in api_src, "OverlayApi 门面没有注入端口"
    assert "_build_panel_ports()" in model_src, "panel_model 门面没有注入端口"
    assert "def create_service(" in host_src, "门面缺组合根 create_service"


def test_service_keeps_the_38_contract():
    """#38 的接线点：`create_service(config, webview, api, log=None)` → start / shutdown / status。"""
    import inspect

    signature = inspect.signature(overlay_host.create_service)
    assert list(signature.parameters) == ["config", "webview", "api", "log"], signature
    for name in ("start", "shutdown", "status"):
        assert callable(getattr(uc_service.OverlayService, name, None)), "服务缺 %s()" % name
    assert overlay_host.OverlayService is uc_service.OverlayService
    # start() 必须是"待命不建窗"：源码里不许直接调 create_window
    source = (UC / "service.py").read_text(encoding="utf-8")
    start_body = source.split("def start(self) -> None:", 1)[1].split("def shutdown", 1)[0]
    assert "create_window" not in start_body, "start() 不该建窗（建窗在监督线程里）"


# ─────────────── ④ 门面：对外符号不变 ───────────────


def test_facade_reexports_the_same_objects():
    """非编排函数/数据是**同一个对象**（patch 与状态共享才不会失真）。"""
    assert overlay_host.overlay_html_path is iface_html.overlay_html_path
    assert overlay_host.injected_in_process is iface_process.injected_in_process
    assert overlay_host.compute_bounds is uc_geometry.compute_bounds
    assert overlay_host.parse_hotkey is uc_hotkey.parse_hotkey
    assert overlay_host.format_hotkey is uc_hotkey.format_hotkey
    assert overlay_host.evaluate_overlay_gate is uc_gate.evaluate_overlay_gate
    assert overlay_host.overlay_ready is uc_gate.overlay_ready
    assert overlay_host._PANEL_ALPHA == uc_style._PANEL_ALPHA
    assert overlay_host._PANEL_ALPHA_LIGHT == uc_style._PANEL_ALPHA_LIGHT
    assert overlay_host._PANEL_RADIUS == uc_style._PANEL_RADIUS
    assert overlay_host._DEFAULT_SIZE == uc_style.DEFAULT_SIZE
    # 两个类是"门面注入版"，必须是用例层那个的真子类（行为一处不改）
    assert issubclass(overlay_host.OverlayHost, uc_host.OverlayHost)
    assert issubclass(overlay_api.OverlayApi, uc_panel_api.OverlayApi)
    # 面板兼容门面：纯判断与类型是同一个对象
    assert panel_model.current_index is uc_panel_state.current_index
    assert panel_model.ActionView is uc_panel_views.ActionView
    assert panel_model.PanelDataError is uc_panel_views.PanelDataError
    assert panel_model.ActionThrottle is uc_throttle.ActionThrottle
    assert panel_model.MIN_ACTION_INTERVAL_SECONDS == uc_throttle.MIN_ACTION_INTERVAL_SECONDS


def test_facade_keeps_every_public_symbol():
    missing = [name for name in FACADE_SYMBOLS if not hasattr(overlay_host, name)]
    assert not missing, "门面少了这些对外符号（调用方会 AttributeError）：%s" % missing
    lost = [name for name in overlay_host.__all__ if not hasattr(overlay_host, name)]
    assert not lost, "门面导出了不存在的名字：%s" % lost
    panel_missing = [name for name in PANEL_FACADE_SYMBOLS if not hasattr(panel_model, name)]
    assert not panel_missing, "panel_model 少了这些对外符号：%s" % panel_missing
    # 覆盖层模块属性（测试按 overlay_api.hot_reload.send_f10 打桩）
    for name in ("hot_reload", "launcher", "panel_model", "OverlayApi", "ReloadScheduler",
                 "RELOAD_DEBOUNCE_SECONDS"):
        assert hasattr(overlay_api, name), "overlay_api 少了 %s" % name


def test_js_api_method_names_are_unchanged():
    """前端在调这些名字：少一个就是运行时的 `undefined is not a function`。"""
    actual = {name for name, value in vars(uc_panel_api.OverlayApi).items()
              if not name.startswith("_") and callable(value)}
    assert actual == JS_API_NAMES, (
        "js_api 方法名变了：多出 %s，缺少 %s"
        % (sorted(actual - JS_API_NAMES), sorted(JS_API_NAMES - actual)))

# ─────────────── ⑤ 面板要能滚（不能挤压） ───────────────


def test_overlay_body_scrolls_instead_of_squeezing() -> None:
    """内容多了要**滚**，不能把卡片压扁（2026-12-14 用户：「项多了会挤压，应该可滚动」）。

    结构契约：`.ov-body` 是 flex 列 + `overflow-y: auto`，所以它的**直接子项**必须
    `flex: none`（不许被 flex-shrink 压）。否则 Mod 卡/档位行一多就一起变矮、文字被裁，
    滚动条永远不出现 —— 渲染出来看不出"少了一条 CSS"，只能靠这条钉住。
    """
    css = (Path(__file__).resolve().parents[2] / "frontend" / "src" / "overlay"
           / "overlay.css").read_text(encoding="utf-8")
    body = re.search(r"\.ov-body\s*\{([^}]*)\}", css)
    assert body is not None, "覆盖层面板缺 .ov-body 规则"
    assert "overflow-y: auto" in body.group(1), ".ov-body 必须自己滚"
    children = re.search(r"\.ov-body\s*>\s*\*\s*\{([^}]*)\}", css)
    assert children is not None and "flex: none" in children.group(1), (
        ".ov-body 的直接子项必须 flex:none —— 否则项一多就被压扁而不是滚动")
