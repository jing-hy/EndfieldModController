# SPDX-License-Identifier: AGPL-3.0-only
"""全局热键的**注册与消息循环**（Win32 侧）。

热键只在**专用线程**里有效：`RegisterHotKey` 绑的是"当前线程的消息队列"，
`GetMessageW` 也必须在该线程上跑；停的时候用 `PostThreadMessageW(WM_QUIT)` 把
阻塞中的 `GetMessage` 唤醒（见 `quit_thread`）。
"""
from __future__ import annotations

import ctypes
from typing import Any, Callable

from ctypes import wintypes

from .win32 import user32

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

MOD_NOREPEAT = 0x4000

HOTKEY_ID = 0x4D43  # "MC"


def register(mods: int, vk: int) -> bool:
    """在整个线程上注册一次全局热键；被占用返回 False（调用方换备用组合）。"""
    try:
        return bool(user32().RegisterHotKey(None, HOTKEY_ID, int(mods) | MOD_NOREPEAT, int(vk)))
    except Exception:  # noqa: BLE001
        return False


def unregister() -> None:
    """注销本线程的全局热键（没注册过也不算错）。"""
    try:
        user32().UnregisterHotKey(None, HOTKEY_ID)
    except Exception:  # noqa: BLE001
        pass


def run_loop(on_hotkey: Callable[[], Any], stop: Any) -> None:
    """消息循环：直到 `stop` 被置位（或队列收到 WM_QUIT）为止，每次热键回调一次。

    退出时**一定**注销热键 —— 否则下次启动会撞上自己留下的占用。
    """
    lib = user32()
    msg = wintypes.MSG()
    try:
        while not stop.is_set():
            if lib.GetMessageW(ctypes.byref(msg), None, 0, 0) <= 0:
                break
            if msg.message == WM_HOTKEY and int(msg.wParam) == HOTKEY_ID:
                on_hotkey()
    finally:
        lib.UnregisterHotKey(None, HOTKEY_ID)


def quit_thread(thread_id: int) -> None:
    """用 PostThreadMessage 唤醒 GetMessage，让它退出（WM_QUIT）。"""
    try:
        user32().PostThreadMessageW(int(thread_id or 0), WM_QUIT, 0, 0)
    except Exception:  # noqa: BLE001
        pass
