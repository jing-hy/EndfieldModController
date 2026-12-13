# SPDX-License-Identifier: AGPL-3.0-only
"""注入动手侧：找 PID / 枚举目标进程已加载模块 / 远程线程 LoadLibraryW / 等进程与模块出现。

真正碰 Win32 的实现在顶层 `injector`（既有、带正确 argtypes/restype，别在这里重写一遍）；
本模块只按"注入需要哪几步"把它编排成可被用例层判断调用的原语。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from .. import injector as _injector


def find_process_id(process_name: str) -> int:
    return _injector.find_process_id(process_name)


def process_alive(pid: int) -> bool:
    """这个 pid 现在还在不在（只问存在性，不枚举模块）—— 判据本身在 `injector.process_alive`。"""
    return _injector.process_alive(pid)


def loaded_modules(pid: int) -> list[str]:
    """目标进程里已加载的模块**文件名**（小写）。读不到返回空列表（权限不足等）。"""
    return _injector.list_loaded_modules(pid)


def inject_dll(pid: int, dll_path: Any) -> None:
    _injector.inject_dll(pid, Path(dll_path))


def wait_for_process(process_name: str, timeout: float, interval: float = 0.5) -> int:
    """轮询等进程出现；超时返回 0（**不抛**，由用例层决定怎么记）。"""
    deadline = time.time() + max(0.0, float(timeout))
    while time.time() < deadline:
        pid = find_process_id(process_name)
        if pid:
            return int(pid)
        time.sleep(interval)
    return 0


def wait_for_module(pid: int, module_name: str, timeout: float, interval: float = 0.5) -> bool:
    """轮询等某个模块出现在目标进程里（IL2CPP 的 GameAssembly.dll）。超时返回 False。"""
    wanted = str(module_name).lower()
    deadline = time.time() + max(0.0, float(timeout))
    while time.time() < deadline:
        if wanted in {name.lower() for name in loaded_modules(int(pid))}:
            return True
        time.sleep(interval)
    return False


def is_module_loaded(pid: int, module_name: str) -> bool:
    return str(module_name).lower() in {name.lower() for name in loaded_modules(int(pid))}


__all__ = [
    "find_process_id", "inject_dll", "is_module_loaded", "loaded_modules",
    "process_alive", "wait_for_module", "wait_for_process",
]
