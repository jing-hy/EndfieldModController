# SPDX-License-Identifier: AGPL-3.0-only
"""主窗口与覆盖层窗口的**动手侧**：标题、底色、可选中文字、事件挂接、GUI 循环。

`pywebview` 只在本文件被 import —— 领域层不认识它（`usecases/app/` 里出现 `webview`
就是分层被踩穿，由 `tests/architecture/test_app_module_layout.py` 钉着）。
"""
from __future__ import annotations

from typing import Any, Callable

try:
    import webview  # type: ignore
except Exception:  # pragma: no cover
    webview = None

#: 主窗口尺寸（逻辑像素）与最小尺寸（980x680 是两栏布局不挤的下限）。
WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 800
WINDOW_MIN_SIZE = (980, 680)
#: 覆盖层面板：透明置顶、无边框、不抢焦点。
PANEL_WIDTH = 384
PANEL_HEIGHT = 700

# 窗口的初始背景色：WebView2 初始化那 1~2 秒里窗口内容是空的，默认白色在深色
# 主题下很刺眼，看起来也像"卡住了"（2026-10-01 实测：从零启动窗口先白屏，
# 加载页因此几乎看不到）。按主题给底色，白屏期直接就是主题色。
# （主题 → 颜色是"长什么样"，所以留在接口层；领域层只把 theme 传进来。）
BACKGROUND_LIGHT = "#eef2f7"
BACKGROUND_DARK = "#0a0e13"


def available() -> bool:
    """pywebview 装了没有（没装时 `main` 要打印一句提示并正常退出）。"""
    return webview is not None


def background_color(theme: Any) -> str:
    """按主题选窗口底色（`light` 一档，其余一律深色）。"""
    return BACKGROUND_LIGHT if str(theme or "light") == "light" else BACKGROUND_DARK


def create_main_window(title: str, url: str, js_api: Any, background_color: str) -> Any:
    """建主窗口（标题 / 底色 / 最小尺寸 / 允许选中文字）。"""
    return webview.create_window(
        title,
        url,
        js_api=js_api,
        width=WINDOW_WIDTH,
        height=WINDOW_HEIGHT,
        min_size=WINDOW_MIN_SIZE,
        background_color=background_color,
        # 允许选中/复制文字（用户 2026-10-01 要求「日志框要允许复制」）。
        # pywebview 默认 text_select=False，会在 WebView2 层禁掉选择，CSS 压不住。
        text_select=True,
    )


def create_overlay_window(title: str, url: str, js_api: Any) -> Any:
    """建覆盖层面板窗口（透明置顶、无边框、初始隐藏、不可缩放）。"""
    return webview.create_window(
        title,
        url,
        js_api=js_api,
        width=PANEL_WIDTH,
        height=PANEL_HEIGHT,
        frameless=True,
        on_top=True,
        transparent=True,
        focus=False,
        resizable=False,
        easy_drag=False,
        hidden=True,
        text_select=False,
    )


def attach_closing(window: Any, handler: Callable[[], bool]) -> None:
    """把 `closing` 回调挂到窗口上（拿不到 events 的 pywebview 版本直接跳过）。"""
    try:
        events = getattr(window, "events", None)
        if events is not None and hasattr(events, "closing"):
            events.closing += handler
    except Exception:  # noqa: BLE001
        pass


def start(on_ready: Callable[[], Any] | None = None) -> None:
    """进 GUI 循环；带覆盖层时先把"就绪回调"交给 pywebview（它在 GUI 起好后跑一次）。"""
    if on_ready is not None:
        webview.start(on_ready)
    else:
        webview.start()
