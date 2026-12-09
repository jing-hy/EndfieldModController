# SPDX-License-Identifier: AGPL-3.0-only
"""路径定位原语（接口层）：游戏目录 / 运行目录 / ReShade 目录**怎么找、怎么比**。

为什么单独一个模块：自检的十几项都要先回答"游戏目录是哪一份"，而这件事
（官方启动器推断、XXMI 配置、全盘扫描、`RESHADE_BASE_PATH_OVERRIDE`）本来就属于
第三方布局，是"怎么动手"；"以哪一份为准"是判断，留在 `usecases/selfcheck/game_dir.py`。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any


def project_root() -> Path:
    """随包资源所在的**数据根**（`config.PROJECT_ROOT` 的那一份）。"""
    from ..config import PROJECT_ROOT

    return Path(PROJECT_ROOT)


def dlss5_dir(config: Any) -> Path:
    return Path(config.dlss5_path)


def dlss5_ini(config: Any) -> Path:
    return Path(config.dlss5_ini_path)


def reshade_dir(config: Any) -> Path:
    return Path(config.reshade_runtime_path)


def runtime_dir(config: Any) -> Path:
    return Path(config.runtime_path)


def controller_dir(config: Any) -> Path:
    return Path(config.controller_dir)


def library_dir(config: Any) -> Path:
    return Path(config.library_path)


def staging_dir(config: Any) -> Path:
    return Path(config.staging_mods_path)


def game_dir(config: Any, *, allow_scan: bool = True, prefer_actual: bool = False) -> Path | None:
    """游戏目录（判据与拆包前一致：`reshade_integration.detect_game_dir`）。"""
    from .. import reshade_integration

    return reshade_integration.detect_game_dir(
        config, allow_scan=allow_scan, prefer_actual=prefer_actual)


def auto_detect_game_dir(*, refresh: bool = True) -> str | None:
    """全盘扫描找游戏本体（只在当前路径失效时才该调用）。"""
    from .. import config as config_mod

    return config_mod.auto_detect_game_dir(refresh=refresh)


def same_dir(a: Any, b: Any) -> bool:
    """两个路径是不是同一个目录（大小写 / 斜杠 / 冗余 `"."` 都不算不同）。"""
    from .. import reshade_integration

    return reshade_integration._same_dir(Path(a), Path(b))


def is_within(root: Any, target: Any) -> bool:
    """`target` 是否**就在** `root` 里面（含相等）。"""
    from .. import fsutil

    return fsutil.is_within(None if root is None else Path(root),
                            None if target is None else Path(target))


def relative_to(path: Any, root: Any) -> Path:
    return Path(path).relative_to(Path(root))
