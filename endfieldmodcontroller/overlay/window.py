# SPDX-License-Identifier: AGPL-3.0-only
"""窗口原语：样式钉死、显隐、前台归还、句柄解析、圆角 Region、位置读写。

**这里只"动手"**：要不要显示、贴哪个坐标、拖动钳制多少，全在 `usecases/overlay/host.py`。
每个原语自己吞掉 Win32 的失败（`# noqa: BLE001`）：面板样式/圆角/拖动失败都**不该**让
用户看不到面板 —— 这条取舍与拆包前逐字一致。
"""
from __future__ import annotations

import ctypes
import time
from typing import Any

from .win32 import (
    GWL_EXSTYLE,
    GWL_STYLE,
    HWND_TOPMOST,
    LWA_ALPHA,
    SW_HIDE,
    SW_SHOWNOACTIVATE,
    SWP_FRAMECHANGED,
    SWP_NOACTIVATE,
    SWP_NOMOVE,
    SWP_NOOWNERZORDER,
    SWP_NOSIZE,
    SWP_NOZORDER,
    SWP_SHOWWINDOW,
    WS_CAPTION,
    WS_EX_APPWINDOW,
    WS_EX_LAYERED,
    WS_EX_NOACTIVATE,
    WS_EX_TOOLWINDOW,
    WS_THICKFRAME,
    gdi32,
    user32,
)
from ctypes import wintypes


def resolve_hwnd(window: Any, timeout: float = 3.0) -> int:
    """取窗口的 HWND；pywebview 的 `window.native` 是**异步**填进去的，等它就绪。

    2026-12-04 实测：在 `webview.start(callback)` 的回调里立刻取，`window.native` 还是 None
    ⇒ 原来那句 `int(handle...)` 直接 TypeError，面板于是没有半透明/圆角、拖动也拿不到句柄。
    这里统一「等它出现」，返回 0 表示超时（调用方给明确错误，不静默）。
    """
    deadline = time.monotonic() + max(0.0, float(timeout))
    while True:
        native = getattr(window, "native", None)
        handle = getattr(native, "Handle", None)
        if handle is not None:
            try:
                value = int(handle.ToInt64() if hasattr(handle, "ToInt64") else handle)
            except (TypeError, ValueError):
                value = 0
            if value:
                return value
        if time.monotonic() >= deadline:
            return 0
        time.sleep(0.05)


def foreground() -> int:
    """当前前台窗口句柄（读不到给 0）。"""
    try:
        return int(user32().GetForegroundWindow() or 0)
    except Exception:  # noqa: BLE001
        return 0


def force_foreground(hwnd: int) -> bool:
    """把前台还给 `hwnd`（绕开 Windows 的前台锁），返回是否成功。"""
    if not hwnd:
        return False
    lib = user32()
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        current = lib.GetForegroundWindow()
        target_thread = lib.GetWindowThreadProcessId(current, None) if current else 0
        self_thread = kernel32.GetCurrentThreadId()
        attached = bool(target_thread) and bool(
            lib.AttachThreadInput(self_thread, target_thread, True)
        )
        ok = bool(lib.SetForegroundWindow(hwnd))
        if attached:
            lib.AttachThreadInput(self_thread, target_thread, False)
        return ok
    except Exception:  # noqa: BLE001 - 归还前台失败不该崩掉面板
        return False


def drop_noactivate(hwnd: int) -> None:
    """去掉 `WS_EX_NOACTIVATE`：那个样式会让窗口**永不激活**。

    2026-11-29 用户实测：「面板不会默认在前台，在任务栏点了也不出来」。
    根因就是这里原来给它挂了 `WS_EX_NOACTIVATE` —— 那个样式会让窗口**永不激活**，
    于是点任务栏图标时系统 SetForegroundWindow 被拒，窗口既不前置也不显示。
    现在改成：**不设 NOACTIVATE**；呼出时用 `SWP_NOACTIVATE` 只做到"显示到最前面
    但不抢键盘焦点"（游戏输入不断），用户主动点面板/点任务栏时才正常激活。
    """
    lib = user32()
    try:
        style = lib.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if style & WS_EX_NOACTIVATE:
            lib.SetWindowLongW(hwnd, GWL_EXSTYLE, style & ~WS_EX_NOACTIVATE)
    except Exception:  # noqa: BLE001
        pass


def pin_frame(hwnd: int) -> None:
    """去掉标题栏与可缩放边框（`WS_CAPTION` / `WS_THICKFRAME`），并让系统重算非客户区。

    2026-11-29 用户要求「这个页面也不能拖动」：去掉标题栏与可缩放边框。
    pywebview 在 Windows 后端的 easy_drag 不生效（只有 GTK/Qt 实现），
    所以这里在 Win32 层把样式钉死：无 WS_CAPTION / WS_THICKFRAME 就没有拖动热区，
    也不能被鼠标拖边改大小。改完必须 SWP_FRAMECHANGED 让系统重算非客户区。
    """
    lib = user32()
    try:
        win_style = lib.GetWindowLongW(hwnd, GWL_STYLE)
        pinned = win_style & ~(WS_CAPTION | WS_THICKFRAME)
        if pinned != win_style:
            lib.SetWindowLongW(hwnd, GWL_STYLE, pinned)
        lib.SetWindowPos(
            hwnd, None, 0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED,
        )
    except Exception:  # noqa: BLE001
        pass


def style_panel(hwnd: int, level: int, radius: int) -> dict[str, Any]:
    """把面板做成「不进任务栏 + 半透明 + 圆角」的浮窗，返回**回读**到的结果。

    为什么是 LWA_ALPHA（2026-12-04 真机实验，Win11 26H2，脚本与截图在 _tmp/overlay_style）：
      * 外部那个排轴器是 C# + UpdateLayeredWindow 逐像素 alpha（自己画 DIB）—— 我们能看不能学，
        WebView2 的合成面进不了 DIB；
      * 只开 pywebview 的 transparent=True：页面透明处露出的是 WinForms 窗体的浅灰，**不透**；
      * SetWindowCompositionAttribute 的 accent（acrylic / blur）：本机实测对 WinForms+WebView2
        没有可见的背景模糊、窗口仍是不透明灰底 ⇒ 这条无效路径**不引入**；
      * 整窗 LWA_ALPHA 是唯一实测能让后面画面透出来的做法。
    """
    info: dict[str, Any] = {"ok": False, "toolwindow": False, "alpha": 0.0, "region": 0}
    if not hwnd:
        info["error"] = "没有窗口句柄"
        return info
    try:
        lib = user32()
        style = lib.GetWindowLongW(hwnd, GWL_EXSTYLE)
        want = (style | WS_EX_TOOLWINDOW | WS_EX_LAYERED) & ~WS_EX_APPWINDOW
        if want != style:
            lib.SetWindowLongW(hwnd, GWL_EXSTYLE, want)
        level = max(0, min(255, int(level)))
        ok = bool(lib.SetLayeredWindowAttributes(hwnd, 0, level, LWA_ALPHA))
        info.update(
            ok=ok,
            toolwindow=bool(want & WS_EX_TOOLWINDOW),
            alpha=round(level / 255.0, 3) if ok else 0.0,
        )
        if not ok:
            info["error"] = f"SetLayeredWindowAttributes 失败（{ctypes.get_last_error()}）"
    except Exception as exc:  # noqa: BLE001
        info["error"] = repr(exc)
    info["region"] = apply_round_region(hwnd, radius)
    return info


def apply_round_region(hwnd: int, radius: int) -> int:
    """把窗口裁成圆角矩形，返回实际用的半径像素（0 = 没裁成，退回直角）。"""
    if not hwnd:
        return 0
    try:
        lib = user32()
        gdi = gdi32()
        rect = wintypes.RECT()
        if not lib.GetWindowRect(hwnd, ctypes.byref(rect)):
            return 0
        width = max(1, rect.right - rect.left)
        height = max(1, rect.bottom - rect.top)
        value = max(2, min(int(radius), width // 2, height // 2))
        rgn = gdi.CreateRoundRectRgn(0, 0, width + 1, height + 1, value * 2, value * 2)
        if not rgn:
            return 0
        if not lib.SetWindowRgn(hwnd, rgn, True):
            gdi.DeleteObject(rgn)
            return 0
        return value
    except Exception:  # noqa: BLE001 - 裁不出圆角也不该挡住面板
        return 0


def park_offscreen(hwnd: int, size: tuple[int, int]) -> None:
    """先挪到屏幕外再藏：pywebview 的 `hidden=True` 是"Show 一下再 Hide"，
    某些显卡/缩放下会闪一帧；玩家在加载界面阶段完全不该看到它。
    """
    lib = user32()
    try:
        lib.MoveWindow(hwnd, -32000, -32000, int(size[0]), int(size[1]), False)
    except Exception:  # noqa: BLE001
        pass
    try:
        lib.ShowWindow(hwnd, SW_HIDE)
    except Exception:  # noqa: BLE001
        pass


def place(hwnd: int, x: int, y: int, width: int, height: int) -> None:
    """落位 + 置顶 + 显示，但**不抢键盘焦点**（`SWP_NOACTIVATE`）。

    呼出就**置顶**（用户 2026-11-29：「面板不会默认在前台」）：
      `HWND_TOPMOST` 保证它压在游戏画面之上；`SWP_NOACTIVATE` 保证这次显示
      不把键盘焦点从游戏手里抢走（游戏输入不断）。
      之后用户主动点面板/点任务栏，窗口会正常激活 —— 那是他自己要操作面板。
    """
    lib = user32()
    try:
        lib.SetWindowPos(
            hwnd, wintypes.HWND(HWND_TOPMOST), x, y, width, height,
            SWP_NOACTIVATE | SWP_SHOWWINDOW | SWP_NOOWNERZORDER,
        )
    except Exception:  # noqa: BLE001
        pass
    try:
        lib.MoveWindow(hwnd, x, y, width, height, True)
    except Exception:  # noqa: BLE001
        pass


def show_no_activate(hwnd: int) -> None:
    """`SW_SHOWNOACTIVATE`：显示但不激活（焦点留在游戏里）。"""
    try:
        user32().ShowWindow(hwnd, SW_SHOWNOACTIVATE)
    except Exception:  # noqa: BLE001
        pass


def hide(hwnd: int) -> None:
    """直接藏起来（`SW_HIDE`，不动焦点）。"""
    if not hwnd:
        return
    try:
        user32().ShowWindow(hwnd, SW_HIDE)
    except Exception:  # noqa: BLE001
        pass


def set_position(hwnd: int, x: int, y: int, width: int, height: int) -> None:
    """只挪位（拖动跟手用；不激活、不改 Z 序）。"""
    try:
        user32().SetWindowPos(
            hwnd, None, x, y, width, height, SWP_NOZORDER | SWP_NOACTIVATE,
        )
    except Exception:  # noqa: BLE001
        pass


def window_rect(hwnd: int) -> tuple[int, int, int, int] | None:
    """窗口当前 (left, top, width, height)；读不到返回 None。"""
    if not hwnd:
        return None
    try:
        rect = wintypes.RECT()
        if not user32().GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
        return (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
    except Exception:  # noqa: BLE001
        return None
