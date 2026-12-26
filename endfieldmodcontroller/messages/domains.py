# SPDX-License-Identifier: AGPL-3.0-only
"""文案片段：（预留：跨域重复的公共文案可提这里）。

键是 `域.语义`（点分小写）；`{名字}` 是 `msg()` 的占位符。加条目时写一句注释说明用在哪。
"""
from __future__ import annotations

MESSAGES: dict[str, str] = {
    # 覆盖层面板状态与转发
    "overlay.disabled": "已关闭",
    "overlay.unsupported_method": "不支持的覆盖层方法: {name}",
    "overlay.unavailable_method": "覆盖层方法不可用: {name}",
}
