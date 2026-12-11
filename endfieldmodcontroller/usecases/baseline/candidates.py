# SPDX-License-Identifier: AGPL-3.0-only
"""候选清单与随包快照查询：**哪些位置该被核对**、以及官方对它们的结论。

候选清单 = 固定的 CANDIDATE_FILES + 随包 assets 里出现过的 dll 名（将来加注入物不漏）。
快照只读、绝不联网；没有快照 ⇒ 返回 None，让调用方退回"只按基线"的判定。
"""
from __future__ import annotations

from typing import Any, Callable

from ...baseline import constants as _constants
from ...config import AppConfig

from . import ports as _ports


def candidate_files(ports: _ports.Ports, config: AppConfig) -> list[str]:
    """要核对的文件清单：固定候选 + 从随包 assets 里扫到的 dll 名（将来加注入物不漏）。"""
    names = set(_constants.CANDIDATE_FILES)
    names |= ports.detect.bundled_dll_names(config)
    return sorted(names, key=lambda item: (item.lower().startswith("cefview"), item.lower()))


def candidate_snapshot_entry(ports: _ports.Ports, relative: str, *,
                             snapshot: Callable[[], dict[str, Any] | None] | None = None
                             ) -> dict[str, Any] | None:
    """快照里这个**相对路径**的官方结论（exists / size）；没有记录返回 None。

    `snapshot` 由组合根注入门面那一份（既有测试按门面属性打桩，必须走同一份）。
    """
    snap = snapshot() if snapshot is not None else ports.snapshot.read()
    if not snap:
        return None
    wanted = str(relative or "").replace("\\", "/").strip("/").lower()
    for item in snap.get("files") or []:
        if str(item.get("relative") or "").replace("\\", "/").strip("/").lower() == wanted:
            return item
    return None
