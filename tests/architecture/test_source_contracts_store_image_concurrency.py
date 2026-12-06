# SPDX-License-Identifier: AGPL-3.0-only
"""商城图片下载的**全局**并发闸门（源码契约）。

从 tests/store/test_store_detail_image_slow_load.py 搬出来的：这三条断言的是 modstore.py 的写法
（常量、进程级信号量、_fetch_image 必须走它），不是可观察行为 —— 要行为化就得真跑 12 路并发下载，
慢且看站点脸色（实测那台机器 12 路会让整批全部失败）。按测试分层规范，断言源码形态只住 architecture/。
前端轮询那四条行为断言在 frontend/tests/store-detail-image-slow-load.test.js。
"""
from __future__ import annotations

from pathlib import Path

MODSTORE = Path(__file__).resolve().parents[2] / "endfieldmodcontroller" / "modstore.py"


def test_image_concurrency_is_global_not_per_batch() -> None:
    """并发闸门必须是**进程级**的：每个批次各开 6 路，两个批次叠上去就是 12 路全失败。"""
    text = MODSTORE.read_text(encoding="utf-8")
    assert "IMAGE_CONCURRENCY = 6" in text, "没有全局并发上限"
    assert "_IMAGE_SLOTS = threading.BoundedSemaphore(IMAGE_CONCURRENCY)" in text, "没有全局信号量"
    fetch = text.split("def _fetch_image(", 1)[1].split("def _drain_images(", 1)[0]
    assert "with _IMAGE_SLOTS:" in fetch, "_fetch_image 没走全局闸门（并发上限形同虚设）"
