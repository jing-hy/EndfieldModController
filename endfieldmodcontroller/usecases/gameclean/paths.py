# SPDX-License-Identifier: AGPL-3.0-only
"""纯路径推导：相对路径怎么标、备份区落在哪、清单文件在哪。

**没有一句 IO**：给什么字符串/配置就得到什么路径，方便单测。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...gameclean.constants import BACKUP_DIR_NAME, MANIFEST_NAME


def normalize_relative(relative: str) -> str:
    """基线清单 / 备份清单里的相对路径统一成 `/` 分隔的小写形式（Windows 下比较用）。"""
    return str(relative or "").replace("\\", "/").strip("/").lower()


def relative_label(game_dir: Path, path: Path) -> str:
    """条目在**备份清单**里的相对路径（相对游戏目录，用 `/` 分隔）。

    ⚠️ 子目录里的条目**必须**带上目录名（`AntiCheatExpert/dxgi.dll`）：它同时是
    `_move_finding()` 写进备份区的落点、也是 `restore()` 放回时的唯一依据 ——
    丢了目录名就会把文件还原到游戏根目录去（净化前它在子目录里）。
    """
    try:
        return path.relative_to(game_dir).as_posix()
    except ValueError:
        return path.name


def backup_root(config: Any) -> Path:
    """净化备份区（`runtime\\game_backup\\`）：**在游戏目录之外**，只移动不删除。"""
    return Path(config.runtime_path) / BACKUP_DIR_NAME


def manifest_path(root: Path) -> Path:
    """某一份备份的清单。"""
    return Path(root) / MANIFEST_NAME


def files_dir(root: Path) -> Path:
    """某一份备份里**保存文件的地方**（清单里的相对路径就是这里的路径）。"""
    return Path(root) / "files"
