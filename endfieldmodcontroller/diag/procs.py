# SPDX-License-Identifier: AGPL-3.0-only
"""进程事实（接口层）：PID 枚举、命令行、存活与退出码、模块枚举（Win32）。

⚠️ 这里只"看进程"，**判退出原因、要不要取证**在 `usecases/diag/monitor.py`。
"""
from __future__ import annotations

import csv
import os
import subprocess
from typing import Any

from .constants import STILL_ACTIVE

# 最近一次读命令行失败的原因（写进崩溃报告，免得"读不到"变成一个谜）
_LAST_COMMAND_LINE_ERROR = ""
_KERNEL32 = None


#: 「没有匹配」时 `tasklist` 自己写的那句提示（**中文系统上是 GBK 字节**）。
#: 只要认得出这一句，就能肯定"进程确实不在"，而不会把它当成读出来的结果。
_NO_MATCH_MARKERS = ("No tasks are running", "没有运行的任务", "沒有執行的工作")


def _tasklist_unavailable(text: str) -> bool:
    """输出是不是 `tasklist` 的提示/报错（而不是一行 CSV）。"""
    lowered = text.strip().lower()
    if not lowered:
        return True
    if lowered.startswith(("info:", "error:", "错误:")):
        return True
    return any(marker.lower() in lowered for marker in _NO_MATCH_MARKERS)


def tasklist_rows(image_name: str, timeout: float = 4.0) -> list[str]:
    """`tasklist` 的 CSV 行（非 Windows / 失败返回空表）。

    ⚠️ **不要写死 `encoding="utf-8"`**（2026-12-13，用户诊断包 `20261213-183943`）：
    `tasklist` 在中文系统上把「没有运行的任务」按 **GBK** 写出来，按 utf-8 解码会变成
    一串乱码并原样写进 launch.log 的「进程」行 —— 读日志的人只能看到乱码，
    判断不了那次到底是"没在跑"还是"读失败"。现在按系统 OEM 代码页解，
    再兜一层"认得出这句提示就当没有"。
    """
    if os.name != "nt":
        return []
    command = ["tasklist", "/FI", f"IMAGENAME eq {image_name}", "/FO", "CSV", "/NH"]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="oem",
            errors="replace",
            timeout=timeout,
            creationflags=creationflags,
        )
    except Exception:  # noqa: BLE001 —— 拿不到进程清单不该打断任何流程
        return []
    text = result.stdout or ""
    if _tasklist_unavailable(text):
        return []
    return text.splitlines()


def process_ids(image_name: str) -> list[int]:
    """某个映像名当前的所有 PID（解析 tasklist 的 CSV）。"""
    ids: list[int] = []
    for line in tasklist_rows(image_name):
        try:
            row = next(csv.reader([line]))
            if len(row) >= 2 and row[1].strip().isdigit():
                ids.append(int(row[1].strip()))
        except Exception:  # noqa: BLE001
            continue
    return ids


def command_line(pid: int) -> str:
    """取某个进程的完整命令行（崩溃报告用）。

    ⚠️ **删掉了 `wmic` 兜底**（2026-10-04）：`wmic` 自 Windows 11 24H2 起默认不再随系统提供，
    那条兜底在新系统上必然失败且**没有任何记录**（这里连日志都不写），留着只会让人以为
    "命令行读不到是权限问题"。现在只有 PowerShell 一条路径，失败就在报告里写明原因。
    """
    if os.name != "nt":
        return ""
    global _LAST_COMMAND_LINE_ERROR
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        ps = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             f"(Get-CimInstance Win32_Process -Filter \"ProcessId={int(pid)}\").CommandLine"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=8,
            creationflags=creationflags,
        )
    except Exception as exc:  # noqa: BLE001
        _LAST_COMMAND_LINE_ERROR = f"读取命令行失败: {exc}"
        return ""
    text = (ps.stdout or "").strip()
    if not text:
        _LAST_COMMAND_LINE_ERROR = (ps.stderr or "").strip()[:200] or "PowerShell 没有返回命令行"
        return ""
    _LAST_COMMAND_LINE_ERROR = ""
    return text.splitlines()[-1].strip()


def command_line_error() -> str:
    """最近一次 `command_line()` 失败的原因（空串 = 上次成功或还没读过）。"""
    return _LAST_COMMAND_LINE_ERROR


def _kernel32() -> Any:
    """带正确 argtypes/restype 的 kernel32。

    2026-10-01 修：原先直接用 `ctypes.windll.kernel32` 且不声明签名，ctypes 会按
    `c_int` 解释返回值 —— 64 位下进程句柄往往远大于 2³¹，被截断成负数/0 之后
    `WaitForSingleObject` 永远判不出"进程已退出"，进程监视只能空转到超时，
    崩溃取证整条链静默失效（界面只留一行"进程监视异常"）。
    """
    global _KERNEL32
    if _KERNEL32 is not None:
        return _KERNEL32
    import ctypes
    from ctypes import wintypes

    lib = ctypes.WinDLL("kernel32", use_last_error=True)
    lib.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    lib.OpenProcess.restype = wintypes.HANDLE
    lib.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    lib.WaitForSingleObject.restype = wintypes.DWORD
    lib.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    lib.GetExitCodeProcess.restype = wintypes.BOOL
    lib.CloseHandle.argtypes = [wintypes.HANDLE]
    lib.CloseHandle.restype = wintypes.BOOL
    _KERNEL32 = lib
    return lib


def open_handle(pid: int) -> int | None:
    if os.name != "nt":
        return None
    handle = _kernel32().OpenProcess(0x1000 | 0x00100000, False, int(pid))
    return int(handle) if handle else None


def exited(handle: int) -> bool:
    if os.name != "nt":
        return True
    return _kernel32().WaitForSingleObject(handle, 0) == 0


def exit_code(handle: int) -> int | None:
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    code = wintypes.DWORD(0)
    if _kernel32().GetExitCodeProcess(handle, ctypes.byref(code)):
        return int(code.value)
    return None


def close_handle(handle: int | None) -> None:
    if handle and os.name == "nt":
        _kernel32().CloseHandle(handle)


def still_active() -> int:
    """`STILL_ACTIVE` 的取值（用例层用它判断"这次读到的不是退出码"）。"""
    return STILL_ACTIVE


def running_modules(images: tuple[str, ...], limit: int = 40) -> list[str]:
    """用 `tasklist /m` 读指定进程当前加载的模块（只读；失败返回空）。"""
    out: list[str] = []
    for image in images:
        try:
            proc = subprocess.run(
                ["tasklist", "/m", "/fi", f"IMAGENAME eq {image}.exe", "/fo", "csv", "/nh"],
                capture_output=True, text=True, timeout=20,
                encoding="oem", errors="replace",   # 同上：提示语是 GBK
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            continue
        for row in (proc.stdout or "").splitlines():
            if not row.strip().startswith('"'):
                continue
            for token in row.split(","):
                name = token.strip().strip('"')
                low = name.lower()
                if low.endswith(".dll") and ("nv" in low or "vulkan" in low):
                    entry = f"[{image}] {name}"
                    if entry not in out:
                        out.append(entry)
            if len(out) >= limit:
                return out
    return out
