# SPDX-License-Identifier: AGPL-3.0-only
"""屏幕与光标：虚拟屏幕、工作区、DPI 比例、左键状态。

**只报事实，不做判断**：贴哪一边、缩多少、能不能拖，全在 `usecases/overlay/`。
读不到一律给可用的兜底值（面板宁可摆在主屏，也不该因为枚举显示器失败就不出现）。
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes

from .win32 import MONITORINFO, POINT, VK_LBUTTON, VK_MENU, user32


def virtual_screen() -> tuple[int, int, int, int]:
    """整个虚拟屏幕的 (left, top, right, bottom)，读不到就给主屏兜底。"""
    try:
        lib = user32()
        return (
            int(lib.GetSystemMetrics(76)),
            int(lib.GetSystemMetrics(77)),
            int(lib.GetSystemMetrics(76)) + int(lib.GetSystemMetrics(78)),
            int(lib.GetSystemMetrics(77)) + int(lib.GetSystemMetrics(79)),
        )
    except Exception:  # noqa: BLE001
        return (0, 0, 1920, 1080)


def cursor_pos() -> tuple[int, int] | None:
    """当前鼠标的屏幕坐标（读不到返回 None）。"""
    try:
        lib = user32()
        point = POINT()
        if lib.GetCursorPos(ctypes.byref(point)):
            return (int(point.x), int(point.y))
    except Exception:  # noqa: BLE001
        pass
    return None


def left_button_down() -> bool:
    """左键此刻是不是按着（拖动跟手用；不依赖前端 mouseup）。"""
    try:
        return bool(user32().GetAsyncKeyState(VK_LBUTTON) & 0x8000)
    except Exception:  # noqa: BLE001
        return False


def alt_down() -> bool:
    """Alt 此刻是不是按着（面板重载要等问题它：按着 Alt 发出去的键会被游戏/注入器吞掉）。

    只**读**键态（`GetAsyncKeyState`），不合成任何输入 —— 用它代替"让用户自己松开"的提示。
    """
    try:
        return bool(user32().GetAsyncKeyState(VK_MENU) & 0x8000)
    except Exception:  # noqa: BLE001
        return False


def work_area_of_foreground() -> tuple[int, int, int, int]:
    """当前前台窗口所在显示器的工作区，取不到就退回主屏。"""
    lib = user32()
    try:
        hwnd = lib.GetForegroundWindow()
        monitor = lib.MonitorFromWindow(hwnd, 2) if hwnd else 0  # MONITOR_DEFAULTTONEAREST
        info_cls = MONITORINFO()
        info_cls.cbSize = ctypes.sizeof(MONITORINFO)
        if monitor and lib.GetMonitorInfoW(monitor, ctypes.byref(info_cls)):
            rect = info_cls.rcWork
            return (rect.left, rect.top, rect.right, rect.bottom)
    except Exception:  # noqa: BLE001
        pass
    try:
        rect = wintypes.RECT()
        lib.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA
        return (rect.left, rect.top, rect.right, rect.bottom)
    except Exception:  # noqa: BLE001
        return (0, 0, 1920, 1080)


def dpi_scale(hwnd: int) -> float:
    """窗口所在显示器的 DPI 缩放（1.0 = 96 DPI）。

    为什么需要：`compute_bounds` 拿到的是**物理像素**工作区，而面板尺寸（384x700）是按逻辑像素
    设计的。200% 缩放下直接用 384 物理像素 ⇒ 面板只有屏幕宽度的 1/10，标题被挤成两行
    （2026-12-04 预览窗口实测）。`create_window(width=384)` 那边 pywebview 已经按 DPI 放过大了，
    所以 SetWindowPos 这里必须用同一个比例，否则一建窗就被 show() 改窄。
    """
    dpi = 0
    try:
        fn = getattr(user32(), "GetDpiForWindow", None)
        if fn is not None:
            fn.argtypes = [wintypes.HWND]
            fn.restype = wintypes.UINT
            dpi = int(fn(hwnd))
    except Exception:  # noqa: BLE001
        dpi = 0
    if dpi <= 0:
        dpi = 96
    return max(0.5, min(4.0, dpi / 96.0))
