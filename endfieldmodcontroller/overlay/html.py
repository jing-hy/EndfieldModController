# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层页面位置 —— **唯一真源**（app 建窗、启动自检、完整性检查都走这里）。
"""
from __future__ import annotations

from pathlib import Path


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
        root = Path(__file__).resolve().parents[2]
    candidates = [
        root / "web" / "dist" / "overlay" / "overlay.html",   # 源码 / 未来的打包布局
        root / "web" / "overlay" / "overlay.html",           # 当前 PyInstaller 布局（web/dist → web）
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]
