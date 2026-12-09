# SPDX-License-Identifier: AGPL-3.0-only
"""诊断域的**运行期状态**（会话 id、锁、监视线程、最近游戏启动时刻、环境报告缓存）。

⚠️ 状态集中在这里，**门面不再持有可变全局** —— 以前 `diagnostics._LAST_GAME_START = …`
能改到"真正被读的那份"，靠的是"门面就是实现"；拆包后门面只剩转发，
再让调用方改门面属性就会变成**改了没人看**的假绿。所以统一走本模块的函数。
"""
from __future__ import annotations

import threading

#: 写日志的锁（三个文件同一行一起写，避免交错）。
LOG_LOCK = threading.RLock()

#: 监视线程的互斥（同一时刻只允许一个监视器）。
MONITOR_LOCK = threading.Lock()
#: 当前监视线程（`stop_process_monitor()` 要能 join 它）。
MONITOR_THREAD: threading.Thread | None = None
#: 「请停下」信号：`stop_process_monitor()` 置位，监视循环每轮检查一次。
#: 没有它的话，关窗口时那个最长 1800 秒的监视线程根本没法早点收工。
MONITOR_STOP = threading.Event()

#: 最近一次游戏进程被发现的时间 —— 用它判断抓到的日志是"本次现场"还是上一次的旧文件。
#: 旧日志当现场用比没有更危险（2026-10-04：那份 `d3d11_log.txt` 12,667,256 字节
#: 跨 10:34→11:04 一字未变，却在包里被当成现场）。
LAST_GAME_START = 0.0

#: 环境报告的 45 秒缓存（一次崩溃会连着走两条路，不能为此跑两遍 PowerShell）。
ENV_REPORT_CACHE: tuple[float, str] | None = None
ENV_REPORT_TTL = 45.0


def mark_game_started(when: float) -> None:
    """记下"这次游戏是什么时候起来的"。"""
    global LAST_GAME_START
    LAST_GAME_START = float(when)


def mark_game_started_now() -> float:
    import time

    mark_game_started(time.time())
    return LAST_GAME_START


def game_started_at() -> float:
    return LAST_GAME_START


def set_monitor_thread(thread: threading.Thread | None) -> None:
    global MONITOR_THREAD
    MONITOR_THREAD = thread


def monitor_thread() -> threading.Thread | None:
    return MONITOR_THREAD


def clear_stop() -> None:
    MONITOR_STOP.clear()


def request_stop() -> None:
    MONITOR_STOP.set()


def stop_requested() -> bool:
    return MONITOR_STOP.is_set()


def cached_env_report() -> tuple[float, str] | None:
    return ENV_REPORT_CACHE


def store_env_report(at: float, text: str) -> None:
    global ENV_REPORT_CACHE
    ENV_REPORT_CACHE = (at, text)
