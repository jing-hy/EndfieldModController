# SPDX-License-Identifier: AGPL-3.0-only
"""能不能自动解压、要不要按内容补后缀 —— **判据只写在这一处**。

用户 2026-10-02：「**能解压的解压进库**，**不能解压的提示用户需要手动解压**」。
所以这里只回答"这一份能不能交给导入链路"：
* 后缀是 zip/7z/rar ⇒ 能；
* 后缀不认识但**内容**认识（RAR5 那种 `Rar!\x1a\x07\x01\x00` 开头）⇒ 先补后缀再交；
* 两者都不认 ⇒ 不猜，如实判"需手动解压"。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...moddownload.constants import EXTRACTABLE_SUFFIXES

from . import ports as _ports
from . import urls as _urls


def is_extractable(name: str) -> bool:
    """这个名字的后缀是否在"能自动解压"里（大小写不敏感）。"""
    return _urls.suffix_of(name) in EXTRACTABLE_SUFFIXES


def content_suffix(ports: _ports.Ports, path: Any) -> str:
    """读文件头认出来的后缀（认不出给空串）。"""
    return str(ports.sniff.sniff_suffix(path) or "")


def ensure_known_suffix(ports: _ports.Ports, path: Any) -> Path:
    """后缀不认识但**内容认识** → 改名补上后缀（否则会被判「需手动解压」）。

    只加后缀、不动内容；改名失败就原样返回（不为了个名字把结果搞砸）。
    """
    path = Path(path)
    if is_extractable(path.name):
        return path
    suffix = content_suffix(ports, path)
    if not suffix or suffix not in EXTRACTABLE_SUFFIXES:
        return path
    return Path(ports.sniff.rename_with_suffix(path, suffix))
