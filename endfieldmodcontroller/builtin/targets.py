# SPDX-License-Identifier: AGPL-3.0-only
"""目标根的**动手侧**：XXMI 安装根在哪、这个目录像不像一棵 XXMI 树。

"更新该打到他指定的那份还是内置副本"这条**判断**不在本文件（见
`usecases/builtin/catalog.py` 的 `xxmi_target_root`）；这里只回答"文件在哪"。
"""
from __future__ import annotations

from pathlib import Path


def find_xxmi_exe(root: Path) -> Path | None:
    """`root` 下的 `XXMI Launcher.exe`（先看两个标准位置，再 rglob 兜底）。"""
    root = Path(root)
    candidates = [
        root / "Resources" / "Bin" / "XXMI Launcher.exe",
        root / "XXMI Launcher.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    for candidate in root.rglob("XXMI Launcher.exe"):
        if candidate.is_file():
            return candidate
    return None


def looks_like_xxmi_root(path: Path) -> bool:
    """这个目录是不是一棵 XXMI 根（有 `Resources\\` 或 `XXMI Launcher Config.json`）。

    逐级上溯找"像 XXMI 根"的那一层时用；`OSError`（没权限 / 路径太长）按"不像"处理，
    不让探测本身变成故障。
    """
    try:
        path = Path(path)
        return (path / "Resources").is_dir() or (path / "XXMI Launcher Config.json").is_file()
    except OSError:
        return False
