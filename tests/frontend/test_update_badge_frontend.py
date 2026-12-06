# SPDX-License-Identifier: AGPL-3.0-only
"""自更新徽章的收尾判据（2026-10-16，反馈者报「更新不了」）。

**事故**：后端在"已有下载任务在跑"时会**静默**把那个任务的进度当成自更新的结果回给界面
（见 `api._dep_busy_result` 的说明）。前端 `pollDownload()` 又只看一条消息文本判"是否下好"：

    const ok = /已下载|完成/.test(msg);

而组件更新任务正常结束时的消息正是「完成」⇒ 徽章报「更新包已下载，等待你选择何时安装」，
其实什么都没下、程序还是旧版 ⇒ 用户看到的就是「更新不了」，日志里还一句都没有。

**现在钉住两条**：① 轮询必须按 `app_update` 认任务、按 `pending_apply` 认结果；
② 后端明确拒绝（`busy`）时必须给用户一句人话，不能装作开始下载了。

这两条属于"用户看到的界面行为"，由 `frontend/tests/update-badge.test.js` 真挂载组件断言
（伪造进度回报走一遍轮询，看文案/弹窗）。本文件只留**产物**判据：程序加载的是构建产物。
"""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "web" / "dist" / "index.html"


def test_dist_bundle_contains_the_fix():
    """**产物必须跟着源码走**（程序加载的是 `web/dist/index.html`，不是源码）。"""
    if not DIST.is_file():
        pytest.skip("没有构建产物（本地没跑过 vite build）")
    html = DIST.read_text(encoding="utf-8", errors="replace")
    assert "app_update" in html, "产物里没有这次修复 —— 改了 frontend/ 但没重建 web/dist/index.html"
