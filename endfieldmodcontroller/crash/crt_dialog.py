# SPDX-License-Identifier: AGPL-3.0-only
"""CRT 运行时错误弹窗：进程卡在模态框上时事件日志与 WER 都不会有记录，只能枚举窗口。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import os


from . import constants as _constants



def _visible_windows() -> list[tuple[int, str, str]]:
    """枚举**可见的顶层窗口**：`[(pid, 标题, 类名)]`（非 Windows 返回空）。"""
    import os

    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    out: list[tuple[int, str, str]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _callback(hwnd, _lparam):  # noqa: ANN001
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            length = int(user32.GetWindowTextLengthW(hwnd) or 0)
            title = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, title, length + 1)
            klass = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, klass, 256)
            out.append((int(pid.value), title.value.strip(), klass.value.strip()))
        except Exception:  # noqa: BLE001 —— 单个窗口出问题不该影响其它
            pass
        return True

    try:
        user32.EnumWindows(_callback, 0)
    except Exception:  # noqa: BLE001
        return []
    return out




def stuck_on_crt_dialog() -> str:
    """进程是不是**卡在 CRT 的 `Runtime Error!` 弹窗**上（没退出、也没有崩溃事件）。

    为什么要它（2026-10-06 反馈给的截图）：那是典型的
    「Microsoft Visual C++ Runtime Library / `Runtime Error!` / This application has requested
    the Runtime to terminate it in an unusual way.」—— `abort()`（未捕获 C++ 异常 /
    `std::terminate`）弹出的**模态对话框**。

    ⚠️ 关键：按我们自己记过的坑，**它会把进程卡在弹窗上 —— 既不写事件、也不退出**。
    于是事件日志 / WER / 退出码**一条都拿不到**（`diagnostics` 里解析的那两个退出码
    `0xC0000409` / `0x40000015` 此时根本不会出现），"闪退"这个词也就对不上现场
    （进程其实还活着）。所以只能**直接枚举窗口**。
    """
    for pid, title, klass in _visible_windows():
        low = title.lower()
        if klass == _constants._DIALOG_CLASS and any(hint in low for hint in _constants._CRT_DIALOG_HINTS):
            return (f"**卡在 CRT 弹窗上**：窗口「{title}」（PID {pid}，类 {klass}）"
                    f"—— 这是 `abort()` / 未捕获 C++ 异常弹的模态框。**进程还活着**，"
                    f"事件日志与 WER 都不会有记录，所以别按「闪退」去找；先关掉这个弹窗。")
    return ""
