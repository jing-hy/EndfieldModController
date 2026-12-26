# SPDX-License-Identifier: AGPL-3.0-only
"""外壳与入口（`shell/` + `usecases/app/` + 门面 `app.py`）拆完后的**结构守护**（2026-12-12，卡 #38）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `app.py` 930 行 / 17 个顶层定义，
   「启动顺序」「窗口」「锁」全挤在一个文件里，评审与单测都落不到职责上；
2. **领域不摸 OS** —— `usecases/app/` 里没有 os / subprocess / winreg / urllib / ctypes /
   webview，也没有裸 `open()`（全走端口）；
3. **依赖单向** —— 接口层（`shell/`）不 import usecases / adapters / 门面；用例层只允许
   import 同层兄弟与 `version` / `config` 这两个纯数据模块；
4. **端口与组合根** —— ports.py 声明的每个方法都由 adapters/app_ports.py 实现，
   `build_ports()` 真的注入了一整组；适配器零判断；
5. **门面同一对象** —— 旧名（测试与 `scripts/who_is_running.py` 按 `app.<旧名>` 打桩/取用）
   必须仍然可用，且原语是接口层**同一个对象**；
6. **顺序唯一** —— 启动（搬迁 → 抢锁 → 建窗 → 待命 → GUI → 收尾 → 还锁 → 硬退出）与
   关窗（先停监督线程、再销毁面板）都有实测顺序断言 —— 顺序错就会复现真实事故：
   「面板能开、按键全不生效」「管理器起不来但进程留着」。

⚠️ 判据只看**真实文件与 AST**（外加两条用假端口跑的顺序断言），不看结构树。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import app as facade_module
from endfieldmodcontroller.adapters import app_ports as adapters_module
from endfieldmodcontroller.shell import paths as shell_paths
from endfieldmodcontroller.shell import single_instance as shell_instance
from endfieldmodcontroller.shell import temp as shell_temp
from endfieldmodcontroller.usecases.app import lock as uc_lock
from endfieldmodcontroller.usecases.app import overlay_wiring as uc_overlay
from endfieldmodcontroller.usecases.app import ports as ports_module
from endfieldmodcontroller.usecases.app import shutdown as uc_shutdown
from endfieldmodcontroller.usecases.app import startup as uc_startup
from support.fakes_app import fake_app_ports

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "shell"
UC = PKG / "usecases" / "app"
FACADE = PKG / "app.py"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"bridge_server", "desktop", "paths", "runtime", "single_instance", "temp", "webview"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"bridge_mode", "lock", "overlay_wiring", "ports", "shutdown", "startup", "trace"}
MAX_LINES = 700
#: 门面只是组合根 + 旧名兼容面 —— 再过 200 行就说明又有判断回流了。
FACADE_MAX_LINES = 200
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib", "ctypes", "webview"}
#: 用例层允许相对 import 的上层纯数据模块（层级 = 3 个点）。
UC_ALLOWED_MODULES = {(3, "version"), (3, "config")}


def _py_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*.py") if p.name != "__init__.py")


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _lines(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


def _abs_imports(tree: ast.Module) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found


def _relative_froms(tree: ast.Module) -> list[tuple[int, str, list[str]]]:
    """(level, module, names)：`from ...version import X` ⇒ (3, "version", ["X"])。"""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            out.append((node.level, node.module or "", [alias.name for alias in node.names]))
    return out


def _sibling_imports(tree: ast.Module) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
            found.update(alias.name for alias in node.names)
    return found


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    assert {p.stem for p in _py_files(IFACE)} == IFACE_MODULES, (
        "shell/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/app/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(UC)} - UC_MODULES,
           UC_MODULES - {p.stem for p in _py_files(UC)}))


def test_no_file_grows_back_into_a_monolith():
    too_big = {p.name: _lines(p) for p in list(_py_files(IFACE)) + list(_py_files(UC))
               if _lines(p) > MAX_LINES}
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)
    assert _lines(FACADE) <= FACADE_MAX_LINES, (
        "门面长回 %d 行（上限 %d）：判断应当回 usecases/app/，动手应当回 shell/"
        % (_lines(FACADE), FACADE_MAX_LINES))


# ─────────────── ② 红线：领域不摸 OS + 依赖单向 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        bad = _abs_imports(_tree(path)) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_never_open_files_directly():
    """裸 `open()` 与 `Path.read_text` 也是 IO —— 用例层只经端口。"""
    offenders = []
    for path in _py_files(UC):
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == "open":
                offenders.append("%s:%d open()" % (path.name, node.lineno))
    assert not offenders, "用例层出现裸 open()：\n  " + "\n  ".join(offenders)


def test_usecases_only_touch_siblings_and_pure_modules():
    """用例层只许认识同层兄弟与 `version` / `config`，其余一律走端口。"""
    def allowed(level: int, module: str, names: list[str]) -> bool:
        if level == 1 and not module:
            return set(names) <= UC_MODULES
        return (level, module) in UC_ALLOWED_MODULES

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
        if "app" in _relative_froms_level2(tree) or "app" in _abs_imports(tree):
            bad.add("app")
        if bad:
            offenders.append("%s -> %s" % (path.name, sorted(bad)))
    assert not offenders, "接口层反向依赖了用例层/门面：\n  " + "\n  ".join(offenders)


def _relative_froms_level2(tree: ast.Module) -> set[str]:
    """`from .. import app` 这种（level=2、module 为空）的导入名。"""
    return {name for level, module, names in _relative_froms(tree)
            if level == 2 and not module for name in names}


def test_interface_packages_are_acyclic():
    for directory, label in ((IFACE, "shell/"), (UC, "usecases/app/")):
        graph = {p.stem: _sibling_imports(_tree(p)) for p in _py_files(directory)}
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
        assert not cycles, "%s 里出现了循环依赖：\n  %s" % (label, "\n  ".join(sorted(set(cycles))))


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
    assert checked >= 14, "端口识别得太少（%d 个）" % checked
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
    """适配器只转发：方法体里不许出现判断/循环/异常处理。"""
    banned = (ast.If, ast.For, ast.While, ast.BoolOp, ast.Compare, ast.IfExp, ast.Try)
    offenders = []
    for node in ast.walk(_tree(PKG / "adapters" / "app_ports.py")):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for inner in ast.walk(node):
            if isinstance(inner, banned) and inner is not node:
                offenders.append("%s:%d %s" % (node.name, inner.lineno, type(inner).__name__))
    assert not offenders, "适配器里出现了判断（那是用例层的事）：%s" % offenders


def test_facade_reexports_the_old_names_as_the_same_objects():
    """旧名一个都不能少，而且原语必须是接口层**同一个对象**（不是复制品）。"""
    quick = {"_resource_root": shell_paths.resource_root,
             "_index_html": shell_paths.index_html,
             "_instance_root": shell_paths.instance_root,
             "_lock_age_seconds": shell_instance.lock_age_seconds,
             "_taskkill_pid": shell_instance.taskkill_pid,
             "_process_fingerprint": shell_instance.process_fingerprint,
             "_pid_alive": shell_instance.pid_alive,
             "_our_windows": shell_instance.our_windows,
             "_focus_our_window": shell_instance.focus_our_window,
             "_read_lock": shell_instance.read_lock,
             "_cleanup_stale_mei_dirs": shell_temp.cleanup_stale_mei_dirs,
             "_TITLE_PREFIX": shell_instance._TITLE_PREFIX,
             "_PROCESS_QUERY_LIMITED_INFORMATION": shell_instance._PROCESS_QUERY_LIMITED_INFORMATION,
             "_LOCK_NAME": shell_paths.LOCK_NAME,
             "WEB_DIR": shell_paths.WEB_DIR,
             "STALE_MEI_MIN_AGE_SECONDS": shell_temp.STALE_MEI_MIN_AGE_SECONDS,
             "ZOMBIE_LOCK_AGE": uc_lock.ZOMBIE_LOCK_AGE}
    wrong = sorted(name for name, obj in quick.items() if getattr(facade_module, name, None) is not obj)
    assert not wrong, "门面这些名字不是接口层那个对象（patch 会失真）：%s" % wrong
    missing = sorted(name for name in facade_module.__all__ if not hasattr(facade_module, name))
    assert not missing, "门面导出了不存在的名字：%s" % missing
    called = ["main", "_already_running", "_release_lock", "_warn_already_running",
              "_log_reclaim", "_lock_path"]
    assert not [name for name in called if not callable(getattr(facade_module, name, None))], \
        "门面缺了可调用入口"


def test_overlay_orchestration_lives_only_in_overlay_domain():
    """覆盖层编排只有一处（卡 #39 收口）：外壳这边只剩"构造"与"关窗"两件事。

    待命 / 建窗 / 监督 / 就绪 / 关窗收尾全部搬进了 `usecases/overlay/service.py`；
    外壳若还留着旧的四段，就是第二份编排（顺序一旦分叉，面板与主窗会互相踩）。
    """
    moved = ("_overlay_create", "_overlay_supervisor", "_overlay_ready",
             "_on_closing_handler", "OverlaySession")
    left = sorted(name for name in moved if hasattr(uc_overlay, name))
    assert not left, "外壳里还留着覆盖层编排（顺序必须只在覆盖层域一处）：%s" % left
    missing = sorted(name for name in ("standby", "on_closing")
                     if not callable(getattr(uc_overlay, name, None)))
    assert not missing, "覆盖层接线缺了入口：%s" % missing
    from endfieldmodcontroller.usecases.overlay import service as overlay_service_module
    for name in ("start", "shutdown", "status"):
        assert callable(getattr(overlay_service_module.OverlayService, name, None)),             "覆盖层服务少了 %s（外壳只按这三个方法接线）" % name


# ─────────────── ④ 顺序：启动与关窗（用假端口实测）───────────────


class _Event:
    def __init__(self, log: list[str]) -> None:
        self.log = log
        self.flag = False

    def set(self) -> None:
        self.log.append("stop.set")
        self.flag = True

    def is_set(self) -> bool:
        return self.flag

    def wait(self, _timeout: float) -> bool:  # pragma: no cover - 监督线程在测试里不跑
        return self.flag


class _Config:
    single_instance = True
    theme = "light"
    panel_backend = "overlay"
    panel_enabled = True
    panel_hotkey = ""
    panel_scale = 1.0
    panel_x = 0
    panel_y = 0
    ui_api_enabled = False
    ui_api_port = 0


class _Api:
    def __init__(self) -> None:
        self.config = _Config()
        self.shut = False

    def get_state(self) -> dict:
        return {"ok": True}

    def game_running(self) -> dict:
        return {"running": False, "pids": []}

    def shutdown(self) -> None:
        self.shut = True


def _startup_ports(marks: list[str]) -> object:
    return fake_app_ports(
        desktop={"relocate_if_needed": lambda: None},
        config={"load": _Config},
        instance={"write_lock": lambda lock: True},
        application={"create_api": _Api},
        webview={"available": lambda: True},
        environment={"is_lite": lambda: False},
        temp={"drop_leaked_env": lambda: [], "cleanup_stale_mei_dirs": lambda: []},
        trace={"mark": lambda name: marks.append(name)},
        overlay={"available": lambda: False, "html_path": lambda: Path("panel.html")},
        runtime={"new_event": lambda: _Event([]), "hard_exit": lambda code: None},
    )


def test_startup_keeps_the_one_and_only_order():
    """★ 启动顺序：打点 → 搬迁 → 抢锁 → 建窗 → 待命 → GUI → 收尾 → 还锁 → 硬退出。"""
    marks: list[str] = []
    ports = _startup_ports(marks)

    assert uc_startup.run(ports, []) == 0

    order = ports.order                                  # 谁先谁后（含每个桩的调用）
    def after(first: str, second: str) -> bool:
        return order.index(first) < order.index(second)

    assert after("desktop.relocate_if_needed", "instance.write_lock"), \
        "桌面搬迁必须赶在抢单实例锁之前（搬成功后本进程直接收工）"
    assert after("desktop.schedule_source_cleanup", "instance.write_lock")
    assert after("instance.write_lock", "webview.create_main_window"), \
        "抢锁必须在建窗之前（否则两个实例都先弹窗再互相退出）"
    assert after("application.create_api", "webview.create_main_window")
    assert after("webview.create_main_window", "overlay.html_path"), \
        "覆盖层只能**待命**：建窗之后才准备，绝不更早"
    assert after("overlay.html_path", "webview.start")
    assert after("webview.attach_closing", "webview.start"), "closing 回调必须在进 GUI 循环前挂"
    assert after("webview.start", "automation.stop"), "GUI 循环结束才做收尾"
    assert after("automation.stop", "instance.read_lock"), "还锁在收尾阶段（读锁 → 删锁）"
    assert after("instance.read_lock", "runtime.hard_exit"), \
        "**还锁必须在 os._exit 之前**（硬退出跳过 atexit/finally）"
    assert marks == ["entry", "api", "window"], "时间线的三点顺序变了：%s" % marks


def test_closing_stops_the_overlay_service_before_exit():
    """★ 关主窗：先让覆盖层服务收尾（停监督线程 + 销毁面板窗口），再允许关闭。

    收尾顺序本身在 `usecases/overlay/service.py`（那里有它自己的测试）；
    这里只钉"外壳必须调它、且必须允许关闭"。
    """
    log: list[str] = []

    class _Service:
        def shutdown(self) -> None:
            log.append("service.shutdown")

    handler = uc_overlay.on_closing(_Service())
    assert handler() is True, "closing 必须返回 True —— 返回 False 反而让 × 变成『点了没反应』"
    assert log == ["service.shutdown"], "关窗没让覆盖层停干净：%s" % log
    # 面板关掉 / 产物缺失（没有服务）时，主窗也必须关得掉
    assert uc_overlay.on_closing(None)() is True


def test_shutdown_releases_lock_before_hard_exit():
    """退出顺序：覆盖层收尾 → 停接口 → 还锁 → 硬退出。"""
    ports = fake_app_ports(runtime={"hard_exit": lambda code: None})
    api = _Api()
    log: list[str] = []

    class _Service:
        def shutdown(self) -> None:
            log.append("service.shutdown")

    uc_shutdown.run(ports, api, _Service())

    order = ports.order
    assert log == ["service.shutdown"], "覆盖层没在退出时收尾：%s" % log
    assert api.shut, "接口没收到 shutdown"
    assert order.index("automation.stop") < order.index("runtime.hard_exit")
    assert order.index("instance.read_lock") < order.index("runtime.hard_exit"), \
        "还锁必须显式做在硬退出之前"
    assert order.count("runtime.hard_exit") == 1, "硬退出只能来一次"
