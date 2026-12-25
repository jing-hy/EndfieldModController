# SPDX-License-Identifier: AGPL-3.0-only
"""ini 原语：**清洗 staging 副本里的 ini 控制流**、读目录里声明的 namespace、热键改写落盘。

界线：*改哪些文件、要不要锁键、锁成哪个键* 都是判断，在 `usecases/activation/`；
本文件只把那些决定落到 ini 文本上。

⚠️ 热键改写本身是**库域**的能力（`usecases/library/hotkeys.py`：判据是"哪个键没人按"、
"备份只在第一次写"），所以这里只做落盘转发，不复制一份判据。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .. import core as _core
from ..mods.files import iter_ini_files
from ..mods.ini_health import sanitize_ini_control_flow


def sanitize_copies(root: Path) -> None:
    """把 `root` 下所有 ini 的控制流清洗一遍（**只改副本，不动库里的原件**）。"""
    for ini_path in iter_ini_files(Path(root)):
        sanitize_ini_control_flow(ini_path)


def read_namespaces(path: Path) -> set[str]:
    """目录里所有 ini 声明的 namespace（用于跨目录改名识别同一个 Mod）。

    只读 `namespace` 开头的行：3DMigoto 的 ini 里它就是"这个 Mod 是谁"的身份。
    读不到的文件跳过 —— 少一条特征只会让比对更保守，不会误判成同一个 Mod。
    """
    sig: set[str] = set()
    inis: list[str] = []
    try:
        stack = [str(path)]
        while stack:
            current = stack.pop()
            try:
                with os.scandir(current) as entries:
                    for entry in entries:
                        try:
                            if entry.is_dir(follow_symlinks=False):
                                stack.append(entry.path)
                            elif entry.is_file(follow_symlinks=False) and entry.name.lower().endswith(".ini"):
                                inis.append(entry.path)
                        except OSError:
                            continue
            except OSError:
                continue
    except OSError:
        return sig
    for ini in inis:
        try:
            with open(ini, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    stripped = line.strip()
                    if stripped.startswith("namespace"):
                        sig.add(stripped.replace(" ", "").lower())
        except OSError:
            continue
    return sig


def lock_hotkeys(mod_dir: Path, backup_root: Path | None, mod_id: str) -> list[Any]:
    """按库域的判据改写这个 Mod 的 `[Key*]` 行，并把原始配置备份一次。

    ⚠️ 备份**只在第一次写**：第二次运行时 original 已经是上一次 patch 过的内容，
    无条件覆盖会把"真正的原始热键配置"冲掉，之后再也回不去（2026-10-01 修）。
    """
    return _core.patch_mod_hotkeys(Path(mod_dir), backup_root, mod_id)
