# SPDX-License-Identifier: AGPL-3.0-only
"""查"谁正在锁着这个文件" —— Windows Restart Manager 的最小封装。

为什么需要（2026-11-29 用户要求：「加个进程追踪，提示要关掉哪个」）：
「还原游戏本体」失败时原来只会说"被其它进程占用 —— 官方启动器、GameSDK、游戏本体、
杀毒软件"，用户在任务管理器里**根本不知道该结束哪一个**；而真实现场是游戏目录自带的
`PlatformProcess.exe`（不在托盘、名字也不在任何名单里），用户只能靠猜。

这里用 Windows 自带的 Restart Manager（`rstrtmgr.dll`，零新依赖、不需要第三方工具）
反查每个文件的持锁进程，拿到 **PID + 映像名**，调用方据此：① 把名字点给用户；
② 结束"确定是我们该收的"那几个。

这不是判据：查不到就返回空，调用方只把它当提示来源。
"""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes
from pathlib import Path
from typing import Any, Callable

_CCH_RM_MAX_APP_NAME = 255
_CCH_RM_MAX_SVC_NAME = 63
_ERROR_MORE_DATA = 234


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


class _RM_UNIQUE_PROCESS(ctypes.Structure):
    _fields_ = [("dwProcessId", wintypes.DWORD), ("ProcessStartTime", _FILETIME)]


class _RM_PROCESS_INFO(ctypes.Structure):
    _fields_ = [
        ("Process", _RM_UNIQUE_PROCESS),
        ("strAppName", wintypes.WCHAR * (_CCH_RM_MAX_APP_NAME + 1)),
        ("strServiceShortName", wintypes.WCHAR * (_CCH_RM_MAX_SVC_NAME + 1)),
        ("ApplicationType", wintypes.DWORD),
        ("AppStatus", wintypes.DWORD),
        ("TSSessionId", wintypes.DWORD),
        ("bRestartable", wintypes.BOOL),
    ]


def _load() -> dict[str, Callable[..., Any]] | None:
    """加载 rstrtmgr 的四个入口；失败返回 None（非 Windows / 组件缺失都走这条）。"""
    if os.name != "nt":
        return None
    try:
        dll = ctypes.WinDLL("rstrtmgr.dll")
    except OSError:
        return None

    dll.RmStartSession.argtypes = [ctypes.POINTER(wintypes.DWORD), wintypes.DWORD, wintypes.WCHAR * 256]
    dll.RmStartSession.restype = wintypes.DWORD
    dll.RmRegisterResources.argtypes = [
        wintypes.DWORD, wintypes.UINT, ctypes.POINTER(wintypes.LPCWSTR),
        wintypes.UINT, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p,
    ]
    dll.RmRegisterResources.restype = wintypes.DWORD
    dll.RmGetList.argtypes = [
        wintypes.DWORD, ctypes.POINTER(wintypes.UINT), ctypes.POINTER(wintypes.UINT),
        ctypes.POINTER(_RM_PROCESS_INFO), ctypes.POINTER(wintypes.UINT),
    ]
    dll.RmGetList.restype = wintypes.DWORD
    dll.RmEndSession.argtypes = [wintypes.DWORD]
    dll.RmEndSession.restype = wintypes.DWORD
    return {
        "start": dll.RmStartSession,
        "register": dll.RmRegisterResources,
        "get": dll.RmGetList,
        "end": dll.RmEndSession,
    }


def _holders_of_one(fns: dict[str, Callable[..., Any]], path: str) -> list[dict[str, Any]]:
    """单个文件的持锁进程（PID + 映像名）。任何一步失败都当成"查不到"。"""
    handle = wintypes.DWORD(0)
    # 会话 key 随便给一个非空字符串即可（RM 用它做逻辑分组，不参与鉴权）
    key = (wintypes.WCHAR * 256)()
    key.value = "endfieldmodcontroller"
    if fns["start"](ctypes.byref(handle), 0, key) != 0:
        return []
    try:
        files = (wintypes.LPCWSTR * 1)(path)
        if fns["register"](handle.value, 1, files, 0, None, 0, None) != 0:
            return []
        needed = wintypes.UINT(0)
        count = wintypes.UINT(0)
        reasons = wintypes.UINT(0)
        result = fns["get"](handle.value, ctypes.byref(needed), ctypes.byref(count), None, ctypes.byref(reasons))
        if result != _ERROR_MORE_DATA:
            # 0 = 没人锁（进程已释放句柄）；其它值 = 查询失败
            return []
        infos = (_RM_PROCESS_INFO * needed.value)()
        count = wintypes.UINT(needed.value)
        result = fns["get"](handle.value, ctypes.byref(needed), ctypes.byref(count), infos, ctypes.byref(reasons))
        if result != 0:
            return []
        rows: list[dict[str, Any]] = []
        for index in range(count.value):
            info = infos[index]
            app = str(info.strAppName or "").strip()
            rows.append({
                "pid": int(info.Process.dwProcessId),
                "name": Path(app).name if app else "",
                "app": app,
            })
        return rows
    finally:
        try:
            fns["end"](handle.value)
        except Exception:  # noqa: BLE001 —— 收尾失败不该影响结果
            pass


def lock_holders(paths: list[Path | str]) -> dict[str, list[dict[str, Any]]]:
    """`{文件绝对路径: [{"pid": 9328, "name": "PlatformProcess.exe", "app": "全路径"}]}`。

    只返回**确实有进程锁着**的文件；查不到的条目不会出现在结果里（调用方据
    "某个文件不在结果里"判断它其实没被占用）。
    """
    fns = _load()
    if fns is None:
        return {}
    found: dict[str, list[dict[str, Any]]] = {}
    for raw in paths:
        try:
            path = Path(raw)
            if not path.is_file():
                continue
            resolved = str(path.resolve())
        except OSError:
            continue
        rows = _holders_of_one(fns, resolved)
        if rows:
            found[resolved] = rows
    return found
