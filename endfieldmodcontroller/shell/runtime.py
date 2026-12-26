# SPDX-License-Identifier: AGPL-3.0-only
"""进程/线程原语：PID 之外的时钟、事件、线程、退出钩子、硬退出与标准输出。

领域层要"等 2 秒再轮询""起一个监督线程""退出前还锁再 `os._exit`"，但它不该认识
`threading` / `atexit` / `sys`：这些"怎么跑"的机制全在本文件，判断留在 `usecases/app/`。
"""
from __future__ import annotations

import atexit
import os
import sys
import threading
import time
from typing import Any, Callable


def monotonic() -> float:
    """单调时钟（覆盖层监督线程用它算"游戏稳定运行多久"）。"""
    return time.monotonic()


def now() -> float:
    """墙上时钟（锁的年龄用它算）。"""
    return time.time()


def new_event() -> Any:
    """一个可跨线程的停止旗标（`set / is_set / wait`）。"""
    return threading.Event()


def start_thread(name: str, target: Callable[[], None]) -> None:
    """起一个**守护**线程（进程退出不用等它）。"""
    threading.Thread(target=target, name=name, daemon=True).start()


def at_exit(hook: Callable[[], None]) -> None:
    """注册正常退出钩子（`os._exit` 那条路不经过它，所以还得显式还锁）。"""
    atexit.register(hook)


def hard_exit(code: int) -> None:
    """立刻退出进程（`os._exit`：跳过 atexit/finally，见 `usecases/app/shutdown.py`）。"""
    os._exit(code)


def command_line() -> list[str]:
    """本进程的命令行参数（不含程序名）—— 源方式启动与打包后口径一致。"""
    return list(sys.argv[1:])


def stdout_utf8() -> None:
    """把标准输出切成 UTF-8 + replace。

    控制台默认是 GBK：`get_state` 里带 "⇒" 这类字符会让 print 直接抛 UnicodeEncodeError
    （2026-10-26 实测：exe --cli 崩在 position 9833，一个箭头就把诊断命令干掉了）。
    诊断输出本来就是给人看的，宁可显示成"?"也别崩。
    """
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def print_line(text: str) -> None:
    """往标准输出打一行（`--cli` 的 JSON 与缺 pywebview 的提示都走它）。"""
    print(text)


def managed_bridge() -> bool:
    """是否由受管父进程（Tauri 壳）拉起的 `--bridge` 模式。"""
    return os.environ.get("EMC_MANAGED_BRIDGE", "").strip() == "1"
