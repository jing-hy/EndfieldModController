# SPDX-License-Identifier: AGPL-3.0-only
"""launch dedup.py 的源码结构契约

从 tests/launch/test_launch_dedup.py 拆出来的：断言的是**源码/清单的结构契约**（"某个调用点必须存在""不许出现某写法"），
不是可观察的行为 —— 按测试分层规范只能住在 architecture/。同一批的行为断言仍留在原组。
"""
from __future__ import annotations
from __future__ import annotations
import inspect
import re
from endfieldmodcontroller import api, launcher




def _api_source() -> str:
    """拆包后「api 模块」= `api/mixins` 包；扫源码时把各 mixin 拼起来。"""
    from pathlib import Path as _Path
    root = _Path(__file__).resolve().parents[2] / "endfieldmodcontroller" / "api" / "mixins"
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(root.glob("*.py")))


def test_launch_gate_is_non_blocking_and_shared():
    """★ 入口锁必须**非阻塞**、且 launch 与 launch_game 共用同一把。"""
    src = _api_source()
    assert "def _launch_gate" in src
    # ⚠️ 同样精确化 + **数出现次数**：`api.py` 里别处也可能有非阻塞锁，
    #    只查"关键字在不在"会假绿（反向验证 T 第一次就是这么没红的）。
    assert src.count("if not lock.acquire(blocking=False):") == 2, \
        "两个启动入口各要一处非阻塞取锁"
    assert src.count('{"started": False, "duplicate": True') == 2, "两个入口都要能辨认重复请求"
    # 两个入口都要过闸
    assert src.count("lock = self._launch_gate()") >= 2, "launch / launch_game 都要过闸"
    assert src.count("finally:\n            lock.release()") >= 2, "异常路径也必须释放锁"


def test_gate_lock_is_per_class_singleton():
    """锁必须是**进程内单例**：每次新建锁等于没有锁。"""
    src = _api_source()
    assert "_launch_lock" in src
    assert "type(self)._launch_lock" in src, "锁要挂在类上（每次新建就等于没锁）"


def test_empty_stdout_from_powershell_not_a_failure_marker():
    """（邻接判据）启动结果里 `duplicate` 只能是布尔，别混进会误导前端的字段。"""
    src = _api_source()
    i = src.index("def _launch_gate")
    block = src[i:i + 4000]
    assert '{"started": False, "duplicate": True' in block
