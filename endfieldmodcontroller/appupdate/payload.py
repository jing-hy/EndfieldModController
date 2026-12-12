# SPDX-License-Identifier: AGPL-3.0-only
"""载荷本体的事实：指纹、像不像可执行文件、zip 里把 exe 解出来。

**没有一句"要不要装"** —— 那在 usecases/appupdate/。这里只回答"这东西是什么"。
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any


def sha256(path: Any) -> str:
    """文件指纹 —— 复用 fastnet 里那份实现，不再维护第二份。"""
    from .. import fastnet

    return fastnet.sha256_file(Path(path))


def looks_like_exe(path: Any) -> bool:
    """没有 digest 可用时的最低限度检查：必须是带 PE 头的 Windows 可执行文件。"""
    try:
        with open(Path(path), "rb") as handle:
            return handle.read(2) == b"MZ"
    except OSError:
        return False


def exe_members(names: list[str]) -> list[str]:
    """zip 里能当主程序用的成员（按名字长度升序：优先最外层那个）。"""
    picked = [name for name in names if str(name).lower().endswith(".exe")]
    return sorted(picked, key=lambda name: len(name))


def extract_exe(archive_path: Any) -> Path | None:
    """从 zip 载荷里解出主程序，落到 zip 旁边，返回解出来的路径；包里没有 exe 返回 None。

    与拆包前一致：解不开就让 zipfile.BadZipFile / OSError 冒出去，
    由用例层折成一句人话（这里不做"要不要继续"的决定）。
    """
    archive = Path(archive_path)
    with zipfile.ZipFile(archive) as handle:
        members = exe_members(handle.namelist())
        if not members:
            return None
        member = members[0]
        extracted = archive.with_name(Path(member).name)
        extracted.write_bytes(handle.read(member))
        return extracted
