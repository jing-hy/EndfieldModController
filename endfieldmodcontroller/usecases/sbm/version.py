# SPDX-License-Identifier: AGPL-3.0-only
"""版本号解析（纯函数，零 IO）。

工具包版本 / 管理器版本的**读取**在 `sbm/state.py`（经 `ports.state`），这里只留"从名字里抠版本"
这一条纯判断 —— 拆包前它在 `secondary_motion._version_from_name`，门面按旧名转调这里。
"""
from __future__ import annotations

import re


def version_from_name(name: str) -> str:
    """从 ShakingBreastManager-v2.3.5-ZH-win-x64 这种目录名/包名里抠版本号。"""
    match = re.search(r"[vV](\d+(?:\.\d+)+)", name or "")
    return match.group(0) if match else ""


__all__ = ["version_from_name"]
