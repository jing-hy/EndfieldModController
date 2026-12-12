# SPDX-License-Identifier: AGPL-3.0-only
"""重载合并：把短时间内的多次 F10 合并成一次（**领先触发**）。

`hot_reload.send_f10` 要先把游戏拉前台、再 `SendInput`、还要按住 180ms
（见 `hot_reload.py` 的两条硬约束），一次 0.4~0.6 秒。js_api 调用跑在 GUI 线程上，
同步做会让面板点一下卡半秒 —— 所以"立即写值并返回，重载交给后台合并器"。
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

from ...messages import msg

#: **只用于合并连点**的窗口，不是"每次点击都要等的延迟"。
#: 2026-11-29 用户：「感觉切换有点慢，直接 F10 只要 0.2 秒」——原来这里是 0.5 秒，
#: 而且是"先等 0.5 秒再发 F10"，单次点击硬生生多出半秒。现在改成**领先触发**：
#: 第一下立刻发，只有"重载还没结束又点了第二下"才会用到这个窗口去合并。
RELOAD_DEBOUNCE_SECONDS = 0.12


class ReloadScheduler:
    """把短时间内的多次 F10 合并成一次；结果能被 `status()` 读到。"""

    def __init__(
        self,
        send: Callable[[], dict[str, Any]],
        *,
        debounce: float = RELOAD_DEBOUNCE_SECONDS,
    ) -> None:
        self._send = send
        self._debounce = max(0.0, float(debounce))
        self._lock = threading.Lock()
        self._event = threading.Event()
        self._thread: threading.Thread | None = None
        self._stopping = False
        self._pending = False
        self._running = False
        self._last_result: dict[str, Any] | None = None

    def schedule(self) -> None:
        with self._lock:
            self._pending = True
            if self._thread is None or not self._thread.is_alive():
                self._stopping = False
                self._thread = threading.Thread(
                    target=self._loop, name="mc-overlay-reload", daemon=True,
                )
                self._thread.start()
        self._event.set()

    def _loop(self) -> None:
        while True:
            self._event.wait()
            with self._lock:
                if self._stopping:
                    return
                self._pending = False
                self._running = True
                self._event.clear()
            # ★ **领先触发**（2026-11-29 用户：「切换有点慢，直接 F10 只要 0.2 秒」）：
            #   第一下点击立刻发 F10，不再先等去抖窗口 —— 否则单次点击白等半秒。
            #   去抖只用来处理"重载进行中又点了好几下"：那一轮结束后合并成一次。
            try:
                result = self._send()
            except Exception as exc:  # noqa: BLE001 - 重载失败要如实回给界面
                result = {"ok": False, "message": msg("panel.reload_failed", error=exc)}
            with self._lock:
                self._last_result = result
                self._running = False
                if not self._pending:
                    return
            # 还有排队的点击 ⇒ 等一个很短的合并窗口，把它们收成一次重载
            if self._debounce:
                time.sleep(self._debounce)

    @property
    def busy(self) -> bool:
        with self._lock:
            return bool(self._pending or self._running)

    @property
    def last_result(self) -> dict[str, Any] | None:
        with self._lock:
            return dict(self._last_result) if self._last_result else None

    def stop(self) -> None:
        with self._lock:
            self._stopping = True
        self._event.set()
