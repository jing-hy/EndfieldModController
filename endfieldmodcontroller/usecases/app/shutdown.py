# SPDX-License-Identifier: AGPL-3.0-only
"""退出顺序（**唯一一处**）：停监督线程 → 销毁面板 → 接口收尾 → 还锁 → 强制退出。

⚠️ 这个顺序不能改：
   * **先停监督线程**（否则它可能在退出途中又去建窗）；
   * 面板窗口不销毁，pywebview 的 GUI 循环就不退出 ⇒ 进程留在后台、继续占着锁；
   * **还锁必须在 `os._exit` 之前显式做** —— `os._exit` 跳过 atexit/finally。
"""
from __future__ import annotations

from typing import Any

from . import lock as _lock
from . import ports as _ports


def run(ports: _ports.Ports, api: Any, session: Any) -> None:
    """关窗后的收尾（本函数不返回：最后一步是硬退出）。"""
    try:
        ports.automation.stop()
    except Exception:  # noqa: BLE001
        pass
    try:
        # 先叫停监督线程（否则它可能在退出途中又去建窗）
        session.stop.set()
        if session.host is not None:
            session.host.stop()
        if session.api is not None:
            session.api.shutdown()
    except Exception:  # noqa: BLE001
        pass
    try:
        api.shutdown()
    except Exception:  # noqa: BLE001
        pass
    # **先把防多开的锁还回去**：`os._exit` 会跳过 atexit/finally，锁就成了"残留锁"，
    # 下一次启动只能靠 PID/指纹去猜（2026-10-03 反馈者那四条"已有实例在运行"就是这么来的）。
    _lock.release(ports)
    ports.runtime.hard_exit(0)
