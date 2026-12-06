# SPDX-License-Identifier: AGPL-3.0-only
"""运行库与显卡架构的**动手侧**：资产组根、DLL 架构解析、装完重选落位。

"哪份运行库给哪张卡"的判断不在本文件（见 `usecases/dlss5/catalog.py`）；
这里只回答"本机是什么卡、这个 dll 里有什么架构、资产在哪、落位到哪"。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import deviceinfo, runtime_assets
from ..config import AppConfig


def best_sm() -> int | None:
    """本机显卡的最佳计算能力代次（`sm_120` → 120）；识别不出来返回 None。"""
    return deviceinfo.best_rtx_sm()


def group_root(config: AppConfig, group: str) -> Path | None:
    return runtime_assets.group_root(config, group)


def resolve_path(config: AppConfig, value: str) -> Path:
    return config.resolve_path(value)


def dll_architectures(path: Path) -> set[int]:
    return runtime_assets.dll_architectures(path)


def ensure_dlssnr(config: AppConfig, *, log: Callable[[str], None] | None = None,
                  force: bool = False) -> Any:
    """把**本机该用的那一份**运行库落到 `runtime\\dlss5\\nvngx_dlssnr.dll`。"""
    return runtime_assets.ensure_dlssnr(config, log=log, force=force)
