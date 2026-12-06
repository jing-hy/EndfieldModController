# SPDX-License-Identifier: AGPL-3.0-only
"""纯判定：挑哪个资产、版本谁新、包里架构对不对（**不碰 IO，可单测**）。

这几条以前散在三个安装器里，重复且容易改错一处：
版本口径全项目一套（`version.parse_version`，含 beta 语义），别在这里另起一套。
"""
from __future__ import annotations

from typing import Any

from ...version import parse_version


def version_tuple(value: str) -> tuple[int, ...]:
    """版本比较一律走 `version.parse_version`（**全项目一套口径**，含 beta 语义）。"""
    return parse_version(value)


def pick_asset(release: dict[str, Any], pattern: str, suffix: str) -> dict[str, Any] | None:
    """从 release 的资产里挑**名字含 pattern、后缀 suffix、版本最高**的那个。

    优先稳定版（名字里带 `beta` 的排在后面）；一个都没有时返回 None。
    """
    assets = release.get("assets") or []
    wanted = [a for a in assets
              if pattern.lower() in str(a.get("name", "")).lower()
              and str(a.get("name", "")).lower().endswith(suffix)]
    if not wanted:
        return None
    stable = [a for a in wanted if "beta" not in str(a.get("name", "")).lower()]
    pool = stable or wanted
    return sorted(pool, key=lambda a: version_tuple(str(a.get("name", ""))))[-1]


def newer_than(latest: str, current: str) -> bool:
    """`latest` 是否严格新于 `current`（任意一边空 ⇒ 不声称有新版本）。"""
    if not latest or not current:
        return False
    return version_tuple(latest) > version_tuple(current)


def up_to_date(current: str, latest: str) -> bool:
    """已装版本是否已经不低于最新（空 current ⇒ False，去装）。"""
    if not current or not latest:
        return False
    return version_tuple(current) >= version_tuple(latest)


def has_architecture(want_sm: int | None, archs: set[int]) -> bool:
    """这份 dll 是否含本机架构（`want_sm` 未知时按"要求不了"处理 ⇒ True）。"""
    if not want_sm:
        return True
    return want_sm in archs
