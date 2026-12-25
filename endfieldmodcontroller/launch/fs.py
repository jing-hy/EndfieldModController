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

    先比对 (size, mtime_ns) 快速跳过；仅在大小相同但 mtime 不同时走流式分块 SHA-256，
    避免把大 DLL（如百 MB 级运行库）整文件读进内存。
    """
    if not src.is_file():
        return False
    if dst.is_file():
        try:
            src_st = src.stat()
            dst_st = dst.stat()
            if src_st.st_size == dst_st.st_size:
                if src_st.st_mtime_ns == dst_st.st_mtime_ns:
                    return False

                def _stream_sha256(path: Path) -> str:
                    digest = hashlib.sha256()
                    with path.open("rb") as fh:
                        while True:
                            chunk = fh.read(1024 * 1024)
                            if not chunk:
                                break
                            digest.update(chunk)
                    return digest.hexdigest()

                if _stream_sha256(src) == _stream_sha256(dst):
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
    """把文件**原子地**复制到目标位置（流式分块写同目录临时文件，再 os.replace）。"""
    import tempfile

    source = Path(source)
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as out_fh, source.open("rb") as in_fh:
            while True:
                chunk = in_fh.read(1024 * 1024)
                if not chunk:
                    break
                out_fh.write(chunk)
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
