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

import tempfile
import unittest
from pathlib import Path

from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.overlay_api import OverlayApi
from endfieldmodcontroller.overlay_host import OverlayHost

ROOT = Path(__file__).resolve().parents[1]
OVERLAY_HTML = ROOT / "frontend" / "overlay.html"


class ThemeAttributeTests(unittest.TestCase):
    def test_theme_attribute_is_not_pinned_on_body(self) -> None:
        text = OVERLAY_HTML.read_text(encoding="utf-8")
        # 只看真正的 body 标签（注释里会提到历史写法，别被它误判）
        self.assertIn(chr(10) + "  <body>" + chr(10), text)
        self.assertNotIn(chr(10) + "  <body data-theme", text,
                         "data-theme 写在 body 上会压过 html 上的浅色变量（浅色下文字变白）")

    def test_theme_is_set_on_document_element(self) -> None:
        text = OVERLAY_HTML.read_text(encoding="utf-8")
        self.assertIn('document.documentElement.setAttribute("data-theme"', text)
        self.assertIn('document.documentElement.setAttribute("data-theme-accent"', text)


class DragMoveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-overlay-move-")
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_origin_means_auto_layout(self) -> None:
        host = OverlayHost(None)
        host.set_fixed_position(0, 0)
        self.assertIsNone(host._fixed, "0/0 表示还没拖过 ⇒ 继续自动贴右")

    def test_saved_position_is_restored(self) -> None:
        host = OverlayHost(None)
        host.set_fixed_position(120, 340)
        self.assertEqual(host._fixed, (120, 340))

    def test_panel_drag_without_host_reports_error(self) -> None:
        config = AppConfig(runtime_dir=str(self.root / "runtime"),
                           library_dir=str(self.root / "library"))
        api = OverlayApi(None, config=config) if False else OverlayApi.__new__(OverlayApi)
        api._host = None
        result = api.panel_drag()
        self.assertFalse(result["ok"])
        self.assertIn("还没创建", result["error"])


class HotkeySurfaceTests(unittest.TestCase):
    """热键要用的几个方法必须存在（2026-11-29 事故：toggle 被误删）。

    现场证据：日志里连刷 AttributeError（OverlayHost 没有 toggle 这个属性），
    用户看到的是"任务栏有图标、按快捷键没反应、面板永远看不到"。
    """

    def test_host_exposes_toggle_show_hide(self) -> None:
        host = OverlayHost(None)
        for name in ("toggle", "show", "hide", "bind", "start_hotkey"):
            self.assertTrue(callable(getattr(host, name, None)), "OverlayHost 少了 " + name)


class ReadyDelayTests(unittest.TestCase):
    """面板要等游戏**稳定运行**才建窗（2026-11-29：「学一下 poser，出现太早了」）。"""

    def test_not_ready_right_after_process_appears(self) -> None:
        from endfieldmodcontroller.overlay_host import overlay_ready
        self.assertFalse(overlay_ready(100.0, 105.0), "刚出现 5 秒不该建窗（加载界面阶段）")

    def test_ready_after_the_delay(self) -> None:
        from endfieldmodcontroller.overlay_host import overlay_ready
        self.assertTrue(overlay_ready(100.0, 121.0))

    def test_not_ready_when_game_is_not_running(self) -> None:
        from endfieldmodcontroller.overlay_host import overlay_ready
        self.assertFalse(overlay_ready(0.0, 999.0))


if __name__ == "__main__":
    unittest.main()