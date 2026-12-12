# SPDX-License-Identifier: AGPL-3.0-only
"""拉起子进程与提权（UAC），以及传给子进程的最小环境白名单。"""
from __future__ import annotations
import os
import subprocess
from pathlib import Path

from ..config import AppConfig
from ..messages import msg

from . import errors as _errors
from . import state as _state

_ENV_KEEP = {
    "PATH", "SystemRoot", "SystemDrive", "windir", "ComSpec", "PATHEXT",
    "TEMP", "TMP", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "ProgramData",
    "ProgramFiles", "ProgramFiles(x86)", "CommonProgramFiles", "CommonProgramFiles(x86)",
    "CommonProgramW6432", "ProgramW6432", "PUBLIC", "ALLUSERSPROFILE",
    "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER",
    "PROCESSOR_LEVEL", "PROCESSOR_REVISION", "OS", "COMPUTERNAME",
    "USERNAME", "USERDOMAIN", "USERDOMAIN_ROAMINGPROFILE",
    "HOMEDRIVE", "HOMEPATH", "LOGONSERVER", "SESSIONNAME",
}


_ENV_PATH_BLOCK = (
    "windowsapps", "powershell", "\\python", "python3", "scoop", "\\git",
    "nodejs", "vmware", "\\java", "dotnet", "sql server", "msys", "cygwin",
)


_ENV_KEEP_LOWER = {k.lower() for k in _ENV_KEEP}


def _spawn_command(config: AppConfig, command: list[str], cwd: str, env: dict[str, str], show_window: int = 1):
    """Start a command, requesting UAC when WinError 740 occurs.

    **不要给 GUI 启动器（XXMI / 官方启动器）加 CREATE_NO_WINDOW**：
    它们随后会用 CreateProcess 拉起游戏，而"无控制台"的父进程会让游戏继承
    异常的标准句柄（stdout/stderr 无效），Unity 游戏在这种环境下可能直接
    进不去（2026-09-27 实测：同一份 XXMI2，双击能进、被本函数加了这个标志
    启动就崩）。只在启动纯控制台工具时才隐藏窗口。
    """
    creationflags = 0
    try:
        name = Path(command[0]).name.lower()
    except Exception:  # noqa: BLE001
        name = ""
    console_tools = ("taskkill", "where", "cmd.exe", "7z.exe", "7za.exe", "tar.exe")
    if os.name == "nt" and name in console_tools:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        return subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            creationflags=creationflags,
        )
    except OSError as exc:
        if os.name == "nt" and getattr(exc, "winerror", None) == 740:
            # 不要在这里自动 runas 提权：UAC 提升后的进程工作目录常被重置为
            # C:\Windows\System32（ShellExecuteW 的 lpDirectory 经常不生效），
            # 而 XXMI 按自身工作目录找资源，cwd 一错游戏就进不去。
            # 正确做法是让用户「以管理员身份」启动本控制器，这样 XXMI 由普通
            # CreateProcess 启动，cwd 正确。
            raise _errors.LaunchError(
                msg("launch.xxmi_needs_admin", hint=_state.elevated_start_hint())
            ) from exc
        raise


def _elevated_target_is_trusted(config: AppConfig, exe: Path) -> str:
    """提权执行前的白名单校验：返回空串 = 放行，否则返回拒绝原因（2026-10-04 修的 U1）。

    **为什么必须有**：`_spawn_elevated()` 会以**管理员身份**把它拿到的路径执行起来
    （`ShellExecuteW("runas", …)`），而那个路径来自 `config.xxmi_launcher_path`
    —— 用户手填、或我们自动下载解压出来的。触发它的也不只是「点按钮启动 XXMI」：
    `repair_integrity` → `bootstrap_xxmi_config` 这条**常规修复路径**同样会走这里。
    只要那个路径被换成别的东西，就等于**以管理员执行任意程序**。

    允许的两类（覆盖所有正常用法）：
      ① 内置 runtime 里的 XXMI（我们自己下载解压、随包分发的那份）；
      ② 恰好等于 `config.xxmi_launcher_path` 的路径（用户显式选择的安装位置）。
    其它一律拒绝并说清原因 —— 我们要的是"提权只针对用户自己选定的那个启动器"。
    """
    from .. import fsutil

    if not exe.is_file():
        return msg("launch.elevated_target_missing", exe=exe)
    if exe.suffix.lower() != ".exe":
        return msg("launch.elevated_only_exe", name=exe.name)
    try:
        if fsutil.is_within(config.builtin_runtime_path, exe):
            return ""
    except Exception:  # noqa: BLE001
        pass
    configured = config.xxmi_launcher_path
    try:
        if configured is not None and Path(configured).resolve() == exe.resolve():
            return ""
    except OSError:
        pass
    return msg("launch.elevated_untrusted_path", exe=exe, configured=configured)


def _spawn_elevated(config: AppConfig, exe: str, cwd: str, show_window: int = 0) -> None:
    """Run an executable elevated without a console window via ShellExecuteW.

    ⚠️ 执行前先过 `_elevated_target_is_trusted()` 的白名单（见那边的说明）。
    """
    if os.name != "nt":
        subprocess.Popen([exe], cwd=cwd)
        return
    target = Path(str(exe))
    # 我们自己生成的辅助脚本（固定名字、固定内容，见各自的生成处）天然落在白名单外
    # —— 尤其是 `_run_loader.cmd`，它在**loader 目录**里（可能是外部 XXMI 的位置）。
    # 所以按**文件名**放行，而不是按目录。
    _OUR_SCRIPTS = {"stop_migoto_processes.cmd", "restore_global_reshade.cmd", "_run_loader.cmd"}
    is_our_script = target.suffix.lower() in {".cmd", ".bat"} and target.name in _OUR_SCRIPTS
    if not is_our_script:
        reason = _elevated_target_is_trusted(config, target)
        if reason:
            _state._append_log(config, f"拒绝以管理员身份启动：{reason}")
            raise _errors.LaunchError(msg("launch.elevated_refused", reason=reason))
    import ctypes
    _state._append_log(config, f"正在以管理员权限启动: {exe}")
    result = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, None, cwd, show_window)
    if result <= 32:
        raise _errors.LaunchError(msg("launch.elevate_request_failed", result=result))
