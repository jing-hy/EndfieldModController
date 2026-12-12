# SPDX-License-Identifier: AGPL-3.0-only
"""找外部解压器：7z（项目内优先 / PATH 兜底）或 Windows 自带的 bsdtar。

两步都是"这台机器上有什么"的事实查询，不含"要不要装 / 装哪一份"的判断。
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def find_7z() -> str | None:
    """找 7z。**优先项目内 `tools/7zip`**，PATH 命中只作兜底。

    2026-10-01 修（⑩）：PATH 上的同名 exe 可以被替换/劫持，而它解压的正是刚下载
    的不可信包 —— 等于把"任意代码执行"交给 PATH。项目内那份是我们自己分发的，
    所以优先使用；只有确实找不到时才退回 PATH（并保持功能可用）。
    """
    from ..config import PROJECT_ROOT

    bundled = [
        PROJECT_ROOT / "tools" / "7zip" / "7z.exe",
        PROJECT_ROOT / "tools" / "7zip" / "7za.exe",
        Path(__file__).resolve().parents[2] / "tools" / "7zip" / "7z.exe",
    ]
    for candidate in bundled:
        if candidate.is_file():
            return str(candidate)
    for name in ("7z", "7za", "7zr"):
        found = shutil.which(name)
        if found:
            return found
    return None


def system_tar() -> str | None:
    """Windows 自带的 bsdtar（`%SystemRoot%\\System32\\tar.exe`，libarchive 实现）。

    **只认 System32 这一个位置，不走 PATH**：Git for Windows / msys 也带 tar，但那是
    GNU tar —— 它只认 tar/tgz，读 7z、rar 会直接报错，用它等于功能不可用。
    libarchive 的 bsdtar 则能读 7z 与 rar（rar4/rar5），是"用户机器上没装 7-Zip 时"
    最可靠的兜底（Windows 10 1803+ 都自带）。
    """
    if os.name != "nt":
        return None
    root = os.environ.get("SystemRoot") or r"C:\Windows"
    candidate = Path(root) / "System32" / "tar.exe"
    return str(candidate) if candidate.is_file() else None


def find_archive_tool() -> tuple[str, str] | None:
    """找一个**能解 7z / rar** 的外部解压器，返回 ``(kind, exe)`` 或 ``None``。

    kind 取 ``"7z"``（7-Zip：格式支持最全、项目内优先）或 ``"tar"``（bsdtar 兜底）。
    用户 2026-10-01 要求「需要增加支持拖入 7z」「rar 也要」—— 解压链就是这里。
    """
    seven = find_7z()
    if seven:
        return ("7z", seven)
    tar = system_tar()
    if tar:
        return ("tar", tar)
    return None
