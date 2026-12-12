# SPDX-License-Identifier: AGPL-3.0-only
"""进程动手侧：以**分离方式**拉起乳摇自己的管理器（原样保留它自己的界面）。"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any


def spawn_detached(exe: Any) -> None:
    """拉起管理器（DETACHED_PROCESS + 新进程组：不挂在控制器上，关掉控制器也不带走它）。"""
    target = Path(exe)
    creationflags = 0
    if os.name == "nt":
        creationflags = (getattr(subprocess, "DETACHED_PROCESS", 0)
                         | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    subprocess.Popen([str(target)], cwd=str(target.parent), creationflags=creationflags)


__all__ = ["spawn_detached"]
