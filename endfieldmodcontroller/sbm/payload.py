# SPDX-License-Identifier: AGPL-3.0-only
"""载荷源：随包 assets 优先、乳摇工具目录其次；**逐文件**挑第一个存在的。

"逐文件挑"而不是"选一个源"是端到端实测出来的（2026-09-29）：工具目录存在但内容不全
（只有插件本体、没有 data/presets），按源挑会让整个源被判成工具目录、assets 反而没被用上
⇒ `characters.default.json` 永远补不进去。两个源必须**互补**。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..sbm_sources import assets_root, pick, source_candidates


def assets_root_of(data_root: Any) -> Path | None:
    """数据根下的 `assets`；不知道数据根时返回 None（调用方回退到源码布局）。"""
    return assets_root(data_root)


def candidates(assets: Any, tool_dir: Any) -> list[Path]:
    """候选源列表（按优先级：随包 assets 的 `secondary_motion` 在前、工具目录在后）。"""
    root = Path(assets) if assets is not None else None
    return source_candidates((root / "secondary_motion") if root is not None else None, tool_dir)


def pick_first(candidates_list: list[Path], *relative: str) -> Path | None:
    """在候选源里找第一个存在的文件，例如 `pick_first(cands, "plugin", "sbm.dll")`。"""
    return pick(candidates_list, *relative)


def same_content(left: Any, right: Any) -> bool:
    """两份文件内容是否一致（先比大小、再比字节；插件本体 ~140 KB，开销可忽略）。"""
    try:
        a, b = Path(left), Path(right)
        if a.stat().st_size != b.stat().st_size:
            return False
        return a.read_bytes() == b.read_bytes()
    except OSError:
        return False


__all__ = ["assets_root_of", "candidates", "pick_first", "same_content"]
