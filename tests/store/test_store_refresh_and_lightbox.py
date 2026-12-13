# SPDX-License-Identifier: AGPL-3.0-only
"""商城「进页面不自动刷新」「大图一直加载中」的两条回归（2026-11-07 实测报障）。

用户原话：
1. 「现在进入 mod 商城还是不会自动增量刷新索引」
2. 「点到 mod 详情里打开不是第一张的图片会一直加载不出来，显示大图加载中…（点任意处取消）」

根因：
1. 顶部增量刷新原来是 loadMore().finally(refreshHead) —— 列表读完才轮到它，慢；而且
   界面上完全没有痕迹，busy/失败还被前端静默吞掉 ⇒ 看起来就是「根本没刷新」。
   后端同理：成功时 launch.log 一行都不写。
2. detail 的 images 只有 full/big/thumb 三档，没有 thumb_big ⇒ 预取的永远是缩略图，
   点开大图每次都要现下，而灯箱在没图时只会一直显示「大图加载中…」。

**这里只留后端那半边**：`mod_store_head_refresh` 成功时也要落一行 launch.log
（断言的是返回值与日志副作用，不读源码）。

前端那半边（进页面并行刷新、busy 排队重试、失败要可见、时龄展示、灯箱开关）已迁到行为测试：
`frontend/tests/store-refresh-lightbox.test.js`、`frontend/tests/store-detail-images.test.js`。
"""
from __future__ import annotations

from endfieldmodcontroller import launcher, modstore
from endfieldmodcontroller.adapters.session_ports import build_session_ports
from endfieldmodcontroller.api import EndfieldModControllerApi


def test_backend_logs_head_refresh_result(monkeypatch) -> None:
    """成功也要落一行 launch.log —— 否则事后完全查不出「到底刷没刷过」。"""
    lines: list[str] = []
    monkeypatch.setattr(launcher, "_append_log", lambda cfg, msg, **kw: lines.append(str(msg)))
    monkeypatch.setattr(
        modstore, "head_refresh",
        lambda config, log=None: {"ok": True, "added": 2, "items": [{"id": 1}], "total": 9},
    )
    monkeypatch.setattr(modstore, "category_counts", lambda items, nsfw="blur": {"total": 1})
    monkeypatch.setattr(modstore, "index_state", lambda index, now=None: {"items": 9, "age": 1})

    class _Fake:
        config = object()

    # ⚠️ 2026-12-10（卡 #23）：写日志改走会话端口（Observe），与真实对象一致 ——
    #    组合根注入的端口持有 owner（要读 owner.config），这里照同样的形状造，别造"只有 config"的空壳。
    fake = _Fake()
    fake.session_ports = build_session_ports(fake)
    out = EndfieldModControllerApi.mod_store_head_refresh(fake, "blur")
    assert out["ok"] is True and out["added"] == 2
    # 日志里必须带上「这次加了几条」这个事实（措辞不作要求）
    assert lines, "成功的顶部刷新也必须写日志，否则事后无从查证"
    assert any("2" in line for line in lines), lines
