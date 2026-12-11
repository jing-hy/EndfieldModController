# SPDX-License-Identifier: AGPL-3.0-only
"""启动时间线打点：只是把 `ports.trace.mark` 包一层，**打点失败绝不能影响启动**。

时间线的点（entry / api / window …）由 `usecases/app/startup.py` 按启动顺序打；
整行汇总仍在 `startup_trace.report_line()`（诊断域），本文件不重复实现它。
"""
from __future__ import annotations

from . import ports as _ports


def mark(ports: _ports.Ports, name: str) -> None:
    """打一个点；任何异常都吞掉 —— 用户要的是能开起来，不是一条完美的诊断线。"""
    try:
        ports.trace.mark(name)
    except Exception:  # noqa: BLE001 —— 打点失败绝不能影响启动
        pass
