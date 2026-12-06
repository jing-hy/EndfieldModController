# SPDX-License-Identifier: AGPL-3.0-only
"""hot reload semantics.py 的源码结构契约

从 tests/launch/test_hot_reload_semantics.py 拆出来的：断言的是**源码/清单的结构契约**（"某个调用点必须存在""不许出现某写法"），
不是可观察的行为 —— 按测试分层规范只能住在 architecture/。同一批的行为断言仍留在原组。
"""
from __future__ import annotations
from __future__ import annotations
import inspect
import pathlib
import textwrap
import pytest
from endfieldmodcontroller import api as apimod
from endfieldmodcontroller import hot_reload
from endfieldmodcontroller.config import AppConfig

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _api_source() -> str:
    """拆包后「api 模块」= `api/mixins` 包；扫源码时把各 mixin 拼起来。"""
    from pathlib import Path as _Path
    root = _Path(__file__).resolve().parents[2] / "endfieldmodcontroller" / "api" / "mixins"
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(root.glob("*.py")))


def test_send_f10_does_not_claim_no_response():
    """★ 不能再出现"3DMigoto 没有响应"这种断言（那个判据不成立）。"""
    src = pathlib.Path(hot_reload.__file__).read_text(encoding="utf-8")
    assert "3DMigoto **没有**响应" not in src, (
        "又用 d3dx_user.ini 的 mtime 断言'没响应'了 —— 3DMigoto 只在变量脏时才写它"
    )
    assert "无法据此确认" in src, "应改成中性表述"
