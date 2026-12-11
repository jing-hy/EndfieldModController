# SPDX-License-Identifier: AGPL-3.0-only
"""随包官方候选快照（`official_candidates.json`）的**读取侧**。

运行时只读、**绝不联网**：快照由 `scripts/check_official_candidates.py --update` 在发版前
联网刷新。快照坏了/没有 ⇒ 调用方退回"只按基线"的判定（宁可不判，也不猜）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import fsutil
from . import constants as _constants


def snapshot_path() -> Path:
    """快照位置 = **包根**（`endfieldmodcontroller/official_candidates.json`）。

    它曾经用 `Path(__file__).with_name(...)` 靠在门面旁边；拆包后本文件在 `baseline/` 下，
    所以换成"从本文件上溯到包根"—— 文件仍在包根，调用方（发版脚本）看到的路径不变。
    """
    return Path(__file__).resolve().parents[1] / _constants.OFFICIAL_CANDIDATES_NAME


def read_snapshot() -> dict[str, Any] | None:
    """读随包快照；没有/读不出返回 None（调用方退回"只按基线"的判定）。"""
    path = snapshot_path()
    if not path.is_file():
        return None
    try:
        data = fsutil.read_json(path)
    except Exception:  # noqa: BLE001 —— 快照坏了就当没有，不阻断启动
        return None
    if not isinstance(data, dict) or not data.get("files"):
        return None
    return data
