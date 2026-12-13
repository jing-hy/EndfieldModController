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
RELOAD_DEBOUNCE_SECONDS = 0.05

#: 先记等什么**再**查键态：查的那一下与调度之间，用户可能已经松开了 ——
#: 那一下界面会闪出"按着 Alt"的提示（2026-12-13 要求"没按就不显示"）。顺序反了就会闪。
#: 排队时轮询"Alt 还按着吗"的间隔。**只在确实按住 Alt 的那一小段里轮询**，平时零开销。
ALT_POLL_SECONDS = 0.1

#: 最多等多久（用户一直按着不放也要有尽头：到点照发，并如实说明"按着 Alt 可能不生效"）。
#: 正常按住-松开是 1~2 秒，30 秒足够；等不到就不再晾着用户。
ALT_WAIT_MAX_SECONDS = 30.0


class ReloadScheduler:
    """把短时间内的多次 F10 合并成一次；结果能被 `status()` 读到。"""

    def __init__(
        self,
        send: Callable[[], dict[str, Any]],
        *,
        debounce: float = RELOAD_DEBOUNCE_SECONDS,
        alt_held: Callable[[], bool] | None = None,
        alt_poll: float = ALT_POLL_SECONDS,
        alt_wait_max: float = ALT_WAIT_MAX_SECONDS,
    ) -> None:
        self._send = send
        self._debounce = max(0.0, float(debounce))
        # 按住 Alt 发 F10/按键会被游戏与注入器吞掉（见 hot_reload 的注释）。
        # 有 `alt_held` 就**先排队、松开 Alt 再发**；没给就保持原来的立即发。
        self._alt_held = alt_held
        self._alt_poll = max(0.01, float(alt_poll))
        self._alt_wait_max = max(0.0, float(alt_wait_max))
        self._waiting_alt = False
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
            self._wait_for_alt_release()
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

    def _wait_for_alt_release(self) -> None:
        """按住 Alt 就先等松开（**没按就一毫秒都不等**）。

        2026-12-13 用户要求：「刷新中提示别写"松开 Alt"，改成真去检测 —— 没按就不显示、
        立刻重载；按着就保持显示，等松开了再发」。面板点一下时游戏通常会拿到 Alt 键态，
        那时候发出去的 F10 会被吞掉（等于白切一档），所以等待本身就是修正确性。
        """
        probe = self._alt_held
        if probe is None:
            return
        self._waiting_alt = True
        deadline = time.monotonic() + self._alt_wait_max
        try:
            while time.monotonic() < deadline:
                if self._stopping:
                    return
                try:
                    held = probe()
                except Exception:  # noqa: BLE001 —— 判不出来就当没按住（别把重载卡死）
                    return
                if not held:
                    return
                time.sleep(self._alt_poll)
        finally:
            self._waiting_alt = False

    @property
    def waiting_alt(self) -> bool:
        """此刻是不是因为"按着 Alt"在排队（界面只在这个时候才需要提示）。"""
        return bool(self._waiting_alt)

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
