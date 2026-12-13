# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/overlay/host.py    （显示还是隐藏、贴哪、拖动钳到哪）
            ↓ 只依赖
    usecases/overlay/ports.py   （本文件：Protocol）
            ↑ 实现
    adapters/overlay_ports.py   （薄转发到 overlay/*，零判断）

⚠️ 本文件不 import `adapters/`、不 import `overlay/*` 的实现：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]

#: 工作区 / 虚拟屏幕统一用 Win32 的 (left, top, right, bottom)（右下角开区间）。
Rect = tuple[int, int, int, int]


class Screen(Protocol):
    """屏幕与光标（只报事实，不判断）。"""

    def work_area_of_foreground(self) -> Rect: ...

    def virtual_screen(self) -> Rect: ...

    def cursor_pos(self) -> tuple[int, int] | None: ...

    def dpi_scale(self, hwnd: int) -> float: ...

    def left_button_down(self) -> bool: ...


class Windows(Protocol):
    """窗口原语：句柄、样式、显隐、位置、圆角。"""

    def resolve_hwnd(self, window: Any, timeout: float = 3.0) -> int: ...

    def foreground(self) -> int: ...

    def force_foreground(self, hwnd: int) -> bool: ...

    def drop_noactivate(self, hwnd: int) -> None: ...

    def pin_frame(self, hwnd: int) -> None: ...

    def style_panel(self, hwnd: int, level: int, radius: int) -> dict[str, Any]: ...

    def apply_round_region(self, hwnd: int, radius: int) -> int: ...

    def park_offscreen(self, hwnd: int, size: tuple[int, int]) -> None: ...

    def place(self, hwnd: int, x: int, y: int, width: int, height: int) -> None: ...

    def show_no_activate(self, hwnd: int) -> None: ...

    def hide(self, hwnd: int) -> None: ...

    def set_position(self, hwnd: int, x: int, y: int, width: int, height: int) -> None: ...

    def window_rect(self, hwnd: int) -> tuple[int, int, int, int] | None: ...


class Hotkeys(Protocol):
    """全局热键：注册、消息循环、唤醒退出。"""

    def register(self, mods: int, vk: int) -> bool: ...

    def unregister(self) -> None: ...

    def run_loop(self, on_hotkey: Callable[[], Any], stop: Any) -> None: ...

    def quit_thread(self, thread_id: int) -> None: ...


class Process(Protocol):
    """游戏进程的注入证据（`probe` 比 `injected` 多报两项：在不在、读不读得到模块）。"""

    def injected(self, pid: int) -> bool: ...

    def probe(self, pid: int) -> dict[str, bool]: ...

    def forget(self) -> None: ...


class Shell(Protocol):
    """覆盖层窗口本身（pywebview 那层）：页面到位没、建窗、销毁。"""

    def html_path(self) -> Any: ...

    def page_ready(self) -> bool: ...

    def create_window(self, js_api: Any, size: tuple[int, int]) -> Any: ...

    def destroy_window(self, window: Any) -> None: ...


class Games(Protocol):
    """「游戏现在在不在跑」与本次启动的两条证据（一键启动记录 / 拉起过 XXMI）。"""

    def state(self) -> dict[str, Any]: ...

    def launch_intent_at(self) -> float: ...

    def xxmi_launched_at(self) -> float: ...

    def xxmi_running(self, config: Any) -> bool: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    screen: Screen
    windows: Windows
    hotkeys: Hotkeys
    process: Process
    shell: Shell
    games: Games
