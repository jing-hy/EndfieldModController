# SPDX-License-Identifier: AGPL-3.0-only
"""外壳端口的实现：把 `usecases/app/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：

* **零判断**：这里只做转发与形状适配（AST 测试禁止出现 if/for/while/BoolOp/IfExp）；
  "要不要接管锁 / 先停谁 / 什么时候建窗"一律在 `usecases/app/`；
* **转发用模块属性**（`launcher._append_log`、`overlay_host.overlay_html_path`），
  不用 `from ... import x` —— 测试按模块属性打桩时才能生效；
* **旧名字经门面**：`_instance_root / _read_lock / _pid_alive / _process_fingerprint /
  _our_windows / _taskkill_pid / _log_reclaim / _lock_age_seconds / _lock_path /
  _index_html / _cleanup_stale_mei_dirs` 这些**拆包前就存在的模块级函数**，
  `tests/misc/*` 与 `scripts/who_is_running.py` 直接按 `app.<旧名>` 打桩/取用 ——
  所以必须经门面 `app` 取（调用时再取模块，patch 才作用到运行时）。
  拆包后**新出现**的原语（`write_lock / unlink / exists / current_pid`）没有旧名可兼容，
  直接转发到 `shell/`。
* **不 import `usecases/`**：端口是 Protocol，本文件不认识用例层的实现。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import diagnostics, edition, launcher, overlay_api, overlay_host, startup_trace
from .. import ui_automation, watchsample
from ..config import AppConfig
from ..shell import desktop as _desktop
from ..shell import paths as _shell_paths
from ..shell import runtime as _runtime
from ..shell import single_instance as _si
from ..shell import temp as _temp
from ..shell import webview as _webview


class AppPorts:
    """十四个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("paths", "instance", "temp", "webview", "desktop", "trace", "logs", "config",
                 "environment", "runtime", "application", "automation", "overlay", "launch")

    def __init__(self) -> None:
        self.paths = PathsAdapter()
        self.instance = InstanceAdapter()
        self.temp = TempAdapter()
        self.webview = WebviewAdapter()
        self.desktop = DesktopAdapter()
        self.trace = TraceAdapter()
        self.logs = LogsAdapter()
        self.config = ConfigAdapter()
        self.environment = EnvironmentAdapter()
        self.runtime = RuntimeAdapter()
        self.application = ApplicationAdapter()
        self.automation = AutomationAdapter()
        self.overlay = OverlayAdapter()
        self.launch = LaunchAdapter()


def build_ports() -> AppPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return AppPorts()


def _facade() -> Any:
    """门面模块 `endfieldmodcontroller.app`（**调用时**再取）。

    两个理由：① 门面在自身模块体里就 import 本文件，顶层 import 门面会形成循环；
    ② 测试按 `app.<旧名>` 打桩，只有调用时取属性，替换才会作用到运行时。
    """
    from .. import app as _app

    return _app


class PathsAdapter:
    """在哪。"""

    def resource_root(self) -> Any:
        return _facade()._resource_root()

    def index_html(self) -> Any:
        return _facade()._index_html()

    def instance_root(self) -> Any:
        return _facade()._instance_root()

    def lock_path(self) -> Any:
        # 数据根经门面取 —— 测试按 `app._instance_root` 打桩换根时，锁才会跟着换地方。
        return _shell_paths.lock_path(_facade()._instance_root())


class InstanceAdapter:
    """单实例锁的原语。"""

    def exists(self, lock: Any) -> bool:
        return _si.exists(Path(lock))

    def read_lock(self, lock: Any) -> dict[str, Any]:
        return _facade()._read_lock(Path(lock))

    def write_lock(self, lock: Any) -> bool:
        return _si.write_lock(Path(lock))

    def unlink(self, lock: Any) -> None:
        return _si.unlink(Path(lock))

    def lock_age_seconds(self, lock: Any) -> float | None:
        return _facade()._lock_age_seconds(Path(lock))

    def pid_alive(self, pid: int) -> bool:
        return _facade()._pid_alive(pid)

    def process_fingerprint(self, pid: int) -> str:
        return _facade()._process_fingerprint(pid)

    def our_windows(self) -> list[int]:
        return _facade()._our_windows()

    def focus_window(self) -> bool:
        return _si.focus_our_window()

    def taskkill(self, pid: int) -> None:
        return _facade()._taskkill_pid(pid)

    def current_pid(self) -> int:
        return _si.current_pid()


class TempAdapter:
    """onefile 的临时残留。"""

    def drop_leaked_env(self) -> list[str]:
        return _temp.drop_leaked_env()

    def cleanup_stale_mei_dirs(self) -> list[str]:
        return _facade()._cleanup_stale_mei_dirs()


class WebviewAdapter:
    """窗口与 GUI 循环。"""

    def available(self) -> bool:
        return _webview.available()

    def background_color(self, theme: Any) -> str:
        return _webview.background_color(theme)

    def create_main_window(self, title: str, url: str, js_api: Any,
                           background_color: str) -> Any:
        return _webview.create_main_window(title, url, js_api, background_color)

    def create_overlay_window(self, title: str, url: str, js_api: Any) -> Any:
        return _webview.create_overlay_window(title, url, js_api)

    def attach_closing(self, window: Any, handler: Callable[[], bool]) -> None:
        return _webview.attach_closing(window, handler)

    def start(self, on_ready: Callable[[], Any] | None = None) -> None:
        return _webview.start(on_ready)


class DesktopAdapter:
    """桌面搬迁。"""

    def relocate_if_needed(self) -> dict[str, Any] | None:
        return _desktop.relocate_if_needed()

    def schedule_source_cleanup(self) -> None:
        return _desktop.schedule_source_cleanup()


class TraceAdapter:
    """启动时间线。"""

    def mark(self, name: str) -> Any:
        return startup_trace.mark(name)


class LogsAdapter:
    """运行日志。"""

    def append(self, config: Any, message: str) -> None:
        return launcher._append_log(config, message)

    def auto_clear(self, config: Any) -> dict[str, Any]:
        return diagnostics.auto_clear_logs(config)

    def reclaim_notice(self, pid: int, age: float) -> None:
        return _facade()._log_reclaim(pid, age)


class ConfigAdapter:
    """读配置。"""

    def load(self) -> Any:
        return AppConfig.load()


class EnvironmentAdapter:
    """版本形态。"""

    def is_lite(self) -> bool:
        return edition.is_lite()


class RuntimeAdapter:
    """进程/线程原语。"""

    def monotonic(self) -> float:
        return _runtime.monotonic()

    def now(self) -> float:
        return _runtime.now()

    def new_event(self) -> Any:
        return _runtime.new_event()

    def start_thread(self, name: str, target: Callable[[], None]) -> None:
        return _runtime.start_thread(name, target)

    def at_exit(self, hook: Callable[[], None]) -> None:
        return _runtime.at_exit(hook)

    def hard_exit(self, code: int) -> None:
        return _runtime.hard_exit(code)

    def command_line(self) -> list[str]:
        return _runtime.command_line()

    def stdout_utf8(self) -> None:
        return _runtime.stdout_utf8()

    def print_line(self, text: str) -> None:
        return _runtime.print_line(text)


class ApplicationAdapter:
    """界面接口载体。"""

    def create_api(self) -> Any:
        # 延迟 import：`api/` 很重（牵动各域 mixin），而门面在自身模块体里就要 import 本文件。
        from ..api import EndfieldModControllerApi

        return EndfieldModControllerApi()


class AutomationAdapter:
    """本机无障碍通道。"""

    def start(self, config: Any, *, log: Callable[[str], None],
              port: int = 0) -> dict[str, Any]:
        return ui_automation.start(config, log=log, port=port)

    def stop(self) -> None:
        return ui_automation.stop()


class OverlayAdapter:
    """临时缝：直接转发现有 `overlay_host` / `overlay_api` 的符号（等覆盖层域分层后替换）。"""

    def html_path(self) -> Any:
        return overlay_host.overlay_html_path()

    def html_ready(self) -> bool:
        return overlay_host.overlay_html_path().is_file()

    def default_hotkey(self) -> str:
        return overlay_host.DEFAULT_HOTKEY

    def panel_alpha(self) -> float:
        return overlay_host._PANEL_ALPHA

    def panel_alpha_light(self) -> float:
        return overlay_host._PANEL_ALPHA_LIGHT

    def create_api(self, api: Any, *, hotkey: str, scale: float) -> Any:
        return overlay_api.OverlayApi(api, hotkey=hotkey, scale=scale)

    def create_host(self, window: Any, *, hotkey: str, alpha: float, scale: float,
                    log: Callable[[str], None],
                    on_moved: Callable[[int, int], None]) -> Any:
        return overlay_host.OverlayHost(
            window, hotkey=hotkey, alpha=alpha, scale=scale, log=log, on_moved=on_moved,
        )

    def ready(self, running_since: float, now: float) -> bool:
        return overlay_host.overlay_ready(running_since, now)

    def injected_in_process(self, pid: int) -> bool:
        return overlay_host.injected_in_process(pid)

    def evaluate_gate(self, *, running: bool, running_since: float, now: float,
                      launch_intent_at: float, xxmi_seen: bool,
                      injected: bool) -> dict[str, Any]:
        return overlay_host.evaluate_overlay_gate(
            running=running,
            running_since=running_since,
            now=now,
            launch_intent_at=launch_intent_at,
            xxmi_seen=xxmi_seen,
            injected=injected,
        )


class LaunchAdapter:
    """一键启动域的旁观事实。"""

    def xxmi_process_running(self, config: Any) -> bool:
        return launcher.xxmi_process_running(config)

    def forget_watch_evidence(self) -> None:
        return watchsample.forget_process()
