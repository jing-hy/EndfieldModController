# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 组合的相等判定（顺序无关、忽略依赖包）。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations




def _same_combo(history: list[str], now: list[str]) -> bool:
    """历史那套 Mod 与现在这套算不算"同一套"：互为子集，且两边都至少 2 个。

    用子集而不是完全相等：用户常常只是多勾/少勾一个 —— 少一个照样会崩、
    多一个也逃不掉那对冲突，所以两个方向都算命中；单 Mod 的组合不参与
    （一个 Mod 自己崩通常是别的原因，提示了反而是噪音）。
    """
    a, b = {str(x) for x in history}, {str(x) for x in now}
    if len(a) < 2 or len(b) < 2:
        return False
    return a <= b or b <= a




# 公开别名：`initialize._check_dlss5_nrstyle` 要拿它判断"现在这套 Mod 崩过没有"
# （决定要不要动用户的 NRStyle，见那边的注释）。
same_combo = _same_combo
