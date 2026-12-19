# SPDX-License-Identifier: AGPL-3.0-only
"""全局测试桩（tests/ 根，作用到全部分组）。

**一、别让被测进程留下后台线程**

`EndfieldModControllerApi.__init__` 会起一条预热线程（扫 Mod 库、等 `ui_ready`、
拉角色表 / 公告 / 商城索引…）。测试里创建完实例用例就结束了，但那条线程还在跑：

* 轻则在下个用例打桩的 `fastnet.fetch` 上留下"莫名多出来的请求"
  （2026-11-07：`detail()` 用例断言 2 次请求，实际 3 次）；
* 重则长时间占着 **商城索引的读写锁**（全量拉 16 页要二三十秒），让后面的索引用例拿到
  `busy=True` 而不是真的刷新（同一天实测：全量跑 5 条索引用例失败，单独跑全绿）。

所以这里统一把"起预热线程"这一步桩掉。**`_warm_up` 本身不桩** —— 有测试（预热顺序、
索引自动刷新）要直接调它。

**二、让 `tests/support/` 可导入**

测试按被测对象分在 `tests/<组>/`（`docs/dev/测试分组.md`）。辅助代码（fake 端口、构造器）
集中在 `tests/support/`，各组用例用 `from support.fakes import ...` 引用 —— 所以这里把
`tests/` 本身放上 `sys.path`（`tests/` 不是包，没有 `__init__.py`）。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from endfieldmodcontroller import api

sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture(autouse=True)
def _no_background_warm_up_threads(monkeypatch):
    monkeypatch.setattr(api.EndfieldModControllerApi, "_start_warm_up", lambda self: None)


@pytest.fixture(autouse=True)
def _isolate_host_side_effects(request, monkeypatch):
    """全局隔离非目标用例的真实联网与宿主机扫描/子进程副作用。

    * `online` 用例保留真实官方 CDN / GitHub 联网路径；
    * `direct_diag` 用例直测 diag 原语自身（如 tasklist 解码），不拦截。
    """
    from endfieldmodcontroller.baseline import upstream as baseline_upstream
    from endfieldmodcontroller.diag import candidates, procs, shell

    if not request.node.get_closest_marker("online"):
        # 在最底层 opener 处拦截官方接口（一次拦住 fetch_official / probe / download_official_file），
        # 既彻底避免净化/隔离用例误连官方 CDN，又不遮蔽上层用例对 _official_opener 的显式打桩。
        # 同步挂在 game_original 门面上，保持 re-export 对象的同一性断言（test_baseline_module_layout）。
        from endfieldmodcontroller import game_original

        class _OfflineOpener:
            def open(self, *args, **kwargs):
                raise OSError("offline test stub")

        def _offline_opener():
            return _OfflineOpener()

        monkeypatch.setattr(baseline_upstream, "_official_opener", _offline_opener)
        monkeypatch.setattr(game_original, "_official_opener", _offline_opener)

    if not request.node.get_closest_marker("direct_diag"):
        monkeypatch.setattr(candidates, "find_named_files", lambda *a, **k: [])
        monkeypatch.setattr(procs, "tasklist_rows", lambda *a, **k: [])
        monkeypatch.setattr(procs, "command_line", lambda *a, **k: "")
        monkeypatch.setattr(procs, "running_modules", lambda *a, **k: [])
        monkeypatch.setattr(shell, "powershell", lambda *a, **k: ("", ""))
