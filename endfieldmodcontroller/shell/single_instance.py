# SPDX-License-Identifier: AGPL-3.0-only
"""单实例锁的**动手侧**：锁文件读写、进程指纹、PID 存活、本程序窗口枚举、结束残骸进程。

⚠️ ctypes / subprocess 只允许出现在本文件（以及 `temp.py` 的 `shutil`）：`usecases/app/`
要回答的是"算不算已有实例"，本文件只负责"把证据取回来、把动作做出来"。

锁里的判据为什么是**三件套**（PID + 进程指纹 + 窗口存在性），见
`usecases/app/lock.py` 的 `already_running` —— 那里是判断，本文件只是它的手。
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

#: `OpenProcess` 的最小权限（只用于查指纹 / 判存活，不需要 PROCESS_ALL_ACCESS）。
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
#: 本程序窗口的标题前缀（跨版本按前缀认：`EndfieldModController v1.0.4` 也算）。
_TITLE_PREFIX = "EndfieldModController"


def current_pid() -> int:
    """本进程的 PID。"""
    return os.getpid()


def exists(lock: Path) -> bool:
    """锁文件在不在。"""
    return Path(lock).is_file()


def lock_age_seconds(lock: Path) -> float | None:
    """锁文件写了多久（锁是启动时写的 ⇒ 约等于这个实例已经存活多久）。"""
    try:
        return max(0.0, time.time() - Path(lock).stat().st_mtime)
    except OSError:
        return None


def taskkill_pid(pid: int) -> None:
    """结束一个**已确认是残骸**的实例进程（无窗口 + 锁很老）。失败静默。"""
    try:
        subprocess.run(
            ["taskkill", "/F", "/PID", str(pid)],
            capture_output=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:  # noqa: BLE001
        pass


def process_fingerprint(pid: int) -> str:
    """进程指纹 = `<exe 全路径小写>|<创建时间>`；取不到返回空串。

    **创建时间那一半是必须的**：光比 exe 路径挡不住"旧锁里的 PID 被复用给同一个 exe 的
    新进程"（onefile 的父/子进程都叫这个名字），一比创建时间就露馅了。
    """
    if os.name != "nt":
        return ""
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_bool, ctypes.c_uint32]
        handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return ""
        try:
            size = ctypes.c_uint32(32768)
            buf = ctypes.create_unicode_buffer(size.value)
            kernel32.QueryFullProcessImageNameW.restype = ctypes.c_bool
            kernel32.QueryFullProcessImageNameW.argtypes = [
                ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32),
            ]
            ok = kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
            path = buf.value.lower() if ok else ""

            creation = wintypes.FILETIME()
            exit_t = wintypes.FILETIME()
            kernel_t = wintypes.FILETIME()
            user_t = wintypes.FILETIME()
            kernel32.GetProcessTimes.restype = ctypes.c_bool
            kernel32.GetProcessTimes.argtypes = [
                ctypes.c_void_p, ctypes.POINTER(wintypes.FILETIME), ctypes.POINTER(wintypes.FILETIME),
                ctypes.POINTER(wintypes.FILETIME), ctypes.POINTER(wintypes.FILETIME),
            ]
            has_time = bool(kernel32.GetProcessTimes(
                handle, ctypes.byref(creation), ctypes.byref(exit_t),
                ctypes.byref(kernel_t), ctypes.byref(user_t),
            ))
            started = ((creation.dwHighDateTime << 32) | creation.dwLowDateTime) if has_time else 0
            if not path and not started:
                return ""
            return f"{path}|{started}"
        finally:
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle(ctypes.c_void_p(handle))
    except Exception:  # noqa: BLE001
        return ""


def pid_alive(pid: int) -> bool:
    """这个 PID 是不是还活着。"""
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            # 声明类型：不声明的话 64 位下句柄会被截断（这个坑刚踩过）
            kernel32.OpenProcess.restype = ctypes.c_void_p
            kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_bool, ctypes.c_uint32]
            handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not handle:
                return False
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle(handle)
            return True
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def our_windows() -> list[int]:
    """屏幕上属于本程序的**可见窗口**（标题以 `EndfieldModController` 开头）。

    按标题前缀找而不是精确标题：标题里带版本号（`EndfieldModController v1.0.4`），
    前缀匹配连"旧版本实例"也能认出来 —— 这正是双击图标时该被拉到前面的那个窗口。
    """
    if os.name != "nt":
        return []
    try:
        import ctypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        found: list[int] = []
        proto = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def _visit(hwnd, _lparam):
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = int(user32.GetWindowTextLengthW(hwnd) or 0)
                if length <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if buf.value.startswith(_TITLE_PREFIX):
                    found.append(int(hwnd or 0))
            except Exception:  # noqa: BLE001
                pass
            return True

        callback = proto(_visit)
        user32.EnumWindows.argtypes = [proto, ctypes.c_void_p]
        user32.EnumWindows(callback, None)
        return found
    except Exception:  # noqa: BLE001
        return []


def focus_our_window() -> bool:
    """把已经开着的那个窗口拉到最前面（双击图标 = 想看到它，而不是"没反应"）。"""
    try:
        import ctypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        for hwnd in our_windows():
            try:
                user32.ShowWindow(ctypes.c_void_p(hwnd), 9)          # SW_RESTORE
                user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
                return True
            except Exception:  # noqa: BLE001
                continue
    except Exception:  # noqa: BLE001
        pass
    return False


def read_lock(lock: Path) -> dict:
    """读锁内容。兼容老格式（纯 PID 文本）—— 那种锁没有指纹，只能靠窗口兜底。"""
    try:
        raw = Path(lock).read_text(encoding="utf-8").strip()
    except OSError:
        return {}
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except ValueError:
        pass
    try:
        return {"pid": int(raw), "legacy": True}
    except ValueError:
        return {}


def write_lock(lock: Path) -> bool:
    """**抢**锁：`O_CREAT | O_EXCL` 原子创建，成功写进本进程 PID 与指纹并返回 True。

    原子创建是判据的最后一环：两个进程同时判定"没有别人"时，只有一个能创建成功。
    """
    try:
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    # ⚠️ 只有"已被别人抢到"才返回 False；其它 OSError（权限 / 磁盘）**照旧往上抛** ——
    #    `already_running` 的外层 except 会把它们当作"没有别的实例"放行（拆包前的口径）。
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "pid": os.getpid(),
            "fp": process_fingerprint(os.getpid()),
        }, ensure_ascii=False))
    return True


def unlink(lock: Path) -> None:
    """删掉锁文件；删不掉（别人刚接管 / 正被占用）静默跳过。"""
    try:
        Path(lock).unlink()
    except OSError:
        pass
