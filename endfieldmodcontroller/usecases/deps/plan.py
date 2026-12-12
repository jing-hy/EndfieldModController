# SPDX-License-Identifier: AGPL-3.0-only
"""单条依赖更新的**纯判断**：禁用 / 来源不支持 / 是否已最新 / dry-run 报什么状态。

这些判据以前散在 768 行的 `dependencies.py` 里，只有跑一遍真下载才能验证；
拆出来之后都是纯函数，可以直接单测。
"""
from __future__ import annotations

from typing import Any

#: 清单里认得的来源（其余一律"跳过"而不是"报错"—— 清单是可编辑的，写错来源不该炸）。
SUPPORTED_SOURCES = ("gamebanana_mod", "github_release", "url")


def is_supported_source(source: str) -> bool:
    return str(source or "") in SUPPORTED_SOURCES


def skip_message(spec: Any) -> str:
    """这条依赖为什么不该动；空串 = 该更新。"""
    if not getattr(spec, "enabled", True):
        return "disabled in manifest"
    source = str(getattr(spec, "source", "") or "")
    if not is_supported_source(source):
        return f"unsupported source {source!r}"
    return ""


def previous_version(marker: dict[str, Any]) -> str:
    """上一次装的是哪个远端版本（读不到就是空串 ⇒ 当成"没装过"）。"""
    return str(marker.get("remote_version") or "")


def is_up_to_date(previous: str, remote: str, install_valid: bool) -> bool:
    """远端版本没变**且**上一次那份还在位 ⇒ 不必重装。"""
    return bool(previous and remote and previous == remote and install_valid)


def dry_run_status(install_dir_exists: bool) -> str:
    """dry-run 只报状态、不动文件：没装过算 missing，装过算 up_to_date。"""
    return "up_to_date" if install_dir_exists else "missing"
