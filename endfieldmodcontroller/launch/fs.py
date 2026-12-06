# SPDX-License-Identifier: AGPL-3.0-only
"""磁盘原语：按内容拷贝、原子写 ini、不冲突的备份名。不依赖任何其它 launch 模块。"""
from __future__ import annotations
import hashlib
import os
import shutil
import time
from pathlib import Path

def _copy_if_changed(src: Path, dst: Path) -> bool:
    """Copy a runtime file only when content differs.

    This avoids unnecessary writes/locks when the destination is already the
    current version, which is the common case on repeated launches.
    """
    if not src.is_file():
        return False
    if dst.is_file():
        try:
            if src.stat().st_size == dst.stat().st_size:
                src_digest = hashlib.sha256(src.read_bytes()).hexdigest()
                dst_digest = hashlib.sha256(dst.read_bytes()).hexdigest()
                if src_digest == dst_digest:
                    return False
        except OSError:
            pass
    shutil.copy2(src, dst)
    return True


def _unique_backup_path(path: Path) -> Path:
    """返回一个**不会覆盖已有文件**的备份名（目标被占就加时间戳/序号）。

    2026-10-01 修：原先两处都是 `if backup.exists(): backup.unlink()` 再改名 ——
    等于每次启动都先删掉上一份备份。游戏目录里的 `.endfieldmodcontroller.disabled`
    很可能正是**游戏自带的原始 dll**（不是我们放的），一旦被删，用户就再也回不到
    原始状态了。备份只增不删。
    """
    if not path.exists():
        return path
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for index in range(1, 100):
        suffix = "" if index == 1 else f"-{index}"
        candidate = path.with_name(f"{path.name}.{stamp}{suffix}")
        if not candidate.exists():
            return candidate
    return path.with_name(f"{path.name}.{stamp}-{os.getpid()}")


def _write_ini_atomic(path: Path, text: str) -> None:
    """原子改写 ini，并在**首次**改动前留一份 `.mc.bak`。

    2026-10-01 修（用户批准的边界外项 ②③）：这些 ini 是整棵注入链的配置源
    （EFMI 的 `d3dx.ini`、游戏目录的 `ReShade.ini`），原先一律 `write_text` 直接
    覆盖 —— 写到一半被杀软拦截 / 断电 / 进程被杀，就留下半截文件（注入全废），
    而且一个备份都没有，用户回不去。现在统一"临时文件 + os.replace"，
    备份只在第一次留，不会被后续轮次覆盖冲掉。
    """
    from .. import fsutil

    path = Path(path)
    backup = path.with_name(path.name + ".mc.bak")
    if path.is_file() and not backup.is_file():
        try:
            shutil.copy2(path, backup)
        except OSError:
            pass
    fsutil.write_text_atomic(path, text, newline=chr(10))


def _copy_file_atomic(source: Path, target: Path) -> None:
    """把文件**原子地**复制到目标位置（先写同目录临时文件，再 os.replace）。

    2026-10-01 修（②）：往游戏目录放代理 DLL / `actions.tsv` 时直接 `copy2`
    覆盖，任何人在"写了一半"的那个窗口里启动游戏都会读到半截文件；
    改成原子替换后，目标要么是旧文件完整、要么是新文件完整。
    """
    from .. import fsutil

    source = Path(source)
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    fsutil.write_bytes_atomic(target, source.read_bytes())
