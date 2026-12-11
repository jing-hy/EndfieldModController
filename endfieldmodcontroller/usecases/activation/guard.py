# SPDX-License-Identifier: AGPL-3.0-only
"""「不要动用户的 Mod 库」安全闸：staging 与库重叠就**一个文件都不动**。

用户 2026-10-01 定的硬规则：「任何情况（除用户手动点击移出库外）都不要动用户的 mod 库
（包括换位置）」。这里只负责"拦"，动手的是 `cleanup` / `stage`。
"""
from __future__ import annotations

from pathlib import Path
from typing import NoReturn

from .ports import Ports


class LibraryGuardError(RuntimeError):
    """staging 与用户的 **Mod 库** 重叠时抛这个 —— 拒绝执行，宁可什么都不做。

    用户 2026-10-01 硬规则：「任何情况（除用户手动点击移出库外）都不要动用户的 mod 库
    （包括换位置）」。清理 staging 是无条件 `rmtree`，一旦 staging 就是库（或包含库），
    那就是把用户的 Mod 全删掉。调用方（`api.prepare` 等）应当把它转成一句可读的界面提示。
    """


def library_conflict(ports: Ports, library_root: Path | None, staging_root: Path | None) -> str:
    """重叠原因（`""` = 安全）。判据是 fsutil 的，经端口取用。"""
    return ports.safety.library_conflict(library_root, staging_root)


def refuse_staging(conflict: str, library_root: Path) -> NoReturn:
    """staging 前置闸：重叠就**直接拒绝执行**，一个文件都不动，并说清怎么改配置。"""
    raise LibraryGuardError(
        f"拒绝 staging：{conflict}。这会动到你的 Mod 库，已中止（库内文件一个都没动）。\n"
        f"请到设置页把「Staging Mods 目录」改成**不在 Mod 库里、也不包含 Mod 库**的位置"
        f"（默认的内置 XXMI 就是安全的：runtime\\builtin\\XXMI\\EFMI\\Mods），"
        f"Mod 库（{library_root}）保持原样。"
    )


def refuse_clearing(conflict: str) -> NoReturn:
    """空选择分支的前置闸：那个分支会清空 staging 下**所有**目录，同样必须拦。"""
    raise LibraryGuardError(
        f"拒绝清空 staging：{conflict}。这会动到你的 Mod 库，已中止（库内文件一个都没动）。"
    )
