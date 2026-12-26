# SPDX-License-Identifier: AGPL-3.0-only
"""这台机器与进程的事实：是否打包运行、exe 在哪、怎么把脚本宿主拉起来。

为什么单独一个文件：这些是**唯一**必须问操作系统的事情（sys.frozen / os.environ /
subprocess），用例层通过端口取用，自己一句 OS 都不碰。
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

#: 拉起脚本宿主的解释器（VBS 走 WSH，全程隐藏、没有 cmd 黑窗）。
SCRIPT_HOST = "wscript.exe"


def is_frozen() -> bool:
    """是不是打包成 exe 在跑（源码运行时不支持自动替换）。"""
    return bool(getattr(sys, "frozen", False))


def executable_path() -> Path | None:
    """当前对外主程序 exe 的绝对路径；源码运行时返回 None。

    Tauri 单 exe 形态下，Python 后端被释放到 `%LOCALAPPDATA%` 缓存目录运行，
    此时必须优先采用父壳注入的 `EMC_SHELL_EXE`，避免自更新误替换缓存子程序。
    """
    shell_exe = os.environ.get("EMC_SHELL_EXE", "").strip()
    if shell_exe:
        candidate = Path(shell_exe)
        if candidate.is_file() and candidate.suffix.lower() == ".exe":
            return candidate.resolve()
    if is_frozen():
        return Path(sys.executable).resolve()
    return None


def clean_env() -> dict[str, str]:
    """环境变量**去掉 PyInstaller onefile 的 _MEIPASS2 / _PYI_***。

    2026-10-01 读 bootloader 源码确认：本进程是 onefile 的"子进程"，环境里带着
    _MEIPASS2 / _PYI_*；它们会被 wscript 继承、再传给新 exe —— 而 PyInstaller
    只在"application home dir 是继承来的"（即看到 _MEIPASS2）时才去校验
    "originating onefile parent PID"，且该校验在**提权运行**时强制启用（我们的 exe
    带 --uac-admin）。于是新 exe 把自己当成子进程、去找一个早已退出的父 PID，弹出
    Security validation failure: invalid originating onefile parent process (PID not found)!
    清掉后新 exe 以"父 bootloader"身份干净启动，不进这段校验。
    """
    return {key: value for key, value in os.environ.items()
            if not key.upper().startswith(("_MEI", "_PYI"))}


def spawn_script(script: Any, args: list[str], *,
                 log: Callable[[str], None] | None = None) -> Any:
    """用 wscript 隐藏执行一个 .vbs（不出现 cmd 黑窗；路径走参数，中文路径同样可用）。"""
    del log
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.Popen(
        [SCRIPT_HOST, "//nologo", str(script), *[str(item) for item in args]],
        creationflags=creationflags,
        close_fds=True,
        env=clean_env(),
    )
