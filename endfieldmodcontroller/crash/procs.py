# SPDX-License-Identifier: AGPL-3.0-only
"""查游戏进程：tasklist 解析出 Endfield.exe 的 pid。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import subprocess


from . import constants as _constants



def _process_ids(name: str = _constants.GAME_PROCESS) -> list[int]:
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {name}", "/FO", "CSV", "/NH"],
            # 按 OEM 代码页解（中文系统上 tasklist 的提示是 GBK；写死 utf-8 会变成乱码）
            capture_output=True, text=True, encoding="oem", errors="replace", timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
    except Exception:  # noqa: BLE001
        return []
    pids: list[int] = []
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[0].lower() == name.lower():
            try:
                pids.append(int(parts[1]))
            except ValueError:
                pass
    return pids
