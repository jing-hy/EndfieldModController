# SPDX-License-Identifier: AGPL-3.0-only
"""命名原语：拆 URL、反解 %xx、唯一落盘路径、建目录。

**判据不在这儿**：叫什么名字（清洗非法字符、超长截断、推不出名时的兜底）全在
`usecases/moddl/urls.py`；这里只提供需要 `urllib`/`Path` 的那几个动作。
"""
from __future__ import annotations

import urllib.parse
from pathlib import Path
from typing import Any


def url_parts(url: str) -> tuple[str, str, str]:
    """`(scheme, netloc, path)` —— 用例层据此判定"是不是 http/https"，自己不 import urllib。"""
    parsed = urllib.parse.urlsplit(str(url))
    return parsed.scheme, parsed.netloc, parsed.path


def unquote(text: str) -> str:
    """把 URL 里的 %xx 还原成真字符（`Some%20Mod.zip` → `Some Mod.zip`）。"""
    return urllib.parse.unquote(str(text))


def unique_path(directory: Any, name: str) -> Path:
    """挑一个不冲突的落盘路径；同名时加序号（绝不覆盖已有文件）。"""
    dest = Path(directory) / name
    counter = 1
    while dest.exists():
        counter += 1
        stem, dot, ext = name.rpartition(".")
        dest = Path(directory) / (f"{stem}_{counter}.{ext}" if dot else f"{name}_{counter}")
    return dest


def make_dirs(directory: Any) -> None:
    """建目录（已存在不算错）。"""
    Path(directory).mkdir(parents=True, exist_ok=True)
