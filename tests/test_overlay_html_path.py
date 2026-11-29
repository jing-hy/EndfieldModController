# SPDX-License-Identifier: AGPL-3.0-only
r"""覆盖层页面路径的两种布局（2026-11-29 打包后启动失败的回归）。

真实报错（用户实测）：「launch failed: 完整性检查失败: 统一面板（外部覆盖层）缺少前端产物：
C:/Users/ADMINI~1/AppData/Local/Temp/_MEI000077e02/web/dist/overlay/overlay.html」。

根因：`build_exe.py` 的 `ADD_DATA` 是 `("web/dist", "web")`，PyInstaller 把**源目录**
`web/dist` 映射成目标 `web` ⇒ 包里实际是 `web\overlay\overlay.html`。主界面有回退
（`web/dist/index.html` 不存在就用 `web/index.html`），所以一直没暴露；覆盖层这个函数
是新写的、只认 `web/dist/...`，于是启动自检直接判缺失。

这里钉住：两种布局都要能定位到，且优先返回**真实存在**的那条。
"""
from __future__ import annotations

import sys
from pathlib import Path

from endfieldmodcontroller import overlay_host


def _freeze(monkeypatch, root: Path) -> None:
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(root), raising=False)


def test_finds_packaged_layout_without_dist_layer(tmp_path, monkeypatch):
    """打包布局：web/overlay/overlay.html（没有 dist 这一层）。"""
    target = tmp_path / "web" / "overlay" / "overlay.html"
    target.parent.mkdir(parents=True)
    target.write_text("<html></html>", encoding="utf-8")
    _freeze(monkeypatch, tmp_path)

    assert overlay_host.overlay_html_path() == target


def test_finds_source_layout_with_dist_layer(tmp_path, monkeypatch):
    """源码布局：web/dist/overlay/overlay.html。"""
    target = tmp_path / "web" / "dist" / "overlay" / "overlay.html"
    target.parent.mkdir(parents=True)
    target.write_text("<html></html>", encoding="utf-8")
    _freeze(monkeypatch, tmp_path)

    assert overlay_host.overlay_html_path() == target


def test_prefers_source_layout_when_both_exist(tmp_path, monkeypatch):
    """两种都在时优先 web/dist（与源码一致，便于本地调试）。"""
    packed = tmp_path / "web" / "overlay" / "overlay.html"
    packed.parent.mkdir(parents=True)
    packed.write_text("<html>packed</html>", encoding="utf-8")
    source = tmp_path / "web" / "dist" / "overlay" / "overlay.html"
    source.parent.mkdir(parents=True)
    source.write_text("<html>source</html>", encoding="utf-8")
    _freeze(monkeypatch, tmp_path)

    assert overlay_host.overlay_html_path() == source


def test_returns_source_layout_when_nothing_exists(tmp_path, monkeypatch):
    """都不存在时返回源码布局（调用方据此报错，拼出来的路径要可读）。"""
    _freeze(monkeypatch, tmp_path)

    assert overlay_host.overlay_html_path() == (
        tmp_path / "web" / "dist" / "overlay" / "overlay.html"
    )