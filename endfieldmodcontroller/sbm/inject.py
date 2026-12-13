# SPDX-License-Identifier: AGPL-3.0-only
"""注入动手侧：找 PID / 判 IL2CPP 就绪 / 远程线程 LoadLibraryW / 等进程出现。

真正碰 Win32 的模块枚举实现在顶层 `injector`（既有、带正确 argtypes/restype，别在这里
重写一遍）；本模块只按"注入需要哪几步"把它编排成可被用例层判断调用的原语。

## 为什么"等 GameAssembly.dll"不能只看模块枚举（2026-12-13 现场）

同一台机器上的 `watch-samples.jsonl`：游戏进程出来 6 秒内能读到 41 个模块，之后
**Toolhelp 与 psapi 同时返回空**，一路空到游戏退出（反作弊接管进程查询）。只按模块清单
判断就会得出"等不到 GameAssembly.dll（IL2CPP 未就绪）"——而玩家屏幕上的游戏早就进主界面了，
真正发生的是"读不到"，不是"没加载"。

所以判据分两档（`il2cpp_ready`）：
  * **读得到模块** ⇒ 以 `GameAssembly.dll` 为准（最准确，照旧）；
  * **读不到模块** ⇒ 用"进程里出现了游戏窗口"当证据：Unity 主窗口是在脚本运行时（IL2CPP）
    初始化之后才创建的，能看见窗口就说明 il2cpp 符号已可解析（插件不会再自我禁用）。
"""
from __future__ import annotations

import ctypes
import os
import time
from pathlib import Path
from typing import Any, Callable

from .. import injector as _injector
from . import constants as _constants


def find_process_id(process_name: str) -> int:
    return _injector.find_process_id(process_name)


def process_alive(pid: int) -> bool:
    """这个 pid 现在还在不在（只问存在性，不枚举模块）—— 判据本身在 `injector.process_alive`。"""
    return _injector.process_alive(pid)


def loaded_modules(pid: int) -> list[str]:
    """目标进程里已加载的模块**文件名**。读不到返回空列表（权限不足等）。"""
    return _injector.list_loaded_modules(pid)


def modules_status(pid: int) -> tuple[list[str], bool]:
    """`(文件名, 是否真的读到了)` —— 判"这个模块在不在"之前必须先看第二位。"""
    return _injector.list_loaded_modules_ex(pid)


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
    """轮询等某个模块出现在目标进程里。超时返回 False。

    ⚠️ **不要用它等 IL2CPP**（读不到模块时它会一直等下去）：用 `wait_for_il2cpp`。
    """
    wanted = str(module_name).lower()
    deadline = time.time() + max(0.0, float(timeout))
    while time.time() < deadline:
        if wanted in {name.lower() for name in loaded_modules(int(pid))}:
            return True
        time.sleep(interval)
    return False


def is_module_loaded(pid: int, module_name: str) -> bool:
    return str(module_name).lower() in {name.lower() for name in loaded_modules(int(pid))}


# ── IL2CPP 就绪（模块清单 + 窗口两条证据） ───────────────────────────────────

if os.name == "nt":  # pragma: no cover - 非 Windows 上整条探测退化为"读不到"
    from ctypes import wintypes as _wt

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _WNDENUMPROC = ctypes.WINFUNCTYPE(_wt.BOOL, _wt.HWND, _wt.LPARAM)
    _user32.EnumWindows.argtypes = (_WNDENUMPROC, _wt.LPARAM)
    _user32.EnumWindows.restype = _wt.BOOL
    _user32.GetWindowThreadProcessId.argtypes = (_wt.HWND, ctypes.POINTER(_wt.DWORD))
    _user32.GetWindowThreadProcessId.restype = _wt.DWORD
    _user32.IsWindowVisible.argtypes = (_wt.HWND,)
    _user32.IsWindowVisible.restype = _wt.BOOL


def has_visible_window(pid: int) -> bool:
    """目标进程此刻有没有一个**可见的顶层窗口**（读不到模块时的 IL2CPP 就绪证据）。

    为什么它能当证据：终末地是 Unity IL2CPP 游戏，主窗口由**托管代码**创建 —— 窗口出来
    就说明 il2cpp 运行时已经初始化完，插件不会再因"解析不到 il2cpp 符号"自我禁用。
    只读窗口归属（`GetWindowThreadProcessId`），不碰进程内存、不注入。
    """
    if os.name != "nt" or not pid:
        return False

    def _callback(hwnd, _lparam):
        try:
            owner = _wt.DWORD(0)
            _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if int(owner.value) == int(pid) and _user32.IsWindowVisible(hwnd):
                found[0] = True
                return False          # 找到一个就停
        except Exception:  # noqa: BLE001 —— 枚举窗口失败按"没有"处理（继续等）
            pass
        return True

    found = [False]
    try:
        _user32.EnumWindows(_WNDENUMPROC(_callback), 0)
    except Exception:  # noqa: BLE001
        return False
    return bool(found[0])


def il2cpp_ready(pid: int, *,
                 modules_reader: Callable[[int], tuple[list[str], bool]] | None = None,
                 window_probe: Callable[[int], bool] | None = None) -> bool:
    """IL2CPP 到底能不能注入：**读得到模块就以 GameAssembly.dll 为准，读不到才看窗口**。"""
    read_modules = modules_reader or modules_status
    read_window = window_probe or has_visible_window
    names, readable = read_modules(int(pid))
    if readable:
        wanted = _constants.IL2CPP_MODULE.lower()
        return any(str(name).lower() == wanted for name in names)
    return bool(read_window(int(pid)))


def wait_for_il2cpp(pid: int, timeout: float, interval: float = 0.5, *,
                    modules_reader: Callable[[int], tuple[list[str], bool]] | None = None,
                    window_probe: Callable[[int], bool] | None = None) -> bool:
    """轮询等"可以注入了"（超时返回 False，由用例层决定怎么记，不抛）。"""
    deadline = time.time() + max(0.0, float(timeout))
    while time.time() < deadline:
        if il2cpp_ready(int(pid), modules_reader=modules_reader, window_probe=window_probe):
            return True
        time.sleep(max(0.01, float(interval)))
    return False


__all__ = [
    "find_process_id", "has_visible_window", "il2cpp_ready", "inject_dll",
    "is_module_loaded", "loaded_modules", "modules_status", "process_alive",
    "wait_for_il2cpp", "wait_for_module", "wait_for_process",
]
