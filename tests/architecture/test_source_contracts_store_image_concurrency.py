# SPDX-License-Identifier: AGPL-3.0-only
"""商城图片下载的**全局**并发闸门（源码契约）。

从 tests/store/test_store_detail_image_slow_load.py 搬出来的：这三条断言的是实现写法
（常量、进程级信号量、取图必须走它），不是可观察行为 —— 要行为化就得真跑 12 路并发下载，
慢且看站点脸色（实测那台机器 12 路会让整批全部失败）。按测试分层规范，断言源码形态只住 architecture/。
前端轮询那四条行为断言在 frontend/tests/store-detail-image-slow-load.test.js。

⚠️ 2026-12-08（卡 #32）拆包后，实现从 `modstore.py` 搬到 `store/`：
常量在 `store/constants.py`、闸门与取图在 `store/images.py`；门面 `modstore._IMAGE_SLOTS`
与它是**同一对象**（`character_avatars` 也按这个对象共用同一道闸门，见
`tests/architecture/test_store_module_layout.py`）。
"""
from __future__ import annotations

from pathlib import Path

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
CONSTANTS = PKG / "store" / "constants.py"
IMAGES = PKG / "store" / "images.py"


def test_image_concurrency_is_global_not_per_batch() -> None:
    """并发闸门必须是**进程级**的：每个批次各开 6 路，两个批次叠上去就是 12 路全失败。"""
    constants = CONSTANTS.read_text(encoding="utf-8")
    assert "IMAGE_CONCURRENCY = 6" in constants, "没有全局并发上限"
    text = IMAGES.read_text(encoding="utf-8")
    assert "_IMAGE_SLOTS = threading.BoundedSemaphore(IMAGE_CONCURRENCY)" in text, "没有全局信号量"
    fetch = text.split("def fetch_image(", 1)[1].split("def fetch_many(", 1)[0]
    assert "with _IMAGE_SLOTS:" in fetch, "取图没走全局闸门（并发上限形同虚设）"
