# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层 + 面板动作的端口实现：把两个用例层声明的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。该不该显示、贴哪、点一下落到第几档，一律在
  `usecases/overlay/` 与 `usecases/panel/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前的写法一一对应；
* **转发用模块属性**（`_core.set_user_var_full`、`_hot_reload.send_f10`），不用
  `from ... import set_user_var_full` —— 测试按 `overlay_api.hot_reload.send_f10`
  打桩时才能生效（那是同一个模块对象）。
"""
from __future__ import annotations

import queue
import threading
from pathlib import Path
from typing import Any, Callable

from .. import core as _core
from .. import hot_reload as _hot_reload
from .. import launcher as _launcher
from ..overlay import hotkey as _hotkey
from ..overlay import html as _html
from ..overlay import process as _process
from ..overlay import screen as _screen
from ..overlay import window as _window


# ── 覆盖层：屏幕 / 窗口 / 热键 / 进程 / 窗口外壳 / 游戏状态 ──────────────────


class ScreenAdapter:
    """屏幕与光标。"""

    def work_area_of_foreground(self) -> tuple[int, int, int, int]:
        return _screen.work_area_of_foreground()

    def virtual_screen(self) -> tuple[int, int, int, int]:
        return _screen.virtual_screen()

    def cursor_pos(self) -> tuple[int, int] | None:
        return _screen.cursor_pos()

    def dpi_scale(self, hwnd: int) -> float:
        return _screen.dpi_scale(hwnd)

    def left_button_down(self) -> bool:
        return _screen.left_button_down()


class WindowsAdapter:
    """窗口原语。"""

    def resolve_hwnd(self, window: Any, timeout: float = 3.0) -> int:
        return _window.resolve_hwnd(window, timeout)

    def foreground(self) -> int:
        return _window.foreground()

    def force_foreground(self, hwnd: int) -> bool:
        return _window.force_foreground(hwnd)

    def drop_noactivate(self, hwnd: int) -> None:
        return _window.drop_noactivate(hwnd)

    def pin_frame(self, hwnd: int) -> None:
        return _window.pin_frame(hwnd)

    def style_panel(self, hwnd: int, level: int, radius: int) -> dict[str, Any]:
        return _window.style_panel(hwnd, level, radius)

    def apply_round_region(self, hwnd: int, radius: int) -> int:
        return _window.apply_round_region(hwnd, radius)

    def park_offscreen(self, hwnd: int, size: tuple[int, int]) -> None:
        return _window.park_offscreen(hwnd, size)

    def place(self, hwnd: int, x: int, y: int, width: int, height: int) -> None:
        return _window.place(hwnd, x, y, width, height)

    def show_no_activate(self, hwnd: int) -> None:
        return _window.show_no_activate(hwnd)

    def hide(self, hwnd: int) -> None:
        return _window.hide(hwnd)

    def set_position(self, hwnd: int, x: int, y: int, width: int, height: int) -> None:
        return _window.set_position(hwnd, x, y, width, height)

    def window_rect(self, hwnd: int) -> tuple[int, int, int, int] | None:
        return _window.window_rect(hwnd)


class HotkeysAdapter:
    """全局热键。"""

    def register(self, mods: int, vk: int) -> bool:
        return _hotkey.register(mods, vk)

    def unregister(self) -> None:
        return _hotkey.unregister()

    def run_loop(self, on_hotkey: Callable[[], Any], stop: Any) -> None:
        return _hotkey.run_loop(on_hotkey, stop)

    def quit_thread(self, thread_id: int) -> None:
        return _hotkey.quit_thread(thread_id)


class ProcessAdapter:
    """游戏进程的注入证据。"""

    def injected(self, pid: int) -> bool:
        return _process.injected_in_process(pid)

    def probe(self, pid: int) -> dict[str, bool]:
        return _process.probe(pid)

    def forget(self) -> None:
        return _process.forget()


_BRIDGE_GUI_HOST: "BridgeGuiHost | None" = None


class BridgeGuiHost:
    """无窗 `--bridge` 模式专用的主线程 pywebview 事件循环托管器。

    pywebview（WinForms）必须在 STA 主线程运行 `webview.start()` 才会创建真实的
    `window.native.Handle`；原 GUI 模式由主窗口启动事件循环，而 `--bridge` 模式没有
    主窗口。这里让主线程待命：监督线程需要建面板窗口时投递请求，主线程执行
    `create_window()` + `start()`，直到桥接关停时销毁窗口并退出循环。
    """

    def __init__(self, webview: Any) -> None:
        self._webview = webview
        self._requests: "queue.Queue[tuple[Callable[[], Any], threading.Event, dict[str, Any]] | None]" = queue.Queue()
        self._stop = threading.Event()
        self._started = False
        self._lock = threading.Lock()
        self._windows: list[Any] = []

    def create_window(self, factory: Callable[[], Any], timeout: float = 15.0) -> Any:
        done = threading.Event()
        box: dict[str, Any] = {}
        self._requests.put((factory, done, box))
        if not done.wait(timeout=timeout):
            raise RuntimeError("主线程创建覆盖层窗口超时")
        if "error" in box:
            raise box["error"]
        return box.get("window")

    def request_stop(self) -> None:
        self._stop.set()
        self._requests.put(None)
        for win in list(self._windows):
            try:
                win.destroy()
            except Exception:  # noqa: BLE001
                pass

    def serve_until_stopped(self) -> None:
        while not self._stop.is_set():
            item = self._requests.get()
            if item is None or self._stop.is_set():
                break
            factory, done, box = item
            try:
                win = factory()
                self._windows.append(win)
                box["window"] = win
            except Exception as exc:  # noqa: BLE001
                box["error"] = exc
                done.set()
                continue
            with self._lock:
                if self._started:
                    done.set()
                    continue
                self._started = True
            # 第一次建窗：在 STA 主线程启动 pywebview 事件循环，回调就绪后立刻放行监督线程
            def _on_ready() -> None:
                done.set()

            try:
                self._webview.start(_on_ready)
            except Exception as exc:  # noqa: BLE001
                if not done.is_set():
                    box["error"] = exc
                    done.set()
            finally:
                with self._lock:
                    self._started = False
                self._windows.clear()
            if self._stop.is_set():
                break


def activate_bridge_gui_host(webview: Any) -> BridgeGuiHost | None:
    if webview is None:
        return None
    global _BRIDGE_GUI_HOST
    host = BridgeGuiHost(webview)
    _BRIDGE_GUI_HOST = host
    return host


def deactivate_bridge_gui_host() -> None:
    global _BRIDGE_GUI_HOST
    host = _BRIDGE_GUI_HOST
    _BRIDGE_GUI_HOST = None
    if host is not None:
        host.request_stop()


class ShellAdapter:
    """覆盖层窗口本身（pywebview 那层）。

    建窗参数（frameless / on_top / transparent / focus=False / hidden…）是**平台细节**，
    不是判断：`focus=False` 与首帧显隐的取舍见 `usecases/overlay/host.py` 文件头。
    """

    def __init__(self, webview: Any = None) -> None:
        self._webview = webview

    def html_path(self) -> Path:
        return _html.overlay_html_path()

    def page_ready(self) -> bool:
        return _html.overlay_html_path().is_file()

    def create_window(self, js_api: Any, size: tuple[int, int]) -> Any:
        def _build() -> Any:
            return self._webview.create_window(
                "统一面板",
                str(_html.overlay_html_path()),
                js_api=js_api,
                width=int(size[0]),
                height=int(size[1]),
                frameless=True,
                on_top=True,
                transparent=True,
                focus=False,
                resizable=False,
                easy_drag=False,
                hidden=True,
                text_select=False,
            )

        host = _BRIDGE_GUI_HOST
        if host is not None:
            return host.create_window(_build)
        return _build()

    def destroy_window(self, window: Any) -> None:
        window.destroy()


class GamesAdapter:
    """「游戏在不在跑」与本次启动的两条证据（面板域只用 `state`）。"""

    def __init__(self, api: Any = None) -> None:
        self._api = api

    def state(self) -> dict[str, Any]:
        return self._api.game_running()

    def launch_intent_at(self) -> float:
        return float(getattr(self._api, "_launch_intent_at", 0.0) or 0.0)

    def xxmi_launched_at(self) -> float:
        return float(getattr(self._api, "_xxmi_launched_at", 0.0) or 0.0)

    def xxmi_running(self, config: Any) -> bool:
        return bool(_launcher.xxmi_process_running(config))


# ── 面板动作：清单与 ini 读写 / F10 / 日志 / 游戏状态 ──────────────────────


class StorageAdapter:
    """动作清单与 `d3dx_user.ini`。"""

    def read_text(self, path: Any, errors: str = "strict") -> str:
        return Path(path).read_text(encoding="utf-8", errors=errors)

    def write_user_var(self, path: Any, key: str, value: str) -> None:
        _core.set_user_var_full(Path(path), key, value)

    def is_file(self, path: Any) -> bool:
        return Path(path).is_file()

    def signature(self, path: Any) -> tuple[int, int]:
        try:
            info = Path(path).stat()
        except OSError:
            return (0, 0)
        return (int(getattr(info, "st_mtime_ns", 0)), int(info.st_size))


class ReloadAdapter:
    """让游戏重新读 ini（F10）。"""

    def send_f10(self, config: Any, log: Callable[[str], None] = None) -> dict[str, Any]:
        return _hot_reload.send_f10(config, log=log)

    def alt_down(self) -> bool:
        return _screen.alt_down()

    def send_controller_keys(self, config: Any, wire_id: int,
                             log: Callable[[str], None] = None) -> dict[str, Any]:
        return _hot_reload.send_controller_keys(config, wire_id, log=log)


class LogsAdapter:
    """运行日志。"""

    def write(self, config: Any, message: str) -> None:
        _launcher._append_log(config, message)


# ── 组合根 ────────────────────────────────────────────────────────────────


class OverlayPorts:
    """覆盖层那一组端口的容器：只是注入载体，不含任何判断。"""

    __slots__ = ("screen", "windows", "hotkeys", "process", "shell", "games")

    def __init__(self, *, webview: Any = None, api: Any = None) -> None:
        self.screen = ScreenAdapter()
        self.windows = WindowsAdapter()
        self.hotkeys = HotkeysAdapter()
        self.process = ProcessAdapter()
        self.shell = ShellAdapter(webview)
        self.games = GamesAdapter(api)


class PanelPorts:
    """面板动作那一组端口的容器：同样只是注入载体。"""

    __slots__ = ("storage", "reload", "logs", "games")

    def __init__(self, *, api: Any = None) -> None:
        self.storage = StorageAdapter()
        self.reload = ReloadAdapter()
        self.logs = LogsAdapter()
        self.games = GamesAdapter(api)


def build_ports(*, webview: Any = None, api: Any = None) -> OverlayPorts:
    """组合根用：造一组覆盖层端口（每次都是新的轻量对象，无 IO、无状态）。"""
    return OverlayPorts(webview=webview, api=api)


def build_panel_ports(*, api: Any = None) -> PanelPorts:
    """组合根用：造一组面板动作端口。"""
    return PanelPorts(api=api)
