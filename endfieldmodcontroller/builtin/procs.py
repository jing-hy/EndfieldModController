# SPDX-License-Identifier: AGPL-3.0-only
"""进程探测的**动手侧**：XXMI Launcher 现在是不是开着。"""
from __future__ import annotations

import os
import subprocess


def launcher_running() -> bool:
    """XXMI Launcher 现在是不是开着。

    覆盖它自己的文件（尤其 `Resources\\Bin\\*`）会失败或被系统锁住，所以更新前先问一句 ——
    宁可让用户关掉它再更新，也不要留一个"半新半旧的 XXMI"。
    """
    if os.name != "nt":
        return False
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq XXMI Launcher.exe", "/FO", "CSV", "/NH"],
            # OEM 代码页（中文系统上是 GBK）：写死 utf-8 会把 "XXMI Launcher.exe" 那行读出乱码
            capture_output=True, text=True, encoding="oem", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return "XXMI Launcher.exe" in (result.stdout or "")
