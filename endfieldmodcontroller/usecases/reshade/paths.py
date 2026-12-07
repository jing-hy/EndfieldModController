# SPDX-License-Identifier: AGPL-3.0-only
"""四份清单与一份状态文件**放在哪**（纯路径推导，零 IO、零判断）。

为什么单列一个模块：这五个名字是"我们留下什么痕迹、下次靠什么还回去"的唯一索引，
散在各个流程里就会漂移（2026-10-04 的审计里，正因为路径与读写分散，
"清单非原子写"要修三遍）。落点统一在 `<数据根>/runtime`。
"""
from __future__ import annotations

from pathlib import Path

from ...reshade import constants as _c


def existing_manifest_path(config) -> Path:
    """我们装进游戏目录的那套集成文件（装了什么、原件备份叫什么的索引）。"""
    return config.runtime_path / _c.MANIFEST_NAME


def safe_mode_manifest_path(config) -> Path:
    """安全模式动过哪些文件（代理改名 / 收编 dll / 全局应用项）。"""
    return config.runtime_path / _c.SAFE_MODE_MANIFEST_NAME


def d3d12_swap_manifest_path(config) -> Path:
    """dxgi→d3d12 代理交换的原状。"""
    return config.runtime_path / _c.D3D12_SWAP_MANIFEST_NAME


def global_reshade_manifest_path(config) -> Path:
    """全局 `ReShadeApps.ini` 的改动记录。"""
    return config.runtime_path / _c.GLOBAL_RESHADE_MANIFEST_NAME


def injection_manifest_path(config) -> Path:
    """被停用的注入物（proxy / plugin 载荷）怎么还回去。"""
    return Path(config.runtime_path) / _c.GAME_INJECTION_MANIFEST
