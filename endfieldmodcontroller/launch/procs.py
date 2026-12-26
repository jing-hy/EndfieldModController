# SPDX-License-Identifier: AGPL-3.0-only
"""进程层：探测、查杀、多开判定。只有这一层允许碰 taskkill / WMI。"""
from __future__ import annotations
import os
import subprocess
import time
from pathlib import Path
from typing import Any

from .. import reshade_integration
from ..config import AppConfig
from ..messages import msg

from . import errors as _errors
from . import state as _state
from . import spawn as _spawn

def _running_process_names(names: list[str]) -> list[str]:
    if os.name != "nt":
        return []
    try:
        import ctypes
        from ctypes import wintypes

        class _PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD),
                ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", wintypes.LONG),
                ("dwFlags", wintypes.DWORD),
                ("szExeFile", wintypes.WCHAR * 260),
            ]

        kernel32 = ctypes.windll.kernel32
        snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
        if snap and snap != wintypes.HANDLE(-1).value:
            try:
                entry = _PROCESSENTRY32W()
                entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
                found: set[str] = set()
                ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
                while ok:
                    if entry.szExeFile:
                        found.add(entry.szExeFile.lower())
                    ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
                return [name for name in names if name.lower() in found]
            finally:
                kernel32.CloseHandle(snap)
    except Exception:
        pass
    try:
        result = subprocess.run(
            ["tasklist", "/NH"],
            capture_output=True,
            text=True,
            # OEM 代码页（中文系统是 GBK）：写死 utf-8 会把带中文的映像名读成乱码
            encoding="oem",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=10,
        )
    except Exception:
        return []
    running: list[str] = []
    lower_names = {name.lower(): name for name in names}
    for line in result.stdout.splitlines():
        stripped = line.strip().strip('"').lower()
        for low, original in lower_names.items():
            if stripped.startswith(low):
                running.append(original)
                break
    return running


def _taskkill_image(name: str, *, timeout: float = 15) -> None:
    """按映像名硬杀一个进程（`taskkill /F`）。失败静默 —— 调用方自己复核结果。

    单独抽出来是为了**能被测试打桩**：单测里绝不许真的 `taskkill` 用户正在跑的程序。
    """
    try:
        subprocess.run(
            ["taskkill", "/F", "/IM", name],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=timeout,
        )
    except Exception:  # noqa: BLE001
        pass


GRYPHLINK_LAUNCHER_IMAGE = "Games.exe"


def _kill_process_ids(pids: list[int], *, timeout: float = 15) -> list[int]:
    """按 PID 硬结束进程（`taskkill /F /PID`），返回**确实结束掉**的那些。

    为什么按 PID 而不是按映像名（与 `_taskkill_image` 并存）：这里的目标是「刚刚由
    Restart Manager 查出来的持锁进程」（2026-11-29 用户要求「加个进程追踪，提示要关掉
    哪个」）。按 PID 精确，同名多实例时不会连带杀掉用户另外开着的那份。
    """
    killed: list[int] = []
    for pid in pids:
        try:
            result = subprocess.run(
                ["taskkill", "/F", "/PID", str(pid)],
                capture_output=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                timeout=timeout,
            )
        except Exception:  # noqa: BLE001 —— 结束不掉就如实不报成功
            continue
        if result.returncode == 0:
            killed.append(int(pid))
    return killed


def _stop_gryphlink_launcher(config: AppConfig) -> None:
    """拉起 XXMI 之前先收掉**官方启动器**（`Games.exe`）。

    ⚠️ 2026-11-28 用户实测的启动失败（XXMI Launcher Log.txt 原文）：
        `Failed to stop already running GRYPHLINK launcher process Games.exe`
    —— XXMI 在 `efmi_package.override_launch_context` 里会**自己先停它**
    （psutil terminate + 等 5 秒），停不掉就直接抛异常、弹「EFMI 加载失败」。
    它停不掉、我们（提权进程）能停，所以提前在这里收掉，别让用户对着报错框干瞪眼。

    只收 `Games.exe` 这一个映像：游戏本体 `Endfield.exe` 有单独的净化逻辑，不在这里碰。
    """
    running = _running_process_names([GRYPHLINK_LAUNCHER_IMAGE])
    if not running:
        return
    _state._append_log(
        config,
        f"官方启动器仍在运行（{GRYPHLINK_LAUNCHER_IMAGE}）—— XXMI 接管启动前必须先关掉它，现在结束它",
    )
    for name in running:
        _taskkill_image(name)
    time.sleep(0.5)
    still = _running_process_names([GRYPHLINK_LAUNCHER_IMAGE])
    if still:
        raise _errors.LaunchError(msg("launch.official_launcher_still_running"))
    _state._append_log(config, "已关闭官方启动器，继续启动流程")


def _restore_blocker_images(config: AppConfig) -> list[str]:
    """还原前要收掉的映像名：固定名单 + 游戏目录里除游戏本体之外的 exe。

    2026-11-29 第二次现场（用户：「我把托盘的都关了」还是失败）：真正持锁的是
    **游戏目录自带的 `PlatformProcess.exe`**（官方平台的常驻进程，随游戏一起分发），
    它把同目录的 `d3dcompiler_47.dll`、`plugin/*.dll` 映射进自己的进程 —— 映射中的
    dll 既不能改名也不能删（WinError 5），日志文件则是 WinError 32。它**不在托盘里**，
    名字也不在原来的硬编码名单中，所以「还原游戏本体」每次都失败。

    与其继续往名单里追加名字，不如按"游戏目录里的可执行文件"取：除 `Endfield.exe`
    （游戏本体；它在运行时由调用方直接拒绝还原）之外的都算占用嫌疑。
    """
    names = ["Games.exe", "GameSDK.exe", "XXMI Launcher.exe", "XXMI Launcher"]
    try:
        game_dir = reshade_integration.detect_game_dir(config, prefer_actual=True)
    except Exception:  # noqa: BLE001 —— 定位失败就只用固定名单，不阻塞还原
        game_dir = None
    if game_dir is not None:
        try:
            for item in game_dir.glob("*.exe"):
                if item.name.lower() == "endfield.exe":
                    continue
                if item.name not in names:
                    names.append(item.name)
        except OSError:
            pass
    return names


def _stop_file_blockers_for_restore(config: AppConfig) -> list[str]:
    """还原/净化游戏目录前，收掉会**锁住游戏目录 dll** 的后台进程。

    2026-11-29 用户实测：「现在还原游戏本体一直报错，但我游戏都没开」。现场：
    `d3dcompiler_47.dll` / `vulkan-1.dll` / `plugin/poser.dll` 的移动全部
    `[WinError 5] 拒绝访问`、日志文件 `[WinError 32] 另一个程序正在使用` —— 而
    `Endfield.exe` 根本没在跑。根因是**官方启动器与它的 SDK 组件**（`Games.exe` /
    `GameSDK.exe`）还在后台：它们把游戏目录的 proxy / 插件 dll 映射进了自己的进程，
    映射中的文件既不能改名也不能删除。

    所以还原前主动把它们收掉（和「一键启动前关官方启动器」是同一套动作）。
    **绝不碰 `Endfield.exe`** —— 游戏在跑时由调用方直接拒绝还原。
    返回被结束的映像名列表（给日志与界面显示）。
    """
    names = _restore_blocker_images(config)
    running = _running_process_names(names)
    if not running:
        return []
    _state._append_log(config, f"还原游戏目录前先结束占用文件的进程: {', '.join(running)}")
    for name in running:
        _taskkill_image(name)
    time.sleep(0.5)
    still = _running_process_names(names)
    if still:
        _state._append_log(
            config,
            f"WARN 仍有进程没结束: {', '.join(still)}（它们会继续锁着游戏目录的文件，还原可能失败）",
        )
    return running


def _stop_locked_files_processes(config: AppConfig, *, include_game: bool = False) -> list[str]:
    """Kill stale loader/game processes before touching runtime files.

    Windows keeps loaded DLLs/EXEs locked, so replacing runtime/migoto files or
    deleting the old Mods staging while a previous loader/game is still running
    raises WinError 32.  Try non-elevated taskkill first; if the processes are
    elevated, request a single elevated cleanup and wait for it to finish.
    """
    names = [
        "migoto_loader2.exe",
        "migoto_loader.exe",
        "loader.exe",
        "loader_new.exe",
        "3dmloader.exe",
        "3DMigoto Loader.exe",
        "3DMigotoLoader.exe",
    ]
    # 2026-10-01 修（④）：`Endfield.exe` 默认**不再**放进这张清理表 ——
    # 原先"打开官方 XXMI"和"3DMigoto 启动"两条路径都会无条件 `taskkill /F`
    # 掉正在运行的终末地（无确认、无提示，未保存的进度可能丢）。
    # 只有显式要求"腾出被占用的文件"时才把游戏一起收掉。
    if include_game:
        names.append("Endfield.exe")
    running = _running_process_names(names)
    if not running:
        return []
    _state._append_log(config, f"检测到残留进程，先结束: {', '.join(running)}")
    # Best effort without UAC.
    for name in running:
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", name],
                capture_output=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                timeout=10,
            )
        except Exception:
            pass
    time.sleep(0.5)
    running = _running_process_names(names)
    if not running:
        return []

    runtime = config.runtime_path
    runtime.mkdir(parents=True, exist_ok=True)
    script = runtime / "stop_migoto_processes.cmd"
    marker = runtime / "stop_migoto_processes.done"
    try:
        if marker.exists():
            marker.unlink()
    except OSError:
        pass
    lines = [
        "@echo off",
        "taskkill /F /IM migoto_loader2.exe >nul 2>&1",
        "taskkill /F /IM migoto_loader.exe >nul 2>&1",
        "taskkill /F /IM loader.exe >nul 2>&1",
        "taskkill /F /IM loader_new.exe >nul 2>&1",
        "taskkill /F /IM 3dmloader.exe >nul 2>&1",
        'taskkill /F /IM "3DMigoto Loader.exe" >nul 2>&1',
        "taskkill /F /IM 3DMigotoLoader.exe >nul 2>&1",
    ]
    if include_game:
        lines.append("taskkill /F /IM Endfield.exe >nul 2>&1")
    lines.append(f'> "{marker}" echo done')
    script.write_text(chr(10).join(lines) + chr(10), encoding="utf-8", newline=chr(10))
    _spawn._spawn_elevated(config, str(script), str(script.parent), show_window=0)

    deadline = time.monotonic() + 60.0
    while time.monotonic() < deadline:
        if marker.is_file():
            break
        if not _running_process_names(names):
            break
        time.sleep(0.5)
    running = _running_process_names(names)
    try:
        if marker.exists():
            marker.unlink()
    except OSError:
        pass
    if running:
        raise _errors.LaunchError(msg("launch.stale_process_holding_runtime"))
    return running


def _snapshot_process_pids(image_names: set[str]) -> set[int] | None:
    """Windows 下用 CreateToolhelp32Snapshot 一次枚举匹配多个映像名（零子进程）。

    返回 None 表示当前平台不支持或快照调用失败，需要回退 tasklist。
    """
    if os.name != "nt" or not image_names:
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class _PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD),
                ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", wintypes.LONG),
                ("dwFlags", wintypes.DWORD),
                ("szExeFile", wintypes.WCHAR * 260),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
        kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        kernel32.Process32FirstW.restype = wintypes.BOOL
        kernel32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PROCESSENTRY32W)]
        kernel32.Process32NextW.restype = wintypes.BOOL
        kernel32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PROCESSENTRY32W)]
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]

        snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
        invalid = ctypes.c_void_p(-1).value
        if not snap or snap == invalid:
            return None
        pids: set[int] = set()
        try:
            entry = _PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
            ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
            while ok:
                exe = entry.szExeFile
                if exe and exe.lower() in image_names:
                    pids.add(int(entry.th32ProcessID))
                ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
            return pids
        finally:
            kernel32.CloseHandle(ctypes.c_void_p(snap))
    except Exception:
        return None


def _images_pids(image_names) -> set[int]:
    """一次快照查询多个映像名对应的运行中 PID 集合（零子进程优先）。"""
    wanted = {str(name).lower() for name in image_names if str(name).strip()}
    if not wanted:
        return set()
    fast = _snapshot_process_pids(wanted)
    if fast is not None:
        return fast
    pids: set[int] = set()
    for name in wanted:
        pids |= _image_pids_tasklist(name)
    return pids


def _image_pids_tasklist(image_name: str) -> set[int]:
    """回退方案：用 tasklist 查询单个映像名的 PID 集合。"""
    pids: set[int] = set()
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {image_name}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=10,
            # 「没有运行的任务」那句在中文系统上是 GBK ⇒ 不显式指定就按本地编码解
            encoding="oem", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        return pids
    for line in (result.stdout or "").splitlines():
        parts = [cell.strip('"') for cell in line.split('","')]
        if len(parts) >= 2 and parts[0].lower() == image_name.lower():
            try:
                pids.add(int(parts[1]))
            except ValueError:
                continue
    return pids


def _image_pids(image_name: str) -> set[int]:
    """当前正在运行的某映像名的 PID 集合。

    用于"只收掉自己拉起的那一个进程"：`taskkill /IM <名>` 会连带杀掉用户
    自己刚打开的实例（2026-10-01 修 ⑨）。
    优先使用 Windows 进程快照（零子进程，约 1~2 ms），失败再回退 tasklist。
    """
    if not image_name:
        return set()
    fast = _snapshot_process_pids({str(image_name).lower()})
    if fast is not None:
        return fast
    return _image_pids_tasklist(image_name)


def xxmi_process_running(config: AppConfig) -> bool:
    """XXMI Launcher 进程当前在不在跑（用 exe 的映像名判断）。"""
    path = config.xxmi_launcher_path
    if path is None:
        return False
    return bool(_running_process_names([Path(str(path)).name]))


GAME_PROCESS_NAMES = ("Endfield.exe",)


def running_game_processes() -> list[str]:
    """当前正在运行的终末地进程。"""
    return _running_process_names(GAME_PROCESS_NAMES)


def check_game_multi_instance(config: AppConfig) -> dict[str, Any]:
    """防多开：终末地已经在跑时给出明确结论（不抛异常，交给调用方决定要不要拦）。

    为什么要拦：两个游戏实例同时被注入，ReShade/Mod 会互相抢 D3D 设备与 Mods 目录，
    表现为随机崩溃或"Mod 莫名其妙不生效"，而且崩溃日志会互相污染，没法排查。
    """
    running = running_game_processes()
    prevent = bool(getattr(config, "prevent_game_multi_instance", True))
    return {
        "running": bool(running),
        "processes": running,
        "prevent": prevent,
        "blocked": bool(running) and prevent,
        "message": (
            msg("launch.multi_instance_blocked", processes=", ".join(running))
            if running else msg("launch.multi_instance_none")
        ),
    }
