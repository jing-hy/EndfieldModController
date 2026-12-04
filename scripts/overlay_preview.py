#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""单独开一个「统一面板」浮窗 —— 不用开游戏就能调外观、试拖动。

用法：
    python scripts/overlay_preview.py                    # 按 config.json 的主题
    python scripts/overlay_preview.py --theme light
    python scripts/overlay_preview.py --theme dark --alpha 0.9

为什么要有它：面板的观感（整窗半透明 / 圆角 / 不进任务栏 / 跟手拖动）以前只能靠"进游戏看一眼"，
调一版验一版成本太高。这里跑的是**同一套代码** —— `overlay_host.style_overlay_window()` 与
`OverlayHost.drag_move()`，页面也是同一个产物 `web/dist/overlay/overlay.html`；
所以看到的就是游戏里那块面板，只是数据来自一份假 js_api（读不到真动作清单，会显示"还没有可切换的动作"）。

试完点面板右上「收起」或直接关掉这个进程；它不会注册全局热键（游戏里那块已经占着同一个组合）。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from endfieldmodcontroller import overlay_host  # noqa: E402


class PreviewApi:
    """面板要的最小接口（假数据）：只为把界面点起来 + 让拖动走真实代码。"""

    def __init__(self, host: overlay_host.OverlayHost, theme: str, hotkey: str) -> None:
        self._host = host
        self._theme = theme
        self._hotkey = hotkey
        self._window = None

    def attach_window(self, window) -> None:
        self._window = window

    def _status(self) -> dict:
        return {
            "intro_pending": False,
            "theme": self._theme,
            "theme_accent": "blue",
            "game_running": True,
            "game_window": "",
            "actions_ready": False,
            "controller_dir": "",
            "user_ini": "",
            "hotkey": self._hotkey,
            "scale": 1.0,
            "reload_busy": False,
            "reload_last": None,
        }

    def bootstrap(self) -> dict:
        return {"ok": True, "actions": [], "groups": [], "status": self._status()}

    def status(self) -> dict:
        return self._status()

    def panel_drag(self) -> dict:
        started = self._host.drag_move()
        return {"ok": bool(started), "dragging": bool(started)}

    def close(self) -> dict:
        # 「收起」= 关掉预览进程（不是隐藏后留一个看不见的窗口）
        if self._window is not None:
            self._window.destroy()
        return {"ok": True}

    def ack_intro(self) -> dict:
        return {"ok": True}

    def rescan(self) -> dict:
        return {"ok": True}

    def reload(self) -> dict:
        return {"ok": False, "message": "预览窗口不重载游戏配置"}

    def apply_action(self, wire_id) -> dict:
        return {"ok": False, "error": "预览窗口不能切档"}


def _config_theme() -> str:
    """沿用管理器里的主题（读不到就 light，与 AppConfig 默认一致）。"""
    try:
        from endfieldmodcontroller.config import AppConfig

        return str(getattr(AppConfig.load(), "theme", "light") or "light")
    except Exception:  # noqa: BLE001 - 预览不该因为读配置失败起不来
        return "light"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="单独开一个统一面板浮窗（调外观 / 试拖动）")
    parser.add_argument("--theme", choices=("light", "dark"), default=None)
    parser.add_argument("--alpha", type=float, default=None,
                        help="整窗透明度 0.5~1.0（默认按主题：浅色更实一点）")
    parser.add_argument("--hotkey", default=overlay_host.DEFAULT_HOTKEY,
                        help="只用于面板底部提示文字，预览窗口不注册全局热键")
    args = parser.parse_args(argv)

    theme = args.theme or _config_theme()
    if args.alpha is None:
        alpha = overlay_host._PANEL_ALPHA_LIGHT if theme == "light" else overlay_host._PANEL_ALPHA
    else:
        alpha = max(0.5, min(1.0, float(args.alpha)))

    html = overlay_host.overlay_html_path()
    if not html.is_file():
        print("缺覆盖层产物：" + str(html), file=sys.stderr)
        print("先跑 python scripts\\build_frontend.py", file=sys.stderr)
        return 2

    try:
        import webview
    except Exception as exc:  # noqa: BLE001
        print("没有 pywebview（" + str(exc) + "）—— 先按 requirements.txt 装依赖", file=sys.stderr)
        return 2

    host = overlay_host.OverlayHost(
        None,
        hotkey=args.hotkey,
        alpha=alpha,
        log=lambda message: print("[" + theme + "] " + message, flush=True),
    )
    api = PreviewApi(host, theme, args.hotkey)
    window = webview.create_window(
        "统一面板（预览）",
        str(html),
        js_api=api,
        width=384,
        height=700,
        frameless=True,
        on_top=True,
        transparent=True,
        focus=False,
        resizable=False,
        easy_drag=False,
    )
    api.attach_window(window)

    def ready() -> None:
        # 窗口建好后套与游戏里同一套样式，再显示；不注册全局热键（游戏里那块占着同一组合）。
        print("native=" + repr(window.native), flush=True)
        try:
            print("handle=" + repr(getattr(window.native, "Handle", "NO-ATTR")), flush=True)
        except Exception as exc:  # noqa: BLE001
            print("handle err=" + repr(exc), flush=True)
        host.attach(window)
        info = host.bind()
        print("bind：" + repr(info), flush=True)
        look = info.get("look") or {}
        print("面板样式：" + repr(look), flush=True)
        host.show()

    webview.start(ready)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
