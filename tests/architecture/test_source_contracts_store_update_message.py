# SPDX-License-Identifier: AGPL-3.0-only
"""商城「一键更新」的源码契约：没有扫描结果时后端要给人话，而不是静默失败。

从 tests/frontend/test_frontend_store_update_all.py 搬出来的：这条断言的是**后端源码里的那句提示**，
不是可观察的行为（要断言行为得真调接口，那是另一件事）。按测试分层规范（CONTRIBUTING §二），
断言源码形态只允许住在 architecture/。前端行为的五条在 frontend/tests/store-update-all.test.js。

⚠️ 文案里的「扫描更新」是旧按钮名（现在是「索引更新」）—— 属产品文案不一致，已记进报告，未在本轮修。
   本契约只锁「失败时有一句可读的原因」这一层。
"""
from __future__ import annotations

from pathlib import Path

MIXINS = Path(__file__).resolve().parents[2] / "endfieldmodcontroller" / "api" / "mixins"


def test_update_all_without_a_scan_result_tells_the_user_what_to_do() -> None:
    """「一键更新」在没扫过时不许静默失败 —— 后端要返回一句可读的原因。"""
    text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(MIXINS.glob("*.py")))
    assert "还没有可用的扫描结果 —— 先点「扫描更新」" in text, (
        "没有扫描结果时前端只能弹「未知原因」—— 用户不知道下一步该点什么"
    )
