# SPDX-License-Identifier: AGPL-3.0-only
"""上游事实的**挑文件侧**：GameBanana 的 `_aFiles` 里挑哪一个、GitHub release 里挑哪个 asset。

这两条都是"怎么动手"里的取数细节（名字/描述/时间戳的字段约定属于外部契约），
"要不要更新 / 装哪个版本"的判断仍在用例层。
"""
from __future__ import annotations

from typing import Any

from . import constants as _constants


def _gb_added(file_info: dict[str, Any]) -> int:
    try:
        return int(file_info.get("_tsDateAdded") or 0)
    except (TypeError, ValueError):
        return 0


def latest_gamebanana_file(profile: dict[str, Any], name_contains: str) -> dict[str, Any] | None:
    """从 `_aFiles` 里挑**要装的那一个**文件。

    ⚠️ 2026-10-18 修（更新内置 RabbitFX 时实测到的坑）：`file_name_contains` 钉的是
    **具体文件名**（如 `28_2d258`），而上游每发一版就换一个名字 ⇒ 老链条一旦匹配不上，
    旧实现会**退化成「取最新文件」**；可同一个页面上还挂着 `examples.zip`（1.9 MB 示例包）
    和 `cnmodfixer…zip`（9.6 MB 工具 exe）—— 它们恰恰是最后上传的 ⇒ 依赖页点「更新」
    会把示例包/工具装进 `_deps/RabbitFX`，用户拿到一个跑不起来的前置。

    现在的判据（名字没匹配上时）：
      ① 只认作者标了 **Main File** 的那个（`_sDescription` 里写着）；
      ② 没有标记时，退到「描述里没有 示例/演示/工具/修复器/实验版 字样」的文件；
      ③ 仍挑不出来 ⇒ 返回 None，由调用方**报错**（宁可失败，也不装一个猜出来的东西）。
    归档文件（`_bIsArchived`）一律不选。
    """
    files = [
        f for f in (profile.get("_aFiles") or [])
        if isinstance(f, dict) and not f.get("_bIsArchived")
    ]
    if not files:
        return None
    if name_contains:
        lowered = name_contains.lower()
        matches = [f for f in files if lowered in str(f.get("_sFile", "")).lower()]
        if matches:
            return sorted(matches, key=_gb_added, reverse=True)[0]
    # 名字没匹配上（或压根没给名字）：主文件优先 —— 同一页面上的 examples / CN Mod Fixer
    # 往往是最后上传的，"取最新"必然踩坑。
    main = [
        f for f in files
        if "main file" in str(f.get("_sDescription") or "").lower()
    ]
    if not main:
        main = [
            f for f in files
            if not any(
                word in str(f.get("_sDescription") or "").lower()
                for word in _constants.GB_NON_MOD_WORDS
            )
        ]
    if main:
        files = main
    elif name_contains:
        return None
    return sorted(files, key=_gb_added, reverse=True)[0]


def pick_github_asset(release: dict[str, Any], pattern: str) -> dict[str, Any] | None:
    """从 GitHub release 的 assets 里挑**名字含 pattern、排序键最大**的那个。

    排序键沿用 `github.asset_sort_key`（全项目一套口径）。
    """
    from .. import github

    assets = release.get("assets") or []
    lowered = str(pattern or "").lower()
    candidates = ([a for a in assets if lowered in str(a.get("name", "")).lower()]
                  if lowered else list(assets))
    if not candidates:
        return None
    return max(candidates, key=github.asset_sort_key)
