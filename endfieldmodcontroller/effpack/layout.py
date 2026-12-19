# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 路径解析（只定位，不做业务判断）。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .constants import MODS_DIR_NAME, PLUGIN_DIR_NAME


def game_dir(config: Any) -> Path | None:
    from .. import reshade_integration

    return reshade_integration.detect_game_dir(config, prefer_actual=True)


def pack_root(config: Any) -> Path | None:
    root = config.eff_path
    return root if root.is_dir() else None


def eff_mods_dir(config: Any) -> Path | None:
    """EFF 在游戏目录下扫描独立 Mod 的目录（`<游戏目录>/plugin/mods`）。"""
    game = game_dir(config)
    return (game / PLUGIN_DIR_NAME / MODS_DIR_NAME) if game is not None else None
