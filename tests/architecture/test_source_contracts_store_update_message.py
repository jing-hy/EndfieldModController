# SPDX-License-Identifier: AGPL-3.0-only
"""商城「一键更新」的源码契约：没有扫描结果时后端要给人话，而不是静默失败。

从 tests/frontend/test_frontend_store_update_all.py 搬出来的：这条断言的是**后端源码里的那句提示**，
不是可观察的行为（要断言行为得真调接口，那是另一件事）。按测试分层规范（CONTRIBUTING §二），
断言源码形态只允许住在 architecture/。前端行为的五条在 frontend/tests/store-update-all.test.js。

⚠️ 按钮名以界面为准（2026-12-06：「扫描更新」已改叫「索引更新」，文案同步修正）。
   本契约只锁「失败时有一句可读的原因」这一层。

⚠️ 2026-12-10（卡 #23）：「一句可读的原因」已下沉到用例层
   （`usecases/session/tasks.py::update_request`），接口层只负责把它返回给前端。
   所以断言点跟着**搬到新位置**，并额外要求接口层真的调它 —— 判据没有放松。
"""
from __future__ import annotations

from pathlib import Path

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
MIXINS = PKG / "api" / "mixins"
TASKS= PKG / "usecases" / "session" / "index_tasks.py"
MESSAGES = PKG / "messages"

#: 没有扫描结果时必须给出的那句话 —— 2026-12-12 起写在文案包里，靠键取用。
NO_SCAN_KEY = "store.no_scan_result"
NO_SCAN_MESSAGE = "还没有可用的扫描结果 —— 先点「索引更新」"


def test_update_all_without_a_scan_result_tells_the_user_what_to_do() -> None:
    """「一键更新」在没扫过时不许静默失败 —— 后端要返回一句可读的原因。"""
    usecase = TASKS.read_text(encoding="utf-8")
    assert NO_SCAN_KEY in usecase, (
        "没有扫描结果时前端只能弹「未知原因」—— 用户不知道下一步该点什么（该句已移到用例层）"
    )
    catalog = "\n".join(p.read_text(encoding="utf-8") for p in sorted(MESSAGES.glob("*.py")))
    assert NO_SCAN_MESSAGE in catalog, "那句可读的原因也要真的登记在文案包里（否则界面只会看到键名）"
    text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(MIXINS.glob("*.py")))
    assert "update_request(" in text, (
        "接口层没走用例层的 update_request ⇒ 那句话不会真的回到前端"
    )
