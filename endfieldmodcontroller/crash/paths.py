# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃取证用到的全部路径推导：LocalLow（两家厂商）、Crashes 根、各类台账文件、NVIDIA 配置根。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import os

from pathlib import Path
from ..config import AppConfig

from . import constants as _constants



def _endfield_local_low() -> Path:
    """游戏自己的 LocalLow 目录（`...\\LocalLow\\<厂商>\\Endfield`）。

    ⚠️⚠️ **两家厂商都要认**（2026-10-07 从两个反馈者的包对照查出）：国服是 `Hypergryph`，
    **国际服/其它渠道是 `Gryphline`**（他们的游戏目录叫 `Arknights Endfield`）。这里原先
    **写死 `Hypergryph`** ⇒ 国际服那台**永远读不到 `Player.log`** ⇒ 建立在它上面的判据
    （`streamline_manifest_broken()` 等）**一次都不会命中** —— 表现就是"说好的自动处理
    从来没触发过"：issue #16 换上 v1.1.1 之后，包里**仍然是 10 条 `parseServerManifest`
    报错**（本该被自动换掉的新版 Streamline 一直没装）。

    两个目录都不在时，仍返回国服那个路径（让调用方能拼出路径，只是文件不存在）。
    """
    from .. import fsutil

    return fsutil.endfield_local_low_dirs()[0]



def _crash_root() -> Path:
    """游戏的崩溃报告目录（`%TEMP%\\<厂商>\\Endfield\\Crashes`）—— 同样**两家都要认**。"""
    candidates: list[Path] = []
    localapp = os.environ.get("LOCALAPPDATA", "")
    temp = os.environ.get("TEMP", "")
    if temp:
        candidates.append(Path(temp))
    if localapp:
        candidates.append(Path(localapp) / "Temp")
    preferred_vendors = ("Hypergryph", "Gryphline")
    try:
        low = _endfield_local_low()
        if low is not None and "gryphline" in str(low).lower():
            preferred_vendors = ("Gryphline", "Hypergryph")
    except Exception:  # noqa: BLE001
        pass
    for base in candidates:
        for vendor in preferred_vendors:
            root = base / vendor / "Endfield" / "Crashes"
            if root.is_dir():
                return root
    fallback_base = Path(localapp) / "Temp" if localapp else Path(temp or ".")
    return fallback_base / preferred_vendors[0] / "Endfield" / "Crashes"




def _player_log_candidates(config: AppConfig) -> list[Path]:
    """可能藏着"**游戏自己写的** Player.log"的位置（按可信度排序）。

    ⚠️ **必须把 `_endfield_local_low()` 放第一位**（那才是游戏真正落盘的地方）。
    2026-10-06 的教训：我一开始只拼了 `runtime\\logs\\player\\Player.log` ——
    **该路径根本不存在** ⇒ 判据一次都没命中 ⇒ v1.0.22 的自动修复从未执行
    （反馈者升级到 v1.0.22 后仍带同样的 `parseServerManifest` 报错）。
    `runtime\\player\\*` 那几份是我们自己归档出来的副本，只作兜底。
    """
    out: list[Path] = []
    low = _endfield_local_low()
    if low is not None:
        out += [low / "Player.log", low / "Player-prev.log"]
    runtime = Path(config.runtime_path)
    for sub in ("player", "logs"):
        out += [
            runtime / sub / "Player.log",
            runtime / sub / "Endfield-Player.log",
            runtime / sub / "Endfield-Player-prev.log",
            runtime / sub / "player-Player.log",
        ]
    return out




def nvidia_config_roots() -> list[Path]:
    r"""NVIDIA 落"清单 / 配置"的那几个根（**采集与清理共用的唯一入口**）。

    ⚠️ **为什么必须是共用入口**（2026-10-06 第二次踩坑）：诊断包由这里列出 6 个候选根
    （`%LOCALAPPDATA%\NVIDIA\NGX`、`%LOCALAPPDATA%\NVIDIA Corporation\NGX`、
    `%PROGRAMDATA%` 下三个…），而"清理损坏配置"那边一度**只写了一个**
    `%LOCALAPPDATA%\NVIDIA\NGX` ⇒ 反馈者那台的文件在别的根里 ⇒ 日志报
    "判据命中、但没找到可清理的缓存文件"，**修复实际没做**。
    凡是"发现的路径"与"动手的路径"，只能有一处定义。
    """
    home = Path(os.environ.get("USERPROFILE") or "")
    local = home / "AppData" / "Local"
    programdata = Path(os.environ.get("PROGRAMDATA") or r"C:\ProgramData")
    return [
        local / "NVIDIA" / "Streamline",
        local / "NVIDIA" / "NGX",
        local / "NVIDIA Corporation" / "NGX",
        programdata / "NVIDIA" / "Streamline",
        programdata / "NVIDIA Corporation" / "NGX",
        programdata / "NVIDIA" / "NGX",
    ]




def crash_memory_path(config: AppConfig) -> Path:
    return Path(config.runtime_path) / _constants.CRASH_MEMORY_NAME




def launch_failure_path(config: AppConfig) -> Path:
    return Path(config.runtime_path) / _constants.LAUNCH_FAILURE_NAME




def proven_combos_path(config: AppConfig) -> Path:
    return Path(config.runtime_path) / _constants.PROVEN_COMBOS_NAME




def bundles_root(config: AppConfig) -> Path:
    return config.runtime_path / "logs" / _constants.BUNDLE_DIR_NAME




def diagnostics_game_dir(config: AppConfig) -> Path | None:
    """游戏目录（崩溃包要用；失败返回 None，不抛异常）。"""
    try:
        from .. import reshade_integration

        return reshade_integration.detect_game_dir(config)
    except Exception:  # noqa: BLE001
        return None
