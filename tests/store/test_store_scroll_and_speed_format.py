# SPDX-License-Identifier: AGPL-3.0-only
"""更新依赖时「查上游最新版」这一步必须能被看见（2026-11-07 实测报障）。

用户原话：「为什么最开始一下这么慢，**在干什么**」（点了「下载并补齐组件」，前面 41 秒
日志一片空白）。

根因：`runtime_deps._resolve_builtin_asset` 里查上游 release（网页路线 + 自动换镜像 + 探测）
是整个更新里最慢的一步，**原来前面一行日志都不写** ⇒ 界面看起来像卡死。

这条断言的是**函数返回值与日志副作用**（真调 `_resolve_builtin_asset`），不读源码。

同文件的另三件事已迁到行为测试：
  * 商城无限滚动（哨兵有没有被盯上、滚到底会不会加载）→
    `frontend/tests/store-scroll-speed-format.test.js`；
  * `humanSize()` 不许把浮点原样印上屏 → 同上（直接测返回值）；
  * 从详情返回要回到原位置 → `frontend/tests/store-scroll-restore.test.js`。
"""
from __future__ import annotations


def test_release_lookup_reports_progress(monkeypatch) -> None:
    """查上游最新版这一步必须**先报开始**、慢的时候再报用时（之前 41 秒零日志）。"""
    import time

    from endfieldmodcontroller import offline_deps, runtime_deps
    from endfieldmodcontroller.builtin import notes as builtin_notes
    from endfieldmodcontroller.builtin import upstream as builtin_upstream

    notes: list[str] = []
    # 打桩点跟着实现搬家：日志与"取上游最新版"都已经在接口层，门面那层只是注入端口。
    monkeypatch.setattr(builtin_notes, "note", lambda cfg, msg: notes.append(str(msg)))
    monkeypatch.setattr(offline_deps, "resolve_offline", lambda cfg, key: None)
    clock = {"t": 1000.0}
    monkeypatch.setattr(time, "time", lambda: clock["t"])

    def slow(*args, **kwargs):
        clock["t"] += 12.5
        return ("https://example.invalid/x.zip", "v9.9.9", "x.zip", "")

    monkeypatch.setattr(builtin_upstream, "latest_release_asset", slow)

    out = runtime_deps._resolve_builtin_asset(None, "XXMI", "SpectrumQT/XXMI-Launcher", "xxmi")
    assert out[1] == "v9.9.9"
    assert notes, "查上游版本必须先写一行「正在读取…」，否则界面看起来像卡死"
    assert any("正在读取上游最新版本" in n for n in notes), "查版本前必须先写一行「正在读取…」"
    assert any("查最新版本用了" in n for n in notes), "超过 2 秒必须回报实际用时"
