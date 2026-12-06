# SPDX-License-Identifier: AGPL-3.0-only
"""统一面板的外部窗口宿主：一个不抢游戏焦点的覆盖层。

## 为什么是"外部窗口"而不是 ReShade addon

addon 面板必须跟着 ReShade 一起注入；Lite 版根本不含 ReShade，于是 Lite 用户没有面板
（`reshade_integration.deploy_panel` 在 Lite 下整段跳过）。把窗口搬到管理器进程里，
两版就都能用，ReShade 只负责画质。

## 2026-11-29 的窗口实验结论（`_tmp/p0/`，全部真机采样）

① `focus=False` 会让 pywebview 给窗口设 `WS_EX_NOACTIVATE`（实测 exstyle 含 0x08000000）；
② **窗口第一次 Show 仍会抢一次前台**（pywebview 内部用 Form.Show，等价 SW_SHOW）；
③ 把前台还给原窗口是可行的：`AttachThreadInput` + `SetForegroundWindow` 实测成功；
④ 归还之后，再用 `ShowWindow(SW_SHOWNOACTIVATE)` 显隐，**连续两次都不再抢前台**；
⑤ 归还之后点击面板按钮，前台不动（NOACTIVATE 在点击路径上确实生效）。

所以显隐策略是：**首次显示后无条件归还一次前台**，之后一律 `SW_SHOWNOACTIVATE` / `SW_HIDE`。
不把宝押在"第一次也不抢"上 —— 那取决于 WebView2 初始化时序（v2 抢了、v4 没抢）。
"""

from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

def overlay_html_path() -> Path:
    r"""覆盖层页面的位置（源码与打包两种布局都要认）。

    这是路径的唯一真源：app 建窗、启动自检、完整性检查都走它。

    ⚠️ 2026-11-29 用户实测踩到：打包后启动直接报
    「统一面板（外部覆盖层）缺少前端产物：…\_MEI000077e02\web\dist\overlay\overlay.html」。
    根因是 `build_exe.py` 的 `ADD_DATA` 写的是 `("web/dist", "web")` —— PyInstaller 把
    **源目录 `web/dist` 映射成目标 `web`**，所以包里是 `web\overlay\overlay.html`，
    没有 `web\dist\` 这一层。主界面那边（`app._index_html`）一直有回退所以没暴露，
    这个函数新写的、没回退 ⇒ 面板直接建不出来。

    现在两条都试，返回**真的存在的那条**（都不存在时返回源码布局，供报错信息展示）。
    """
    import sys

    if getattr(sys, "frozen", False):
        root = Path(getattr(sys, "_MEIPASS", "") or Path(sys.executable).resolve().parent)
    else:
        root = Path(__file__).resolve().parents[1]
    candidates = [
        root / "web" / "dist" / "overlay" / "overlay.html",   # 源码 / 未来的打包布局
        root / "web" / "overlay" / "overlay.html",           # 当前 PyInstaller 布局（web/dist → web）
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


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
HWND_TOPMOST = -1
SWP_SHOWWINDOW = 0x0040

# 窗口外观相关的几样（2026-12-04 定案，见文件头「窗口外观」一节）
WS_EX_TOOLWINDOW = 0x00000080   # 不进任务栏（alt+tab 也不出现）
WS_EX_APPWINDOW = 0x00040000
WS_EX_LAYERED = 0x00080000
LWA_ALPHA = 0x00000002

#: 面板圆角（与 overlay.css 的 border-radius 保持一致；Region 会比它再大 2px 把角外的底色裁掉）。
_PANEL_RADIUS = 20
#: 整窗透明度。WebView2 的合成面进不了 UpdateLayeredWindow 的 DIB，所以"半透明"只能靠
#: LWA_ALPHA 统一压整窗 alpha；210/255 ≈ 0.82 是 2026-12-04 真机截图定下的档位
#: （文字仍清晰、能明显看到后面的画面）。再低文字开始发灰，再高就看不出半透明。
_PANEL_ALPHA = 210 / 255
#: 浅色主题要更实一点（浅底半透明在深色游戏画面上对比度不够，2026-12-04 真机对比截图）。
_PANEL_ALPHA_LIGHT = 235 / 255


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def _virtual_screen() -> tuple[int, int, int, int]:
    """整个虚拟屏幕的 (left, top, right, bottom)，读不到就给主屏兜底。"""
    try:
        lib = _user32()
        return (
            int(lib.GetSystemMetrics(76)),
            int(lib.GetSystemMetrics(77)),
            int(lib.GetSystemMetrics(76)) + int(lib.GetSystemMetrics(78)),
            int(lib.GetSystemMetrics(77)) + int(lib.GetSystemMetrics(79)),
        )
    except Exception:  # noqa: BLE001
        return (0, 0, 1920, 1080)


def _cursor_pos() -> tuple[int, int] | None:
    """当前鼠标的屏幕坐标（读不到返回 None）。"""
    try:
        lib = _user32()
        point = _POINT()
        if lib.GetCursorPos(ctypes.byref(point)):
            return (int(point.x), int(point.y))
    except Exception:  # noqa: BLE001
        pass
    return None
HTCAPTION = 2
WS_EX_TOPMOST = 0x00000008
WS_EX_NOACTIVATE = 0x08000000

SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SW_SHOWNORMAL = 1

WM_HOTKEY = 0x0312

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

HOTKEY_ID = 0x4D43  # "MC"

# 2026-11-29 用户：「界面感觉有点小气」⇒ 从 360x640 提到 384x700（配合 CSS 的圆角/内距）。
_DEFAULT_SIZE = (384, 700)
_DEFAULT_MARGIN = (12, 90)


_USER32: Any = None
_GDI32: Any = None


def _user32():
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
    lib.GetCursorPos.argtypes = [ctypes.POINTER(_POINT)]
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


def _gdi32():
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


# ---------------------------------------------------------------------------
# 纯逻辑（可单测）
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Bounds:
    x: int
    y: int
    width: int
    height: int

    def to_tuple(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.width, self.height)


def compute_bounds(
    work_area: tuple[int, int, int, int],
    size: tuple[int, int] = _DEFAULT_SIZE,
    margin: tuple[int, int] = _DEFAULT_MARGIN,
    scale: float = 1.0,
) -> Bounds:
    """把面板贴在显示器工作区右侧。

    `work_area` 是 `(left, top, right, bottom)`（Win32 语义，右下角是开区间）。
    高 DPI 下调用方传的是**物理像素**工作区，这里只负责缩放与贴边，不做 DPI 换算。
    """
    left, top, right, bottom = work_area
    safe_scale = max(0.5, min(2.5, float(scale or 1.0)))
    width = max(200, min(int(round(size[0] * safe_scale)), max(200, right - left)))
    height = max(200, min(int(round(size[1] * safe_scale)), max(200, bottom - top)))
    margin_x, margin_y = margin
    x = right - width - int(margin_x)
    y = top + int(margin_y)
    # 越界裁剪：贴边时不把窗口推出工作区（多显示器/任务栏在上方时 y 可能为负）
    x = max(left, min(x, right - width))
    y = max(top, min(y, bottom - height))
    return Bounds(x=x, y=y, width=width, height=height)


_VK_NAMES = {"F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73, "F5": 0x74, "F6": 0x75,
             "F7": 0x76, "F8": 0x77, "F9": 0x78, "F10": 0x79, "F11": 0x7A, "F12": 0x7B,
             "F13": 0x7C, "F14": 0x7D, "F15": 0x7E, "F16": 0x7F, "F17": 0x80, "F18": 0x81,
             "F19": 0x82, "F20": 0x83, "F21": 0x84, "F22": 0x85, "F23": 0x86, "F24": 0x87}


def parse_hotkey(text: str) -> tuple[int, int] | None:
    """`"Ctrl+Alt+F9"` → `(mods, vk)`；解析不了返回 None（调用方走备用组合，不静默）。"""
    if not text:
        return None
    parts = [part.strip() for part in str(text).split("+") if part.strip()]
    if not parts:
        return None
    mods = 0
    vk = None
    for part in parts:
        upper = part.upper()
        if upper in {"CTRL", "CONTROL"}:
            mods |= MOD_CONTROL
        elif upper == "ALT":
            mods |= MOD_ALT
        elif upper == "SHIFT":
            mods |= MOD_SHIFT
        elif upper in {"WIN", "SUPER", "META"}:
            mods |= MOD_WIN
        elif upper in _VK_NAMES:
            if vk is not None:
                return None
            vk = _VK_NAMES[upper]
        elif len(upper) == 1 and (upper.isalpha() or upper.isdigit()):
            if vk is not None:
                return None
            vk = ord(upper)
        else:
            return None
    if vk is None:
        return None
    return mods, vk


def format_hotkey(mods: int, vk: int) -> str:
    """把 (mods, vk) 还原成人读文本，用于日志与界面回显。"""
    names: list[str] = []
    if mods & MOD_CONTROL:
        names.append("Ctrl")
    if mods & MOD_ALT:
        names.append("Alt")
    if mods & MOD_SHIFT:
        names.append("Shift")
    if mods & MOD_WIN:
        names.append("Win")
    for name, code in _VK_NAMES.items():
        if code == vk:
            names.append(name)
            return "+".join(names)
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        names.append(chr(vk))
        return "+".join(names)
    names.append(f"VK{vk:02X}")
    return "+".join(names)


DEFAULT_HOTKEY = "Ctrl+Alt+F9"
FALLBACK_HOTKEY = "Ctrl+Alt+F8"


# ---------------------------------------------------------------------------
# Win32 宿主
# ---------------------------------------------------------------------------


def force_foreground(hwnd: int) -> bool:
    """把前台还给 `hwnd`（绕开 Windows 的前台锁），返回是否成功。"""
    if not hwnd:
        return False
    lib = _user32()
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


def work_area_of_foreground() -> tuple[int, int, int, int]:
    """当前前台窗口所在显示器的工作区，取不到就退回主屏。"""
    lib = _user32()
    try:
        hwnd = lib.GetForegroundWindow()
        monitor = lib.MonitorFromWindow(hwnd, 2) if hwnd else 0  # MONITOR_DEFAULTTONEAREST
        info_cls = _MONITORINFO()
        info_cls.cbSize = ctypes.sizeof(_MONITORINFO)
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


# 游戏起来多久之后才建面板（学 Poser：它要等 GameAssembly 找到 + 约 9 秒 runtime ready
# 才起 GUI。用户 2026-11-29：「学一下 poser，现在统一管理器出现太早了」——
# 只在"进程刚出现"就建窗，加载界面阶段就按得开，观感太早）。
#: 2026-11-29 用户：「20 秒太长了」→ 20 秒降到 10 秒（Poser 的 runtime ready 约 9 秒，
#: 这个量级和它一致；再短就会在加载界面阶段就能呼出，又变回"出现太早"）。
OVERLAY_READY_DELAY = 10.0


def overlay_ready(running_since: float, now: float, delay: float = OVERLAY_READY_DELAY) -> bool:
    """游戏连续运行够久了吗（`running_since` = 首次检测到运行的时刻，0 = 没在跑）。"""
    if running_since <= 0:
        return False
    return (now - running_since) >= float(delay)


def evaluate_overlay_gate(
    *,
    running: bool,
    running_since: float,
    now: float,
    launch_intent_at: float,
    xxmi_seen: bool,
    injected: bool,
    delay: float = OVERLAY_READY_DELAY,
) -> dict[str, Any]:
    """面板到底该不该出现（2026-12-04 用户要求：
    「现在 emc 只要启动后看到有终末地，也不管有没有注入 xxmi、是不是 emc 启动的，就直接开统一管理器」）。

    三个条件必须同时成立才建窗：
      * 这一趟是**从管理器启动的**：点过一键启动、游戏在它之后才出现、
        **启动时确实拉起过 XXMI**（2026-12-06：XXMI 拉起游戏后会自己退出，所以判据是
        "本次启动期间见过它"，不是"此刻它还在跑" —— 后者会让面板永远不出现）；
      * XXMI/EFMI **真的注进了进程**（有非系统目录的 d3d11.dll）—— 没注入时面板切档、发 F10 都是空转；
      * 游戏已经稳定运行够久（沿用 OVERLAY_READY_DELAY，上轮「出现太早」的结论）。
    返回 {"show": bool, "reason": str}；reason 是人话，调用方按变化去重后写日志。
    """
    if not running:
        return {"show": False, "reason": "终末地没在运行"}
    if running_since <= 0:
        return {"show": False, "reason": "正在等终末地稳定运行"}
    if (now - running_since) < float(delay):
        return {"show": False, "reason": f"终末地刚启动，等够 {int(delay)} 秒再显示面板"}
    if launch_intent_at <= 0:
        return {"show": False, "reason": "这次不是从管理器启动的游戏（没有一键启动记录）"}
    if running_since < launch_intent_at - 1.0:
        return {"show": False, "reason": "游戏在点「一键启动」之前就已经在跑了"}
    if not xxmi_seen:
        return {"show": False, "reason": "本次启动没有拉起过 XXMI（不是从管理器启动的）"}
    if not injected:
        return {"show": False, "reason": "进程里没有 EFMI 的 d3d11.dll（XXMI 没注入成功）"}
    return {"show": True, "reason": "管理器启动 + XXMI 已注入"}


def injected_in_process(pid: int) -> bool:
    """这个游戏进程里有没有 EFMI/3DMigoto 的 d3d11.dll（非系统目录）。

    复用 `watchsample.sample()` 的模块枚举：它已经把 `Windows\\System32` 那类系统目录过滤掉了，
    所以系统自带的 d3d11.dll 不会被误判成"已注入"。读不到进程 ⇒ False（宁可不显示面板）。
    """
    if not pid:
        return False
    try:
        from . import watchsample

        # ★ 2026-12-06：**先看「以前成功看到过」的证据**。现场（09:18:21 注入时间线成功、
        #   09:18:33 门禁采样却拿到空列表）：游戏加载反作弊之后 OpenProcess 拿不到模块，
        #   单次采样失败不代表没注入 —— 而模块一旦加载就不会卸载，见过一次就够。
        if watchsample.loader_seen(int(pid)):
            return True
        entry = watchsample.sample(int(pid))
    except Exception:  # noqa: BLE001
        return False
    if not entry:
        return False
    for path in entry.get("modules") or []:
        try:
            if Path(str(path)).name.lower() == "d3d11.dll":
                return True
        except Exception:  # noqa: BLE001
            continue
    return False


def style_overlay_window(hwnd: int, alpha: float | None = None) -> dict[str, Any]:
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
        lib = _user32()
        style = lib.GetWindowLongW(hwnd, GWL_EXSTYLE)
        want = (style | WS_EX_TOOLWINDOW | WS_EX_LAYERED) & ~WS_EX_APPWINDOW
        if want != style:
            lib.SetWindowLongW(hwnd, GWL_EXSTYLE, want)
        level = int(round(255 * (_PANEL_ALPHA if alpha is None else float(alpha))))
        level = max(128, min(255, level))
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
    info["region"] = apply_round_region(hwnd)
    return info


def _dpi_scale(hwnd: int) -> float:
    """窗口所在显示器的 DPI 缩放（1.0 = 96 DPI）。

    为什么需要：`compute_bounds` 拿到的是**物理像素**工作区，而面板尺寸（384x700）是按逻辑像素
    设计的。200% 缩放下直接用 384 物理像素 ⇒ 面板只有屏幕宽度的 1/10，标题被挤成两行
    （2026-12-04 预览窗口实测）。`create_window(width=384)` 那边 pywebview 已经按 DPI 放过大了，
    所以 SetWindowPos 这里必须用同一个比例，否则一建窗就被 show() 改窄。
    """
    dpi = 0
    try:
        fn = getattr(_user32(), "GetDpiForWindow", None)
        if fn is not None:
            fn.argtypes = [wintypes.HWND]
            fn.restype = wintypes.UINT
            dpi = int(fn(hwnd))
    except Exception:  # noqa: BLE001
        dpi = 0
    if dpi <= 0:
        dpi = 96
    return max(0.5, min(4.0, dpi / 96.0))


def _scaled_radius(hwnd: int) -> int:
    """按窗口 DPI 换算圆角像素（+2 让系统把 CSS 圆角外的那圈底色一起裁掉）。"""
    return int(round(_PANEL_RADIUS * _dpi_scale(hwnd))) + 2


def apply_round_region(hwnd: int, radius: int | None = None) -> int:
    """把窗口裁成圆角矩形，返回实际用的半径像素（0 = 没裁成，退回直角）。"""
    if not hwnd:
        return 0
    try:
        lib = _user32()
        gdi = _gdi32()
        rect = wintypes.RECT()
        if not lib.GetWindowRect(hwnd, ctypes.byref(rect)):
            return 0
        width = max(1, rect.right - rect.left)
        height = max(1, rect.bottom - rect.top)
        value = int(radius if radius is not None else _scaled_radius(hwnd))
        value = max(2, min(value, width // 2, height // 2))
        rgn = gdi.CreateRoundRectRgn(0, 0, width + 1, height + 1, value * 2, value * 2)
        if not rgn:
            return 0
        if not lib.SetWindowRgn(hwnd, rgn, True):
            gdi.DeleteObject(rgn)
            return 0
        return value
    except Exception:  # noqa: BLE001 - 裁不出圆角也不该挡住面板
        return 0

class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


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

class OverlayHost:
    """持有覆盖层窗口句柄、全局热键与显隐状态。

    线程模型：热键消息循环跑在专用线程；显隐只调 Win32（不碰 GUI 线程），
    所以这个类可以在任何线程被调用。
    """

    def __init__(
        self,
        window: Any = None,
        *,
        hotkey: str = DEFAULT_HOTKEY,
        log: Callable[[str], None] | None = None,
        on_moved: Callable[[int, int], None] | None = None,
        on_shown: Callable[[], Any] | None = None,
        alpha: float | None = None,
        scale: float = 1.0,
    ) -> None:
        self._window = window
        self._hotkey_text = hotkey or DEFAULT_HOTKEY
        self._log = log or (lambda message: None)
        self._hwnd = 0
        self._hotkey_thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._visible = False
        self._restored_once = False
        self._previous_foreground = 0
        # 拖动后的固定位置（None = 还没拖过，按屏幕右侧自动摆放）
        self._fixed: tuple[int, int] | None = None
        self._dragging = False
        self._on_moved = on_moved
        # ★ 2026-12-06 用户要求：「每次开面板的时候就记录一次」—— 每次 show() 都回调
        #   一次（补记动作当前档位 + 推进 open_seq 让前端重读），不是只在建窗时记。
        self._on_shown = on_shown
        # 整窗透明度：深色主题用默认档，浅色主题由调用方传更实的一档（见 _PANEL_ALPHA_LIGHT）
        self._alpha = _PANEL_ALPHA if alpha is None else max(0.5, min(1.0, float(alpha)))
        # 用户可调的面板缩放（config.panel_scale）；实际显示还要再乘显示器的 DPI 比例
        self._scale = max(0.5, min(2.5, float(scale or 1.0)))

    # -- 生命周期 ------------------------------------------------------------

    def attach(self, window: Any) -> None:
        """把迟到的窗口接进来。

        2026-11-29 用户要求：「同一面板应该在游戏启动后再启动」—— 管理器启动时**不建窗**，
        等检测到终末地在跑再创建，创建完通过这里交给宿主。
        """
        self._window = window

    def bind(self) -> dict[str, Any]:
        """在 GUI 就绪后取句柄、补 NOACTIVATE、先藏起来。返回自检信息。"""
        info: dict[str, Any] = {"ok": False}
        if self._window is None:
            info["error"] = "面板窗口还没创建（终末地未运行）"
            return info
        try:
            self._hwnd = resolve_hwnd(self._window)
        except Exception as exc:  # noqa: BLE001
            info["error"] = f"拿不到窗口句柄：{exc!r}"
            return info
        if not self._hwnd:
            info["error"] = "窗口句柄还没就绪（3 秒内没等到 window.native）"
            return info

        lib = _user32()
        # 2026-11-29 用户实测：「面板不会默认在前台，在任务栏点了也不出来」。
        # 根因就是这里原来给它挂了 `WS_EX_NOACTIVATE` —— 那个样式会让窗口**永不激活**，
        # 于是点任务栏图标时系统 SetForegroundWindow 被拒，窗口既不前置也不显示。
        # 现在改成：**不设 NOACTIVATE**；呼出时用 `SWP_NOACTIVATE` 只做到"显示到最前面
        # 但不抢键盘焦点"（游戏输入不断），用户主动点面板/点任务栏时才正常激活。
        try:
            style = lib.GetWindowLongW(self._hwnd, GWL_EXSTYLE)
            if style & WS_EX_NOACTIVATE:
                lib.SetWindowLongW(self._hwnd, GWL_EXSTYLE, style & ~WS_EX_NOACTIVATE)
        except Exception:  # noqa: BLE001
            pass
        # 2026-11-29 用户要求「这个页面也不能拖动」：去掉标题栏与可缩放边框。
        # pywebview 在 Windows 后端的 easy_drag 不生效（只有 GTK/Qt 实现），
        # 所以这里在 Win32 层把样式钉死：无 WS_CAPTION / WS_THICKFRAME 就没有拖动热区，
        # 也不能被鼠标拖边改大小。改完必须 SWP_FRAMECHANGED 让系统重算非客户区。
        try:
            win_style = lib.GetWindowLongW(self._hwnd, GWL_STYLE)
            pinned = win_style & ~(WS_CAPTION | WS_THICKFRAME)
            if pinned != win_style:
                lib.SetWindowLongW(self._hwnd, GWL_STYLE, pinned)
            lib.SetWindowPos(
                self._hwnd, None, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED,
            )
        except Exception:  # noqa: BLE001
            pass
        # 2026-12-04：整窗半透明 + 圆角 + 不进任务栏（用户要求「学那个外部的，半透明圆角还能自由拖」）。
        # 回读结果写进日志 —— 「设置了」不等于「生效了」。
        look = style_overlay_window(self._hwnd, self._alpha)
        info["look"] = look
        if look.get("ok"):
            parts = [f"圆角 {look.get('region')}px", f"整窗透明度 {look.get('alpha')}"]
            if look.get("toolwindow"):
                parts.append("不进任务栏")
            self._log("面板样式：" + " / ".join(parts))
        else:
            self._log(
                "面板半透明不可用（" + str(look.get("error") or "系统拒绝")
                + "）—— 面板仍可用，只是退回不透明"
            )
        try:
            self._previous_foreground = int(lib.GetForegroundWindow() or 0)
        except Exception:  # noqa: BLE001
            self._previous_foreground = 0
        # 先挪到屏幕外再藏：pywebview 的 `hidden=True` 是"Show 一下再 Hide"，
        # 某些显卡/缩放下会闪一帧；玩家在加载界面阶段完全不该看到它。
        try:
            lib.MoveWindow(self._hwnd, -32000, -32000, *_DEFAULT_SIZE, False)
        except Exception:  # noqa: BLE001
            pass
        lib.ShowWindow(self._hwnd, SW_HIDE)
        self._visible = False
        info.update({"ok": True, "hwnd": self._hwnd})
        self._log(f"面板窗口就绪（hwnd={self._hwnd}）")
        return info

    def hide(self) -> None:
        if not self._hwnd:
            return
        _user32().ShowWindow(self._hwnd, SW_HIDE)
        self._visible = False

    def show(self) -> None:
        if not self._hwnd:
            return
        lib = _user32()
        bounds = compute_bounds(work_area_of_foreground(), scale=self._scale * _dpi_scale(self._hwnd))
        x, y = self._fixed if self._fixed else (bounds.x, bounds.y)
        # 呼出就**置顶**（用户 2026-11-29：「面板不会默认在前台」）：
        #   `HWND_TOPMOST` 保证它压在游戏画面之上；`SWP_NOACTIVATE` 保证这次显示
        #   不把键盘焦点从游戏手里抢走（游戏输入不断）。
        #   之后用户主动点面板/点任务栏，窗口会正常激活 —— 那是他自己要操作面板。
        try:
            lib.SetWindowPos(
                self._hwnd, wintypes.HWND(HWND_TOPMOST), x, y,
                bounds.width, bounds.height,
                SWP_NOACTIVATE | SWP_SHOWWINDOW | SWP_NOOWNERZORDER,
            )
        except Exception:  # noqa: BLE001
            pass
        try:
            lib.MoveWindow(self._hwnd, x, y, bounds.width, bounds.height, True)
        except Exception:  # noqa: BLE001
            pass
        # 尺寸变了，圆角 Region 要按新尺寸重画（不同缩放下半径也要跟着变）
        apply_round_region(self._hwnd)
        lib.ShowWindow(self._hwnd, SW_SHOWNOACTIVATE)
        self._visible = True
        # 每次呼出都回调一次（记录当前档位 + 让前端重读），失败不能挡显示。
        if self._on_shown is not None:
            try:
                self._on_shown()
            except Exception as exc:  # noqa: BLE001
                self._log(f"面板打开回调失败（忽略）：{exc}")
        # 首次显示兜底：pywebview 的 Form.Show 会把窗口激活成前台，这里立刻还回去。
        if not self._restored_once:
            self._restored_once = True
            target = self._previous_foreground
            if not target or not force_foreground(target):
                self._log("面板首次显示后没能把前台还回去（游戏可能失焦一次）")

    def set_fixed_position(self, x: int, y: int) -> None:
        """记住用户拖到的位置（0/0 视为"还没拖过"）。"""
        if int(x) <= 0 and int(y) <= 0:
            self._fixed = None
            return
        self._fixed = (int(x), int(y))

    def drag_move(self) -> bool:
        """开始一次拖动（后台跟手），**立即返回**。

        2026-11-29 用户实测「界面还是不能拖动」。原来用
        `ReleaseCapture + WM_NCLBUTTONDOWN/HTCAPTION` 让系统接管移动循环 —— 但 js_api 调用是
        异步的、窗口又带 `WS_EX_NOACTIVATE` 且无边框，这条路径在真机上不生效。
        现在改成**自己跟手**：记下窗口与光标起点，后台每 8ms 读一次光标、把窗口挪到
        「起点 + 位移」；左键一松就停（不依赖前端 mouseup，鼠标拖到窗口外同样有效）。
        拖完把最终位置回调出去（`on_moved`）并记成固定位置。
        """
        if not self._hwnd:
            return False
        if self._dragging:
            return True
        lib = _user32()
        rect = wintypes.RECT()
        if not lib.GetWindowRect(self._hwnd, ctypes.byref(rect)):
            return False
        start_cursor = _cursor_pos()
        if start_cursor is None:
            return False
        self._dragging = True
        self._log(
            f"面板拖动开始：窗口=({rect.left},{rect.top}) 光标={start_cursor} "
            f"尺寸=({rect.right - rect.left}x{rect.bottom - rect.top})"
        )
        threading.Thread(
            target=self._drag_loop,
            args=((rect.left, rect.top), start_cursor,
                  (rect.right - rect.left, rect.bottom - rect.top)),
            name="mc-overlay-drag",
            daemon=True,
        ).start()
        return True

    def _drag_loop(self, start_win, start_cursor, size) -> None:
        lib = _user32()
        hwnd = self._hwnd
        width, height = size
        try:
            while True:
                if not (lib.GetAsyncKeyState(VK_LBUTTON) & 0x8000):
                    break
                cursor = _cursor_pos()
                if cursor is None:
                    break
                # 钳制在**虚拟屏幕**范围内：坐标一旦算飞，窗口会跑到屏幕外，
                # 用户看到的就是"一拖就没了"（2026-11-29 实测反馈）。
                left, top, right, bottom = _virtual_screen()
                x = start_win[0] + (cursor[0] - start_cursor[0])
                y = start_win[1] + (cursor[1] - start_cursor[1])
                x = max(left - width + 80, min(x, right - 80))
                y = max(top, min(y, bottom - 60))
                lib.SetWindowPos(
                    hwnd, None, x, y, width, height,
                    SWP_NOZORDER | SWP_NOACTIVATE,
                )
                time.sleep(0.008)
        except Exception as exc:  # noqa: BLE001
            self._log(f"面板拖动中断：{exc}")
        finally:
            self._dragging = False
            rect = wintypes.RECT()
            try:
                if lib.GetWindowRect(hwnd, ctypes.byref(rect)):
                    self._fixed = (rect.left, rect.top)
                    self._log(f"面板拖动结束：({rect.left},{rect.top})")
                    if self._on_moved is not None:
                        self._on_moved(rect.left, rect.top)
            except Exception:  # noqa: BLE001
                pass

    def toggle(self) -> bool:
        """热键回调：显示 ↔ 隐藏。返回切换后是否可见。

        ⚠️ 2026-11-29 事故：重写 `drag_move` 时替换块把本方法**一起删掉**了，
        热键回调于是抛 `AttributeError: no attribute 'toggle'`，面板永远显示不出来
        （用户看到"任务栏有图标、但按快捷键没反应"）。现在有测试钉住它必须存在。
        """
        with self._lock:
            if self._visible:
                self.hide()
            else:
                self.show()
            return self._visible

    @property
    def visible(self) -> bool:
        return self._visible

    @property
    def hwnd(self) -> int:
        return self._hwnd

    # -- 全局热键 ------------------------------------------------------------

    def start_hotkey(self) -> str:
        """注册全局热键并起消息循环。返回最终生效的组合（可能是备用键）。"""
        candidates = [self._hotkey_text, DEFAULT_HOTKEY, FALLBACK_HOTKEY]
        parsed_candidates: list[tuple[str, tuple[int, int]]] = []
        seen: set[str] = set()
        for text in candidates:
            if not text or text in seen:
                continue
            seen.add(text)
            parsed = parse_hotkey(text)
            if parsed is not None:
                parsed_candidates.append((text, parsed))
        if not parsed_candidates:
            self._log(f"热键写得有问题，解析不出任何组合：{self._hotkey_text!r}")
            return ""

        self._stop.clear()
        result: dict[str, str] = {"active": ""}
        ready = threading.Event()

        def _loop() -> None:
            lib = _user32()
            mods = vk = 0
            for text, (candidate_mods, candidate_vk) in parsed_candidates:
                if lib.RegisterHotKey(None, HOTKEY_ID, candidate_mods | MOD_NOREPEAT, candidate_vk):
                    mods, vk = candidate_mods, candidate_vk
                    result["active"] = text
                    break
            ready.set()
            if not result["active"]:
                return
            msg = wintypes.MSG()
            while not self._stop.is_set():
                if lib.GetMessageW(ctypes.byref(msg), None, 0, 0) <= 0:
                    break
                if msg.message == WM_HOTKEY and int(msg.wParam) == HOTKEY_ID:
                    try:
                        self.toggle()
                    except Exception as exc:  # noqa: BLE001
                        self._log(f"热键切换面板失败：{exc!r}")
            lib.UnregisterHotKey(None, HOTKEY_ID)

        self._hotkey_thread = threading.Thread(target=_loop, name="mc-overlay-hotkey", daemon=True)
        self._hotkey_thread.start()
        ready.wait(timeout=2.0)
        active = result.get("active") or ""
        if active:
            self._log(f"面板热键：{active}")
        else:
            self._log(f"热键注册失败（{self._hotkey_text} / 备用组合都被占用），只能从主窗口入口打开面板")
        return active

    def stop(self) -> None:
        self._stop.set()
        try:
            _user32().UnregisterHotKey(None, HOTKEY_ID)
        except Exception:  # noqa: BLE001
            pass
        thread = self._hotkey_thread
        if thread is not None and thread.is_alive():
            try:
                # 用 PostThreadMessage 唤醒 GetMessage，让它退出
                kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
                kernel32.GetCurrentThreadId.restype = wintypes.DWORD
                _user32().PostThreadMessageW(thread.ident or 0, 0x0012, 0, 0)  # WM_QUIT
            except Exception:  # noqa: BLE001
                pass
        self.hide()
        self._hotkey_thread = None
