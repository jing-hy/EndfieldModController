# SPDX-License-Identifier: AGPL-3.0-only
"""Win32 的**句柄与签名**：user32 / gdi32 一次建好，之后复用。

这一层只做两件事：把库句柄拿到（带缓存）、把结构体定义好。业务上"该不该显示、
贴在哪"一概不在这里。
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from typing import Any

GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
SWP_NOOWNERZORDER = 0x0200
WM_NCLBUTTONDOWN = 0x00A1
VK_LBUTTON = 0x01
#: Alt（通用键）。面板重载要等问题就在它：按着 Alt 时游戏与注入器会吞掉按键。
VK_MENU = 0x12
HWND_TOPMOST = -1
SWP_SHOWWINDOW = 0x0040

# 窗口外观相关的几样（2026-12-04 定案，见 overlay_host 文件头「窗口外观」一节）
WS_EX_TOOLWINDOW = 0x00000080   # 不进任务栏（alt+tab 也不出现）
WS_EX_APPWINDOW = 0x00040000
WS_EX_LAYERED = 0x00080000
LWA_ALPHA = 0x00000002

HTCAPTION = 2
WS_EX_TOPMOST = 0x00000008
WS_EX_NOACTIVATE = 0x08000000

SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SW_SHOWNORMAL = 1


class POINT(ctypes.Structure):
    """光标坐标（GetCursorPos 的出参）。"""

    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    """显示器信息（GetMonitorInfoW 的出参）：rcWork 才是"工作区"（扣掉任务栏）。"""

    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


_USER32: Any = None
_GDI32: Any = None


def user32() -> Any:
    """所有用到的 user32 函数都显式声明签名（**只建一次**，之后复用）。

    64 位下 HWND 是 8 字节：不声明 restype/argtypes 时 ctypes 会按 C int 处理，
    句柄被截断成负数/0，随后 ShowWindow / SetForegroundWindow 全部作用在错误对象上
    （`injector.py` 头注释记过同一类事故）。这里一次配齐，别在调用点赌默认值。
    """
    global _USER32
    if _USER32 is not None:
        # 拖动是 8ms 一帧的循环，每次重设一遍 argtypes 纯属白耗 CPU
        return _USER32
    lib = ctypes.WinDLL("user32", use_last_error=True)
    lib.GetForegroundWindow.restype = wintypes.HWND
    lib.GetForegroundWindow.argtypes = []
    lib.SetForegroundWindow.argtypes = [wintypes.HWND]
    lib.SetForegroundWindow.restype = wintypes.BOOL
    lib.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
    lib.AttachThreadInput.restype = wintypes.BOOL
    lib.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    lib.ShowWindow.restype = wintypes.BOOL
    lib.MoveWindow.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL]
    lib.MoveWindow.restype = wintypes.BOOL
    lib.IsWindowVisible.argtypes = [wintypes.HWND]
    lib.IsWindowVisible.restype = wintypes.BOOL
    lib.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    lib.GetWindowLongW.restype = ctypes.c_long
    lib.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    lib.SetWindowLongW.restype = ctypes.c_long
    lib.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    lib.GetWindowThreadProcessId.restype = wintypes.DWORD
    lib.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                 ctypes.c_int, ctypes.c_int, wintypes.UINT]
    lib.SetWindowPos.restype = wintypes.BOOL
    lib.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    lib.GetWindowRect.restype = wintypes.BOOL
    lib.ReleaseCapture.argtypes = []
    lib.ReleaseCapture.restype = wintypes.BOOL
    lib.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    lib.GetCursorPos.restype = wintypes.BOOL
    lib.GetAsyncKeyState.argtypes = [ctypes.c_int]
    lib.GetAsyncKeyState.restype = ctypes.c_short
    lib.MoveWindow.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wintypes.BOOL]
    lib.MoveWindow.restype = wintypes.BOOL
    lib.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    lib.SendMessageW.restype = ctypes.c_ssize_t
    lib.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    lib.MonitorFromWindow.restype = wintypes.HANDLE
    lib.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    lib.GetMonitorInfoW.restype = wintypes.BOOL
    lib.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
    lib.SystemParametersInfoW.restype = wintypes.BOOL
    lib.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    lib.RegisterHotKey.restype = wintypes.BOOL
    lib.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    lib.UnregisterHotKey.restype = wintypes.BOOL
    lib.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    lib.GetMessageW.restype = ctypes.c_int
    lib.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    lib.PostThreadMessageW.restype = wintypes.BOOL
    lib.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_ubyte, wintypes.DWORD]
    lib.SetLayeredWindowAttributes.restype = wintypes.BOOL
    lib.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.BOOL]
    lib.SetWindowRgn.restype = ctypes.c_int
    _USER32 = lib
    return lib


def gdi32() -> Any:
    """gdi32 句柄（圆角 Region 要用）；同样只建一次。"""
    global _GDI32
    if _GDI32 is not None:
        return _GDI32
    lib = ctypes.WinDLL("gdi32", use_last_error=True)
    lib.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6
    lib.CreateRoundRectRgn.restype = wintypes.HANDLE
    lib.DeleteObject.argtypes = [wintypes.HANDLE]
    lib.DeleteObject.restype = wintypes.BOOL
    _GDI32 = lib
    return lib
