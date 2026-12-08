# SPDX-License-Identifier: AGPL-3.0-only
"""文件与清单的**原语**：读、写、复制、删、列、算指纹、取唯一目录名。

为什么住在接口层：这一层的每个函数都是"动手"，没有一句"要不要做"。
净化的判断（先备份还是先移走、这条算不算第三方）全在 `usecases/gameclean/`，
它只按端口取用这里的能力。

⚠️ **不在这里各写一份私有实现**：哈希与清单读写统一走 `fsutil`
（项目里"取一个不覆盖的名字"曾有 4 份各写各的，这里是其中一份收敛后的样子）。
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any


def sha256(path: Any) -> str:
    """这个文件的指纹；**读不到返回空串**（调用方据此判断"没比成"，不抛异常）。

    实现复用 `fsutil`，不再维护第二份。
    """
    from .. import fsutil

    try:
        return fsutil.sha256_file(Path(path))
    except OSError:
        return ""


def is_file(path: Any) -> bool:
    try:
        return Path(path).is_file()
    except OSError:
        return False


def is_dir(path: Any) -> bool:
    try:
        return Path(path).is_dir()
    except OSError:
        return False


def exists(path: Any) -> bool:
    try:
        return Path(path).exists()
    except OSError:
        return False


def stat_size(path: Any) -> int:
    return Path(path).stat().st_size


def dir_size(path: Any) -> int:
    """目录树下所有文件的字节数（只统计文件，空目录算 0）。

    ⚠️ 与拆包前一致：**读不到就让 OSError 冒出去**（调用方决定这一条算不算失败），
    不在这里偷偷吞掉 —— 否则"目录很大却没算出来"会被当成"目录是空的"。
    """
    root = Path(path)
    return sum(item.stat().st_size for item in root.rglob("*") if item.is_file())


def list_dir(path: Any) -> list[Path]:
    return list(Path(path).iterdir())


def glob(directory: Any, pattern: str) -> list[Path]:
    return sorted(Path(directory).glob(pattern))


def has_entries(path: Any) -> bool:
    """目录下**有没有任何条目**（文件或子目录）：判断"这份备份里到底有没有东西"用。

    ⚠️ 与拆包前同一口径：只看 `rglob("*")` 有没有东西，不区分文件与空目录 ——
    "空壳备份"列出来会让「依赖清空」永远被拦下，所以这一步必须是**有东西才列**。
    """
    try:
        return any(Path(path).rglob("*"))
    except OSError:
        return False


def copy_tree(src: Any, dest: Any) -> None:
    """把文件或整棵目录复制到 dest（父目录自动建，已存在的同名文件被覆盖）。"""
    source = Path(src)
    target = Path(dest)
    if source.is_dir():
        shutil.copytree(source, target, dirs_exist_ok=True)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def remove_tree(path: Any) -> None:
    shutil.rmtree(Path(path))


def unlink(path: Any) -> None:
    Path(path).unlink()


def mkdir(path: Any) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def resolve(path: Any) -> Path:
    return Path(path).resolve()


def unique_sibling(path: Any) -> Path:
    """取一个**不覆盖任何已有东西**的兄弟目录名（同秒两次备份不互相覆盖）。"""
    from .. import fsutil

    return fsutil.unique_sibling(Path(path))


def read_text(path: Any, *, encoding: str = "utf-8") -> str:
    """读文本（`restore()` 直接 `json.loads` 清单，要拿到 `JSONDecodeError` 的原文）。"""
    return Path(path).read_text(encoding=encoding)


def read_json(path: Any) -> dict[str, Any]:
    """读清单；**读不出来返回空 dict**（写坏/只写了一半都走这条路，调用方按"没有清单"处理）。"""
    from .. import fsutil

    return fsutil.read_json(Path(path))


def write_text(path: Any, text: str, *, encoding: str = "utf-8",
               newline: str | None = None) -> None:
    """直接写文本（只有"隔离注入器"那份**不属于还原链**的说明清单走这条路）。"""
    Path(path).write_text(text, encoding=encoding, newline=newline)


def write_json(path: Any, payload: dict[str, Any]) -> None:
    """原子写（清单是还原的唯一索引，半截 JSON 等于没有索引）。"""
    from .. import fsutil

    fsutil.write_json(Path(path), payload)
