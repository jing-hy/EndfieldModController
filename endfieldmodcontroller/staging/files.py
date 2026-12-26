# SPDX-License-Identifier: AGPL-3.0-only
"""staging 的**文件原语**：目录复制与删除、原子文本写、目录廉价指纹、时间戳。

这是"怎么动手"，不含任何判断：*要不要删这个目录、复制哪几个 Mod* 都在
`usecases/activation/`，本文件只把它们的决定落到磁盘上。
"""
from __future__ import annotations

import fnmatch
import json
import os
import shutil
import time
from pathlib import Path
from typing import Any, Iterable

from .. import fsutil

#: 只读大二进制资产后缀：同盘优先用 NTFS 硬链接（零字节拷贝、瞬时完成）；
#: .ini / .cfg / .txt / .json 等可能被改写的文本配置始终走真实复制，绝不污染 library/。
_HARDLINK_SUFFIXES = frozenset({
    ".buf", ".dds", ".ib", ".vb", ".png", ".jpg", ".jpeg", ".webp",
    ".bmp", ".tga", ".bin", ".dat", ".wav", ".ogg", ".mp3", ".flac",
})


def exists(path: Path) -> bool:
    return Path(path).exists()


def is_dir(path: Path) -> bool:
    return Path(path).is_dir()


def is_file(path: Path) -> bool:
    return Path(path).is_file()


def iter_dir(path: Path) -> list[Path]:
    """目录的直接子项（读不到返回空表 —— 调用方据此当"没有子项"处理）。"""
    try:
        return list(Path(path).iterdir())
    except OSError:
        return []


def resolve(path: Path) -> Path:
    """真实路径（用于"这条记录到底指哪"的比较）。"""
    return Path(path).resolve()


def mkdirs(path: Path) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def unlink(path: Path) -> None:
    Path(path).unlink()


def remove_tree(path: Path, *, ignore_errors: bool = False) -> None:
    """删掉整棵目录。

    `ignore_errors=False` 时**照实抛 OSError** —— 调用方要靠它区分"删干净了"与
    "文件被占用/只读"，后者会决定是就就地覆盖还是记一条警告。
    """
    shutil.rmtree(Path(path), ignore_errors=ignore_errors)


def _copy_or_link_file(src_path: str, dst_path: str) -> None:
    """只读大资产优先硬链接（同盘 O(1)），跨盘或失败自动回退真实复制。"""
    ext = os.path.splitext(src_path)[1].lower()
    if ext in _HARDLINK_SUFFIXES:
        try:
            if os.path.exists(dst_path):
                os.unlink(dst_path)
            os.link(src_path, dst_path)
            return
        except OSError:
            pass
    shutil.copy2(src_path, dst_path)


def copy_tree(src: Path, dest: Path, *, dirs_exist_ok: bool = False,
              ignore_names: Iterable[str] = ()) -> None:
    """整棵复制（混合硬链接加速）；`ignore_names` 里的文件不抄（3DMigoto 的 `d3dx*.ini` 由控制器自己写）。"""
    src_root = Path(src)
    dest_root = Path(dest)
    patterns = tuple(ignore_names)
    if dest_root.exists() and not dirs_exist_ok:
        from ..messages import msg

        raise FileExistsError(msg("staging.dest_exists", path=dest_root))
    dest_root.mkdir(parents=True, exist_ok=True)
    stack = [(str(src_root), str(dest_root))]
    while stack:
        cur_src, cur_dst = stack.pop()
        os.makedirs(cur_dst, exist_ok=True)
        with os.scandir(cur_src) as entries:
            for entry in entries:
                name = entry.name
                if patterns and any(fnmatch.fnmatch(name, pat) for pat in patterns):
                    continue
                s_path = entry.path
                d_path = os.path.join(cur_dst, name)
                if entry.is_dir(follow_symlinks=False):
                    stack.append((s_path, d_path))
                elif entry.is_file(follow_symlinks=False):
                    _copy_or_link_file(s_path, d_path)


def copy_file(src: Path, dest: Path) -> None:
    shutil.copy2(Path(src), Path(dest))


def write_text_atomic(path: Path, text: str, *, newline: str = chr(10)) -> None:
    """原子写文本（同目录临时文件 + 替换）：写一半崩掉不会留下半个文件。"""
    fsutil.write_text_atomic(Path(path), text, newline=newline)


def read_json(path: Path) -> Any | None:
    """读一份 JSON；读不到 / 不是合法 JSON 都返回 None（**不抛**）。

    "拿不准时怎么办"是判断，留给领域层：有的地方当空表、有的地方要记一条警告。
    """
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, data: Any, *, indent: int = 1) -> None:
    """原子写一份 JSON（不转义中文、换行固定 \\n；缩进按调用方给，不动别人的文件格式）。"""
    fsutil.write_text_atomic(
        Path(path),
        json.dumps(data, ensure_ascii=False, indent=indent),
        newline=chr(10),
    )


def sleep(seconds: float) -> None:
    """等一会儿再重试（给杀软/占用者一点时间松手）。"""
    time.sleep(seconds)


def dir_fingerprint(root: Path) -> str:
    """目录的**廉价指纹**：`文件数-总字节`（读不到返回空串）。

    改用 `os.scandir` 递归遍历（复用 `DirEntry.stat()`），比 `Path.rglob` + 逐项 `stat` 快数倍。
    绝不能把 mtime 算进来，只用"文件数 + 总字节"。
    """
    try:
        count = 0
        size = 0
        stack = [str(root)]
        while stack:
            current = stack.pop()
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            count += 1
                            size += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        return f"{count}-{size}"
    except OSError:
        return ""


def installed_at(path: Path) -> int:
    """「最后安装」的判据 = 目录**创建时间**（Windows 上 `st_ctime` 就是创建时间）。

    用户 2026-10-02 要求「如果外部有多个，按最后安装的优先」—— 目录 mtime 会被复制/解压
    工具带着源时间戳改写，创建时间才稳定地反映"这份是什么时候进库的"。
    用**纳秒**（`st_ctime_ns`）：同一批导入的几份可能只差几毫秒，秒级浮点分不出来。
    """
    try:
        st = Path(str(path)).stat()
    except OSError:
        return 0
    return int(getattr(st, "st_ctime_ns", 0) or getattr(st, "st_mtime_ns", 0) or 0)
