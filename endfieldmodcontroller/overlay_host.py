# SPDX-License-Identifier: AGPL-3.0-only
"""统一面板的外部窗口宿主 —— **门面**。

## 为什么是"外部窗口"而不是 ReShade addon

addon 面板必须跟着 ReShade 一起注入；Lite 版根本不含 ReShade，于是 Lite 用户没有面板
（`reshade_integration.deploy_panel` 在 Lite 下整段跳过）。把窗口搬到管理器进程里，
两版就都能用，ReShade 只负责画质。

## 分层（2026-12-12 v2 重构 · 卡 #39）

* 「要不要显示、贴在哪、拖动钳到哪」—— `usecases/overlay/`（`gate` 门禁、`geometry`
  贴边、`style` 档位、`host` 状态机、`service` 生命周期）；
* 「怎么动手」—— `overlay/`（win32 句柄、screen 屏幕光标、window 样式显隐、hotkey 消息循环、
  html 页面位置、process 进程模块）；
* 端口与组合根 —— `usecases/overlay/ports.py` + `adapters/overlay_ports.py`，本文件注入。

为什么这里还是按旧名 re-export：这是 `app.py`、`api/mixins/core.py`、`integrity`、
`launch/addons`、`adapters/selfcheck_ports` 与 5 个测试文件按名字取用的**旧入口**，
名字漂移会变成运行时 AttributeError。真正的实现在两个子包里。
"""
from __future__ import annotations

from typing import Any, Callable

from .adapters.overlay_ports import build_ports as _build_ports
from .overlay import hotkey as _iface_hotkey
from .overlay import html as _html
from .overlay import process as _process
from .overlay import screen as _screen
from .overlay import window as _window
from .overlay import win32 as _win32
from .usecases.overlay import gate as _gate
from .usecases.overlay import geometry as _geometry
from .usecases.overlay import host as _uc_host
from .usecases.overlay import hotkey as _hotkey
from .usecases.overlay import service as _service
from .usecases.overlay import style as _style
from .usecases.overlay.geometry import Bounds  # noqa: F401
from .usecases.overlay.hotkey import (  # noqa: F401
    DEFAULT_HOTKEY,
    FALLBACK_HOTKEY,
    MOD_ALT,
    MOD_CONTROL,
    MOD_SHIFT,
    MOD_WIN,
    format_hotkey,
    parse_hotkey,
)
from .usecases.overlay.gate import (  # noqa: F401
    INJECTION_GRACE,
    OVERLAY_READY_DELAY,
    evaluate_overlay_gate,
    overlay_ready,
)
from .usecases.overlay.service import OverlayService  # noqa: F401
from .usecases.overlay.style import (  # noqa: F401
    DEFAULT_MARGIN as _DEFAULT_MARGIN,
    DEFAULT_SIZE as _DEFAULT_SIZE,
    _PANEL_ALPHA,
    _PANEL_ALPHA_LIGHT,
    _PANEL_RADIUS,
)

# 接口层原语（名字沿用拆包前，测试与调用方按旧名取用）
overlay_html_path = _html.overlay_html_path
injected_in_process = _process.injected_in_process
probe_process = _process.probe
force_foreground = _window.force_foreground
resolve_hwnd = _window.resolve_hwnd
work_area_of_foreground = _screen.work_area_of_foreground
compute_bounds = _geometry.compute_bounds
_user32 = _win32.user32
_gdi32 = _win32.gdi32
_POINT = _win32.POINT
_MONITORINFO = _win32.MONITORINFO
_virtual_screen = _screen.virtual_screen
_cursor_pos = _screen.cursor_pos
_dpi_scale = _screen.dpi_scale
WM_HOTKEY = _iface_hotkey.WM_HOTKEY
MOD_NOREPEAT = _iface_hotkey.MOD_NOREPEAT
HOTKEY_ID = _iface_hotkey.HOTKEY_ID

# Win32 常量：调用方（含测试）按旧名取用
WS_EX_TOOLWINDOW = _win32.WS_EX_TOOLWINDOW
WS_EX_APPWINDOW = _win32.WS_EX_APPWINDOW
WS_EX_LAYERED = _win32.WS_EX_LAYERED
WS_EX_TOPMOST = _win32.WS_EX_TOPMOST
WS_EX_NOACTIVATE = _win32.WS_EX_NOACTIVATE
LWA_ALPHA = _win32.LWA_ALPHA
GWL_STYLE = _win32.GWL_STYLE
GWL_EXSTYLE = _win32.GWL_EXSTYLE
WS_CAPTION = _win32.WS_CAPTION
WS_THICKFRAME = _win32.WS_THICKFRAME
SWP_NOSIZE = _win32.SWP_NOSIZE
SWP_NOMOVE = _win32.SWP_NOMOVE
SWP_NOZORDER = _win32.SWP_NOZORDER
SWP_NOACTIVATE = _win32.SWP_NOACTIVATE
SWP_FRAMECHANGED = _win32.SWP_FRAMECHANGED
SWP_NOOWNERZORDER = _win32.SWP_NOOWNERZORDER
SWP_SHOWWINDOW = _win32.SWP_SHOWWINDOW
WM_NCLBUTTONDOWN = _win32.WM_NCLBUTTONDOWN
HTCAPTION = _win32.HTCAPTION
VK_LBUTTON = _win32.VK_LBUTTON
HWND_TOPMOST = _win32.HWND_TOPMOST
SW_HIDE = _win32.SW_HIDE
SW_SHOWNOACTIVATE = _win32.SW_SHOWNOACTIVATE
SW_SHOWNORMAL = _win32.SW_SHOWNORMAL


def _scaled_radius(hwnd: int) -> int:
    """按窗口 DPI 换算圆角像素（旧签名：取句柄；换算在 `usecases/overlay/style.py`）。"""
    return _style.scaled_radius(_screen.dpi_scale(hwnd))


def style_overlay_window(hwnd: int, alpha: float | None = None) -> dict[str, Any]:
    """把面板做成「不进任务栏 + 半透明 + 圆角」的浮窗，返回**回读**到的结果。

    旧签名保留：`alpha=None` 走深色主题的默认档；真实实现是接口层的
    `overlay/window.py:style_panel`（Win32 细节与 2026-12-04 的实验结论抄在那边）。
    """
    return _window.style_panel(
        hwnd, _style.alpha_level(_style.clamp_alpha(alpha)), _scaled_radius(hwnd),
    )


def apply_round_region(hwnd: int, radius: int | None = None) -> int:
    """把窗口裁成圆角矩形，返回实际用的半径像素（0 = 没裁成，退回直角）。"""
    return _window.apply_round_region(
        hwnd, _scaled_radius(hwnd) if radius is None else int(radius),
    )


class OverlayHost(_uc_host.OverlayHost):
    """门面注入版宿主：**组合根**在这里给宿主装端口。

    顺序与判断一律在 `usecases/overlay/host.py`；这里只多一句"端口从哪来"。
    """

    def __init__(self, window: Any = None, *, ports: Any = None, **kwargs: Any) -> None:
        super().__init__(window, ports=ports if ports is not None else _build_ports(), **kwargs)


def create_service(
    config: Any,
    webview: Any,
    api: Any,
    log: Callable[[str], None] | None = None,
) -> OverlayService:
    """组合根：把覆盖层服务接起来（入口只需要 `start()` 与 `shutdown()`）。

    参数与拆包前 `app.py` 那段初始化一一对应：`config` 决定开关与观感，
    `webview` 用来建窗，`api` 提供"游戏在不在跑"与本次启动的两条证据。
    """
    ports = _build_ports(webview=webview, api=api)
    hotkey = str(getattr(config, "panel_hotkey", "") or DEFAULT_HOTKEY)
    scale = float(getattr(config, "panel_scale", 1.0) or 1.0)

    def _make_panel_api() -> Any:
        from .overlay_api import OverlayApi

        return OverlayApi(api, hotkey=hotkey, scale=scale)

    return _service.OverlayService(
        config, ports, make_panel_api=_make_panel_api, log=log,
    )


__all__ = [
    "Bounds", "DEFAULT_HOTKEY", "FALLBACK_HOTKEY", "GWL_EXSTYLE", "GWL_STYLE",
    "HOTKEY_ID", "HTCAPTION", "HWND_TOPMOST", "LWA_ALPHA", "MOD_ALT", "MOD_CONTROL",
    "MOD_NOREPEAT", "MOD_SHIFT", "MOD_WIN", "OVERLAY_READY_DELAY", "OverlayHost",
    "OverlayService", "SWP_FRAMECHANGED", "SWP_NOACTIVATE", "SWP_NOMOVE",
    "SWP_NOOWNERZORDER", "SWP_NOSIZE", "SWP_NOZORDER", "SWP_SHOWWINDOW", "SW_HIDE",
    "SW_SHOWNOACTIVATE", "SW_SHOWNORMAL", "VK_LBUTTON", "WM_HOTKEY", "WM_NCLBUTTONDOWN",
    "WS_CAPTION", "WS_EX_APPWINDOW", "WS_EX_LAYERED", "WS_EX_NOACTIVATE",
    "WS_EX_TOOLWINDOW", "WS_EX_TOPMOST", "WS_THICKFRAME", "_DEFAULT_MARGIN",
    "_DEFAULT_SIZE", "_MONITORINFO", "_PANEL_ALPHA", "_PANEL_ALPHA_LIGHT", "_PANEL_RADIUS",
    "_POINT", "_cursor_pos", "_dpi_scale", "_gdi32", "_scaled_radius", "_user32",
    "_virtual_screen", "apply_round_region", "compute_bounds", "create_service",
    "evaluate_overlay_gate", "force_foreground", "format_hotkey", "injected_in_process",
    "overlay_html_path", "overlay_ready", "parse_hotkey", "resolve_hwnd",
    "style_overlay_window", "work_area_of_foreground",
]
