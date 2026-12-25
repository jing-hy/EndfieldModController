# SPDX-License-Identifier: AGPL-3.0-only
"""商城 Mod 兼容性初筛（纯判断，不碰网络与文件）。

用来在商城列表和详情页提前提示「可能不支持」，例如仅含 `.bem`、缺少配置文件、
或正文明确声明仅支持其他加载器的角色包（如 Better Endfield）。
"""
from __future__ import annotations

import re
from typing import Any, Iterable

# 只抓高置信度信号，避免对普通皮肤 Mod 误报。
_TEXT_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"(\[\s*bem\s*\]|\.bem\b|\bbem\s*(?:格式|模型|包|format|only|model|conversion)\b)",
            re.I,
        ),
        "可能仅含专有模型格式，当前加载方式可能不支持",
    ),
    (
        re.compile(r"better\s*endfield", re.I),
        "作者注明需要 Better Endfield 加载，当前加载方式可能不支持",
    ),
    (
        re.compile(
            r"(没有\s*ini|无\s*ini|缺少\s*ini|\bno\s+ini\b|\bwithout\s+ini\b|\bmissing\s+ini\b)",
            re.I,
        ),
        "作者注明缺少配置文件，当前加载方式可能不支持",
    ),
    (
        re.compile(
            r"(仅支持\s*eff|仅限\s*eff|eff\s*专用|\beff\s+only\b|\bonly\s+(?:works\s+with\s+)?eff\b)",
            re.I,
        ),
        "属于 EFF 专用内容，需配合对应组件使用",
    ),
)

_ARCHIVE_SUFFIXES = (".zip", ".7z", ".rar")

# 单次快速粗筛：绝大多数正常 Mod 标题都不含这些关键词，命中后再逐条匹配确定文案。
_ANY_TEXT_SIGNAL_RE = re.compile(
    r"bem|better\s*endfield|ini|eff",
    re.I,
)


def _check_files(files: Iterable[dict[str, Any]] | None) -> tuple[bool, str]:
    names = [
        str(row.get("name") or "").strip().lower()
        for row in (files or [])
        if isinstance(row, dict)
    ]
    names = [name for name in names if name]
    if not names:
        return False, ""
    has_bem = any(name.endswith(".bem") for name in names)
    has_ini = any(name.endswith(".ini") for name in names)
    has_archive = any(name.endswith(_ARCHIVE_SUFFIXES) for name in names)
    if has_bem and not has_ini and not has_archive:
        return True, "仅含专有模型文件、缺少配置文件，当前加载方式可能不支持"
    return False, ""


def _check_text(*parts: Any) -> tuple[bool, str]:
    if len(parts) == 1:
        joined = str(parts[0] or "")
    else:
        non_empty = [str(part) for part in parts if part]
        if not non_empty:
            return False, ""
        joined = non_empty[0] if len(non_empty) == 1 else "\n".join(non_empty)
    if not joined or not _ANY_TEXT_SIGNAL_RE.search(joined):
        return False, ""
    for pattern, reason in _TEXT_RULES:
        if pattern.search(joined):
            return True, reason
    return False, ""


def detect_unsupported(
    item: dict[str, Any] | None = None,
    *,
    files: Iterable[dict[str, Any]] | None = None,
    summary: Any = "",
    description: Any = "",
) -> dict[str, Any]:
    """返回 `{"maybe_unsupported": bool, "unsupported_reason": str}`。"""
    if files:
        flagged, reason = _check_files(files)
        if flagged:
            return {"maybe_unsupported": True, "unsupported_reason": reason}
    title = (item or {}).get("name") if isinstance(item, dict) else ""
    if not summary and not description:
        flagged, reason = _check_text(title)
    else:
        flagged, reason = _check_text(title, summary, description)
    return {
        "maybe_unsupported": bool(flagged),
        "unsupported_reason": reason if flagged else "",
    }


def apply_cached(item: dict[str, Any], cached_items: Any) -> dict[str, Any]:
    """按缓存结果（优先）或标题规则给列表条目打标。"""
    if isinstance(cached_items, dict) and cached_items:
        hit = cached_items.get(str(item.get("id") or ""))
        if isinstance(hit, dict) and hit.get("maybe_unsupported"):
            return {
                "maybe_unsupported": True,
                "unsupported_reason": str(hit.get("unsupported_reason") or ""),
            }
    flagged, reason = _check_text(item.get("name"))
    return {
        "maybe_unsupported": bool(flagged),
        "unsupported_reason": reason if flagged else "",
    }


def update_cache(cached: Any, mod_id: Any, compat: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """更新缓存字典，返回 `(new_payload, changed)`。"""
    items = dict(cached.get("items")) if isinstance(cached, dict) and isinstance(cached.get("items"), dict) else {}
    key = str(int(mod_id))
    if compat.get("maybe_unsupported"):
        if items.get(key) == compat:
            return {"items": items}, False
        items[key] = compat
        return {"items": items}, True
    if key in items:
        items.pop(key, None)
        return {"items": items}, True
    return {"items": items}, False


__all__ = ["apply_cached", "detect_unsupported", "update_cache"]
