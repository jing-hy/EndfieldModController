# SPDX-License-Identifier: AGPL-3.0-only
"""诊断包的**归档动作**（接口层）：开 zip、把文件安全写进去、同名不互相覆盖。

⚠️ 截断策略也在这里（"超限只收尾部并注明"是**动手**方式）；**放什么进包**在用例层。
"""
from __future__ import annotations

import zipfile
from pathlib import Path

from .constants import ZIP_ITEM_MAX_BYTES


def open_archive(path: Path) -> zipfile.ZipFile:
    """以写模式打开诊断包（`with` 用）。"""
    return zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED)


def safe_write(archive: zipfile.ZipFile, path: Path, arcname: str,
               *, max_bytes: int = ZIP_ITEM_MAX_BYTES) -> bool:
    """把一个文件写进诊断包；**超大时只收尾部 `max_bytes`，并在包内注明被截断**。

    ⚠️ 原来超限就 `return`（**静默丢弃**）：`log_event` 把同一行同时写进 daily/session/launch
    三个日志且**没有轮转**，跑久了很容易超过 8 MB ⇒ 用户交上来的包里**最关键的日志整份缺失**，
    而包内没有任何提示（排查的人只会以为"日志是空的"）。
    现在改成尾部截断 + 带一行 `（已截断，仅保留最后 N MB）` 的说明——"一次抓齐"的前提是
    拿到的数据本身要能看出它被裁过。
    """
    try:
        if not Path(path).is_file():
            return False
        total = Path(path).stat().st_size
        if total <= max_bytes:
            archive.write(str(path), arcname)
            return True
        with open(path, "rb") as handle:
            handle.seek(total - max_bytes)
            tail = handle.read(max_bytes)
        header = (f"[诊断包提示] 原文件 {total:,} 字节，超过单文件上限 {max_bytes:,} 字节，"
                  f"这里只保留**尾部** {max_bytes:,} 字节（崩溃现场通常在末尾）。\n").encode("utf-8")
        archive.writestr(arcname, header + tail)
        archive.writestr(arcname + ".truncated.txt",
                         f"{path}: 原 {total} 字节，已截断为 {max_bytes} 字节\n")
        return True
    except (OSError, zipfile.BadZipFile):
        return False


def write_text(archive: zipfile.ZipFile, arcname: str, text: str) -> None:
    archive.writestr(arcname, text)


def read_entry(path: Path, arcname: str) -> str:
    """读回包内一个条目（测试与自检用）。"""
    with zipfile.ZipFile(path) as archive:
        return archive.read(arcname).decode("utf-8", errors="replace")


def names_of(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        return archive.namelist()
