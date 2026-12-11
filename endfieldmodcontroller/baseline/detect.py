# SPDX-License-Identifier: AGPL-3.0-only
"""「这个东西像不像我们铺的 proxy」与游戏目录**事实侧**的原语。

判定**不在这里**（三条判据的组合归 `usecases/baseline/status.py`）；
本文件只回答两个可独立验证的问题：这份文件带不带 loader 标记 / 是不是 OptiScaler，
以及随包 assets 里那份 proxy 的 sha256 是多少 —— 后者是"这是我们铺的"最硬的证据。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import reshade_integration
from . import constants as _constants
from . import files as _files

#: 随包 proxy 的 sha256 白名单缓存（key = assets 根目录字符串）。
_BUNDLED_PROXY_CACHE: dict[str, set[str]] = {}


def game_dir(config: Any) -> Any:
    """用户**实际在玩**的那份游戏目录（与 `game_clean.audit` 同一口径）。"""
    return reshade_integration.detect_game_dir(config, prefer_actual=True)


def loader_proxy_markers(path: Path) -> bool:
    """内容里带 loader 标记（`[LOADER] started` / `[PROXY] plugins loaded via`）。"""
    return bool(reshade_integration.looks_like_loader_proxy(Path(path)))


def optiscaler(path: Path) -> bool:
    """这份文件是不是 OptiScaler（它也算"被塞进游戏目录的第三方"）。"""
    return bool(reshade_integration.looks_like_optiscaler(Path(path)))


def bundled_proxy_hashes(config: Any) -> set[str]:
    """随包 loader proxy 的 sha256 集合 —— **判"这是我们铺的"的最硬证据**。

    为什么要它（2026-12-02 现场）：故障机游戏目录里的 `vulkan-1.dll` 是 35,328 B 的 proxy，
    而 `.bak` 是 1,695,280 B 的 **System32 版**。只按大小判"≥200 KB 就是原版"会把后者当原版
    还原回去 —— 游戏照样起不来。这里改成与**我们随包那份 proxy** 比哈希：命中即"我们的"。
    """
    try:
        assets = Path(config.base_dir) / "assets"
    except Exception:  # noqa: BLE001
        return set()
    key = str(assets)
    cached = _BUNDLED_PROXY_CACHE.get(key)
    if cached is not None:
        return cached
    found: set[str] = set()
    names = {name.lower() for name in _constants.BASE_PROXY_MODULES}
    for root in (assets / "secondary_motion", assets / "poser"):
        try:
            if not root.is_dir():
                continue
        except OSError:
            continue
        try:
            for path in root.rglob("*"):
                if not path.is_file() or path.name.lower() not in names:
                    continue
                try:
                    digest = _files.sha256(path)
                except OSError:
                    digest = ""
                if digest:
                    found.add(digest)
        except OSError:
            continue
    _BUNDLED_PROXY_CACHE[key] = found
    return found


def bundled_dll_names(config: Any) -> set[str]:
    """随包 assets 里出现的 `*.dll` 文件名（将来加注入物时不漏，也不多算子目录变体）。"""
    names: set[str] = set()
    try:
        assets = Path(config.base_dir) / "assets"
    except Exception:  # noqa: BLE001
        return names
    wanted = {name.lower() for name in _constants.BASE_PROXY_MODULES}
    for root in (assets / "secondary_motion", assets / "poser"):
        try:
            if not root.is_dir():
                continue
            for path in root.rglob("*.dll"):
                if path.name.lower() in wanted:
                    names.add(path.name)      # 只在根目录出现，别重复加子目录变体
        except OSError:
            continue
    return names
