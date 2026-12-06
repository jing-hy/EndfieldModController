# SPDX-License-Identifier: AGPL-3.0-only
"""面板能拖动 + 主题跟随（2026-11-29 用户实测的两条反馈）。

用户原话：「统一管理器还是不能移动啊，而且浅色时文字也是白的，看不清」。

根因：
  1) 上一轮为了"不能拖"把 `WS_CAPTION` / `WS_THICKFRAME` 去掉了，确实没有拖动热区 ——
     但用户要的是**能移动**。现在改由标题栏驱动：后端 `ReleaseCapture +
     WM_NCLBUTTONDOWN/HTCAPTION` 让系统接管拖动，拖完把位置写进配置。
  2) `overlay.html` 把 `data-theme="dark"` 写在 `<body>` 上，正是这个就近定义压过了 JS 设在
     `<html>` 的 light 变量 ⇒ 浅色主题下面板文字仍是白的。属性必须只在 html 上。
"""
from __future__ import annotations
import pytest

import tempfile
from pathlib import Path

from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.overlay_api import OverlayApi
from endfieldmodcontroller.overlay_host import OverlayHost

ROOT = Path(__file__).resolve().parents[2]
OVERLAY_HTML = ROOT / "frontend" / "overlay.html"


class _Env_ThemeAttributeTests:
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_theme_attribute():
    env = _Env_ThemeAttributeTests()
    yield env
    env._teardown()


def test_theme_attribute_is_not_pinned_on_body(env_theme_attribute) -> None:
    text = OVERLAY_HTML.read_text(encoding="utf-8")
    # 只看真正的 body 标签（注释里会提到历史写法，别被它误判）
    assert (chr(10) + "  <body>" + chr(10) in text)
    assert (chr(10) + "  <body data-theme" not in text), "data-theme 写在 body 上会压过 html 上的浅色变量（浅色下文字变白）"


def test_theme_is_set_on_document_element(env_theme_attribute) -> None:
    text = OVERLAY_HTML.read_text(encoding="utf-8")
    assert ('document.documentElement.setAttribute("data-theme"' in text)
    assert ('document.documentElement.setAttribute("data-theme-accent"' in text)


class _Env_DragMoveTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-overlay-move-")
        self.root = Path(self.tmp.name)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()


@pytest.fixture()
def env_drag_move():
    env = _Env_DragMoveTests()
    yield env
    env._teardown()


def test_origin_means_auto_layout(env_drag_move) -> None:
    host = OverlayHost(None)
    host.set_fixed_position(0, 0)
    assert (host._fixed is None), "0/0 表示还没拖过 ⇒ 继续自动贴右"


def test_saved_position_is_restored(env_drag_move) -> None:
    host = OverlayHost(None)
    host.set_fixed_position(120, 340)
    assert (host._fixed == (120, 340))


def test_panel_drag_without_host_reports_error(env_drag_move) -> None:
    config = AppConfig(runtime_dir=str(env_drag_move.root / "runtime"),
                       library_dir=str(env_drag_move.root / "library"))
    api = OverlayApi(None, config=config) if False else OverlayApi.__new__(OverlayApi)
    api._host = None
    result = api.panel_drag()
    assert (not result["ok"])
    assert ("还没创建" in result["error"])


class _Env_HotkeySurfaceTests:
    """热键要用的几个方法必须存在（2026-11-29 事故：toggle 被误删）。"""
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_hotkey_surface():
    env = _Env_HotkeySurfaceTests()
    yield env
    env._teardown()


def test_host_exposes_toggle_show_hide(env_hotkey_surface) -> None:
    host = OverlayHost(None)
    for name in ("toggle", "show", "hide", "bind", "start_hotkey"):
        assert (callable(getattr(host, name, None))), "OverlayHost 少了 " + name


class _Env_ReadyDelayTests:
    """面板要等游戏**稳定运行**才建窗（2026-11-29：「学一下 poser，出现太早了」）。"""
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_ready_delay():
    env = _Env_ReadyDelayTests()
    yield env
    env._teardown()


def test_not_ready_right_after_process_appears(env_ready_delay) -> None:
    from endfieldmodcontroller.overlay_host import overlay_ready
    assert (not overlay_ready(100.0, 105.0)), "刚出现 5 秒不该建窗（加载界面阶段）"


def test_ready_after_the_delay(env_ready_delay) -> None:
    from endfieldmodcontroller.overlay_host import overlay_ready
    assert (overlay_ready(100.0, 121.0))


def test_not_ready_when_game_is_not_running(env_ready_delay) -> None:
    from endfieldmodcontroller.overlay_host import overlay_ready
    assert (not overlay_ready(0.0, 999.0))


class _Env_OverlayLookTests:
    """面板要「半透明 + 圆角 + 整块可拖」（2026-12-04 用户要求，学外部那个浮窗）。"""
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_overlay_look():
    env = _Env_OverlayLookTests()
    yield env
    env._teardown()


def test_base_css_sets_panel_background(env_overlay_look) -> None:
    path = ROOT / "frontend" / "src" / "overlay" / "base.css"
    assert (path.is_file()), "缺 base.css：body 底色又会被 tokens.css 的不透明色占掉"
    text = path.read_text(encoding="utf-8")
    assert ("body" in text)
    assert ("#0c0e12" in text)


def test_main_js_imports_base_after_tokens(env_overlay_look) -> None:
    text = (ROOT / "frontend" / "src" / "overlay" / "main.js").read_text(encoding="utf-8")
    assert (text.index("styles/tokens.css") < text.index("./base.css")), "base.css 必须排在 tokens.css 之后，否则又被 body 底色盖回去"


def test_panel_does_not_paint_its_own_opaque_background(env_overlay_look) -> None:
    text = (ROOT / "frontend" / "src" / "overlay" / "overlay.css").read_text(encoding="utf-8")
    assert ("rgba(12, 14, 18, 0.9)" not in text), "窗口层统一压 alpha，页面里再叠不透明底只会混成灰雾"


def test_drag_zone_covers_whole_panel(env_overlay_look) -> None:
    text = (ROOT / "frontend" / "src" / "overlay" / "OverlayApp.vue").read_text(encoding="utf-8")
    assert ('<div class="ov" @mousedown="startDrag">' in text)
    assert ('closest("button, a, input, textarea, select, .ov-body")' in text)


def test_built_overlay_has_panel_background(env_overlay_look) -> None:
    html = ROOT / "web" / "dist" / "overlay" / "overlay.html"
    assert (html.is_file()), "缺覆盖层产物：跑 python scripts/build_frontend.py"
    text = html.read_text(encoding="utf-8", errors="replace")
    assert ("#0c0e12" in text), "产物是旧的：跑 python scripts/build_frontend.py"
