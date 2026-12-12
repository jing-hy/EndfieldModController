# SPDX-License-Identifier: AGPL-3.0-only
"""清单 JSON 的**读取侧**：只把文件读成原始字典（容错），不认识数据模型。

「字典 → 依赖条目」的转换在用例层 `usecases/deps/models.py`（纯函数），
这样接口层不必认识用例层的数据类。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_manifest_json(path: Path) -> dict[str, Any]:
    """读清单 JSON；文件不存在、读不出、不是 JSON 对象都返回空字典。

    与拆包前 `dependencies.load_manifest` 的容错一致：**坏一条不影响其它条**，
    整个文件坏掉就当作没有清单（依赖页显示为空，而不是崩掉）。
    """
    target = Path(path)
    if not target.is_file():
        return {}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return data
