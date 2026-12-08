# SPDX-License-Identifier: AGPL-3.0-only
"""资产包获取的**节流戳**（`runtime\\_update\\bundle-fetch.json`）：记一次尝试与结果。

为什么单独一个文件：它是"上次什么时候试过、结果是什么"的原文格式，读失败一律当没有
（节流戳坏了只该让本次多试一次，不该让调用方崩）。凑进别处会把这个语义弄丢。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def read_stamp(path: Path) -> dict[str, Any]:
    """读节流戳；读不到 / 坏了 / 不是对象一律返回 `{}`（绝不抛）。"""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def write_stamp(path: Path, payload: dict[str, Any]) -> None:
    """写节流戳（紧凑 json，与拆包前逐字节一致）；失败**吞掉**——它只是节流提示。"""
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass