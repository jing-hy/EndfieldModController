# SPDX-License-Identifier: AGPL-3.0-only
"""载荷挑选：**版本形态过滤 + 主程序优先 + 版本比较**（纯判断，不碰 IO）。

为什么不能只按体积挑：Release 里可能同时挂着主程序与"伪旧版"测试包
（`EndfieldModController-0.1.9-from-0.2.8.exe`），体积最大的未必是主程序 ——
一旦自更新装错包，版本号会倒着走。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...version import parse_version

from . import ports as _ports


def update_available(latest: str, current: str) -> bool:
    """`latest` 比 `current` 新吗（版本口径全项目一套，含 beta 语义）。"""
    if not latest:
        return False
    return parse_version(latest) > parse_version(current)


def payload_matches_edition(ports: _ports.Ports, name: str) -> bool:
    """这个更新包的**文件名**是不是本形态的产物？

    Lite 只认文件名含 `lite` 的 exe/zip，完整版只认不含的 —— 两版**绝不互换**
    （Release 里两版附件并存，装错就等于把程序换成另一种形态）。
    """
    lite_named = "lite" in str(name or "").lower()
    return lite_named if ports.observe.is_lite() else (not lite_named)


def asset_rank(ports: _ports.Ports, name: str) -> int:
    """0 = 本形态的主程序包，1 = 其它/特殊包（例如 `0.1.9-from-...` 这种伪旧版）。

    注意 Lite 的主程序叫 `EndfieldModController-Lite` —— 不认它的话，lite 包里只有
    "伪旧版名"会命中 rank 0，挑到的可能不是最新那份。
    """
    expected = "endfieldmodcontroller-lite" if ports.observe.is_lite() else "endfieldmodcontroller"
    return 0 if Path(str(name)).stem.lower() == expected else 1


def pick_asset(ports: _ports.Ports, release: dict[str, Any]) -> dict[str, Any] | None:
    """优先取 Windows 用的 exe；没有就退回包含 exe 的 zip。

    顺序：先精确匹配主程序名 -> 再按名字里的版本号（复用上游的排序口径）-> 最后才比体积。
    """
    assets = [asset for asset in (release.get("assets") or [])
              if asset.get("browser_download_url")]
    for suffix in (".exe", ".zip"):
        matches = [asset for asset in assets
                   if str(asset.get("name", "")).lower().endswith(suffix)
                   and payload_matches_edition(ports, str(asset.get("name") or ""))]
        if not matches:
            continue
        preferred = [asset for asset in matches
                     if asset_rank(ports, str(asset.get("name") or "")) == 0]
        return max(preferred or matches, key=ports.upstream.asset_sort_key)
    return None