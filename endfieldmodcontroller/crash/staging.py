# SPDX-License-Identifier: AGPL-3.0-only
"""staging 里当前会加载哪些 Mod（排掉控制器自己的目录）。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from pathlib import Path
from ..config import AppConfig

from . import constants as _constants



def _is_dependency_dir(item: Path) -> bool:
    """这个 staging 目录是**依赖**（RabbitFX / Orfix / SlotFix 那类）吗？

    判据统一走 `core.is_dependency_package`（**名字像依赖 且 自己不带换装资源**）。

    ⚠️ **不能只看名字**（2026-10-02 定案）：作者的皮肤包常把前置名写进包名 ——
    `MC_莱万汀_laevatain_..._rabbitfx_da62a` 会被旧的 `dependency_key_of` 命中，
    于是被当成依赖排除出"当前加载的 Mod 清单" ⇒ 崩溃归因的组合比对**漏掉真正的 Mod**。
    """
    try:
        from .. import core

        return core.is_dependency_package(item.name, item)
    except Exception:  # noqa: BLE001
        return False




def staging_mods(config: AppConfig, *, include_dependencies: bool = False) -> list[str]:
    """当前 staging（EFMI\\Mods）里"**用户选的**"那些 Mod 名字（排序，排掉控制器自己的东西）。

    ⚠️ **默认排除依赖**（RabbitFX / Orfix / SlotFix 这类）：它们是被"按需激活"自动带进来的，
    **不是用户的选择** —— 拿它们参与"崩溃记忆"的组合比对会**误报**。用户 2026-10-02 实测：
    只勾了佩丽卡一个皮肤，启动前却弹出"佩丽卡 + 旗袍 + RabbitFX"那套旧记录 —— 因为依赖
    修复之后 RabbitFX 真的会进 staging，两家一凑就满足了 `_same_combo` 的"互为子集"判据。
    用户原话：「**MC_RabbitFX 不属于 mod，应该算依赖**」。

    需要把依赖也算进去时显式传 `include_dependencies=True`。
    """
    root = Path(config.staging_mods_path)
    try:
        items = sorted(root.iterdir())
    except OSError:
        return []
    out: list[str] = []
    for item in items:
        if not item.is_dir() or item.name in _constants._CONTROLLER_DIRS:
            continue
        if item.name.startswith("MC_Controller") or item.name.startswith("MC_Probe"):
            continue
        if not include_dependencies and _is_dependency_dir(item):
            continue
        out.append(item.name)
    return out
