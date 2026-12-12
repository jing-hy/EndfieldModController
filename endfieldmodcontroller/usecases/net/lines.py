# SPDX-License-Identifier: AGPL-3.0-only
"""线路选择：给这次下载排一个"先试谁"的顺序，并解释为什么跳过某条。

判断全部是纯函数（入参带 `cache` / `now` / `mirror`），读写缓存与日志在接口层与调用方；
所以"直连该不该让位给镜像"这类规则可以直接单测，不需要网络。"""
from __future__ import annotations

import time
from typing import Any

from ...messages import msg
from ...net.constants import (
    DEAD_MBPS,
    DEFAULT_LINES,
    DIRECT,
    DIRECT_FAIL_TTL,
    DIRECT_SLOW_RATIO,
    DNS_DEAD_TTL,
    LINE_CERT_FAIL_TTL,
    LINE_FAIL_THRESHOLD,
    LINE_FAIL_TTL,
    LINE_RATE_LIMIT_TTL,
    Line,
)
from ...net.urls import _mirrorable
from .log import emit
from .ports import Ports as _Ports
from .state import _DNS_DEAD, get_mirror

def mirror_table(ports: _Ports) -> list[dict[str, Any]]:
    """界面用：内置镜像表 + 每条的实测情况（速度/是否被封锁）。

    第一项是「自动」、第二项是「仅直连」，后面是每条真实镜像 —— 顺序固定，
    界面照这个顺序渲染单选列表即可。
    """
    selected = get_mirror()
    cache = ports.lines.load_cache()
    rows: list[dict[str, Any]] = [
        {"name": "", "label": "自动", "url": "", "selected": selected == "",
         "hint": msg("net.line_hint_auto")},
        {"name": "direct", "label": "仅直连", "url": "", "selected": selected == "direct",
         "hint": msg("net.line_hint_direct")},
    ]
    now = time.time()
    for line in DEFAULT_LINES[1:]:
        record = cache.get(line.name) or {}
        mbps = float(record.get("mbps") or 0)
        fails = int(record.get("fails") or 0)
        hints: list[str] = []
        if mbps > 0:
            hints.append(f"{mbps:.2f} MB/s")
        elif fails:
            hints.append(f"失败 {fails} 次")
        else:
            hints.append("未测速")
        if _DNS_DEAD.get(line.name, 0) > now:
            hints.append("域名解析不了，已临时跳过")
        rows.append({
            "name": line.name,
            "label": line.name,
            "url": line.prefix,
            "selected": selected == line.name,
            "hint": " · ".join(hints),
        })
    return rows


def line_status(ports: _Ports) -> list[dict[str, Any]]:
    cache = ports.lines.load_cache()
    selected = get_mirror()
    rows: list[dict[str, Any]] = []
    for line in DEFAULT_LINES:
        entry = cache.get(line.name) or {}
        rows.append({
            "line": line.name,
            "mbps": entry.get("mbps", 0.0),
            "ok": entry.get("ok"),
            "fails": entry.get("fails", 0),
            "at": entry.get("at", 0),
            "blocked": _line_blocked(line.name, cache),
            # 用户手选的镜像源（界面单选列表用它打勾）
            "selected": (selected == "direct" and line.name == DIRECT.name)
                        or selected == line.name,
        })
    return rows


def _line_blocked(name: str, cache: dict[str, Any]) -> bool:
    """某条线路是否要临时跳过。

    **只在连续失败达到阈值时才跳** —— 一次 DNS 抖动/超时不该把最快的那条线路封掉。
    例外：① **直连**的阈值是 1 —— 它失败通常是"这台机器根本连不上 GitHub"这种稳定事实，
    再试一次只会白等一个探测超时（实测每次约 8 秒）；② **证书不匹配**的线路阈值也是 1、
    冷却用 `LINE_CERT_FAIL_TTL`（见那里的注释）。
    """
    entry = cache.get(name) or {}
    cert = bool(entry.get("cert"))
    rate = bool(entry.get("rate"))
    threshold = 1 if (name == DIRECT.name or cert or rate) else LINE_FAIL_THRESHOLD
    if int(entry.get("fails") or 0) < threshold:
        return False
    fail_at = int(entry.get("fail_at") or 0)
    ttl = (LINE_CERT_FAIL_TTL if cert
           else LINE_RATE_LIMIT_TTL if rate          # 403/429：限流会自己恢复，只停 5 分钟
           else DIRECT_FAIL_TTL if name == DIRECT.name
           else LINE_FAIL_TTL)
    return bool(fail_at) and (time.time() - fail_at) < ttl


def resolve_lines(ports: _Ports, url: str, mode: str) -> list[Line]:
    """按策略给出尝试顺序（只在需要时才有镜像）。"""
    if mode == "direct" or not _mirrorable(url):
        return [DIRECT]
    mirrors = list(DEFAULT_LINES[1:])
    # ⚠️ **解析不了域名的先剔掉，不管哪种模式**（`mirror` 模式原先直接 return，绕过了这里，
    #    于是"只用镜像"的用户照样每次先白试一遍死域名 —— 2026-10-04 由测试抓到）。
    # 而且**任何兜底都不许把它们放回来**：域名解析不了 = 这条线路确定不可用，试了纯属白等。
    now = time.time()
    dns_ok = [line for line in mirrors if _DNS_DEAD.get(line.name, 0) <= now]
    if mode == "mirror":
        return _apply_preferred_mirror(dns_ok or [DIRECT], now)
    cache = ports.lines.load_cache()
    # 有成绩的按速度排前面；失败的临时跳过（**全被跳过时退回"没被 DNS 拉黑的那部分"**，
    # 不能因此不下 —— 但也绝不把解析不了域名的放回来）
    mirrors.sort(key=lambda line: -float((cache.get(line.name) or {}).get("mbps") or 0))
    dns_dead = [line for line in mirrors if _DNS_DEAD.get(line.name, 0) > now]
    if dns_dead:
        emit(None, "[线路] 跳过 " + "、".join(line.name for line in dns_dead)
                   + f"（上次解析不了域名，{int(DNS_DEAD_TTL / 60)} 分钟内不再白试它）")
    fresh = [line for line in dns_ok if not _line_blocked(line.name, cache)] or dns_ok
    # 直连连续失败过就跳过它 —— 否则每次都要白等一个探测超时（实测直连超时是 8 秒）
    # ⚠️⚠️ **直连也要按实测速度决定排不排第一**（2026-10-03 用户：
    #     「**现在下载怎么这么不稳定，这都不换线？**」）。
    #
    # 原逻辑是「直连只要没被拉黑就永远第一位」。实测到的两种情况都会坑：
    #   ① 「成功但极慢」的直连（ok=true, mbps=0.009，28 MB 要 52 分钟）
    #      **永远不会被拉黑**（fails=0）⇒ 每次下载都先陪它耗到底；
    #   ② 拉黑只有 5 分钟 TTL（LINE_FAIL_TTL=300）⇒ 解封后又优先试它，
    #      于是「慢 → 拉黑 → 用镜像 → 解封 → 又试直连」无限循环 —— 这就是不稳定。
    #
    # 现在：直连**实测过**且**明显慢于**最快镜像（DIRECT_SLOW_RATIO 倍）时排到后面。
    # 用**倍数**避免一次抖动就误判；直连没测过（首次）或速度正常时仍保持直连优先。
    direct_mbps = float((cache.get(DIRECT.name) or {}).get("mbps") or 0)
    best_mirror = max(
        (float((cache.get(line.name) or {}).get("mbps") or 0) for line in fresh),
        default=0.0,
    )
    # ⚠️⚠️ **判据不能依赖「镜像有没有速度记录」**（2026-10-03 实测踩到）：
    # 第一版写的是 `best_mirror > direct_mbps * DIRECT_SLOW_RATIO`，而实测那份缓存里
    # **只有直连一条记录、镜像的 mbps 是空的** ⇒ `best_mirror = 0` ⇒ 条件永不成立
    # ⇒ 直连照样排第一（用户报的就是「这都不换线」）。所以判据必须**自足**。
    #
    # 现在两条任一成立就让位：
    #   ① 直连实测速度**低于「可用线」阈值**（DEAD_MBPS）—— 这正是我们判别人家
    #      "死线"用的同一把尺子；它自己都达不到，当然该先试镜像；
    #   ② 或者镜像实测过、且**明显更快**（保留倍数判据，镜像有数据时更精准）。
    direct_too_slow = bool(
        direct_mbps > 0 and (
            direct_mbps < DEAD_MBPS
            or (best_mirror > 0 and best_mirror > direct_mbps * DIRECT_SLOW_RATIO)
        )
    )
    if direct_too_slow:
        emit(None, f"[线路] 直连上次只有 {direct_mbps:.3f} MB/s"
                   f"（镜像 {best_mirror:.3f}）—— 低于可用线 {DEAD_MBPS}，这次先试镜像")
    head = [] if (_line_blocked(DIRECT.name, cache) or direct_too_slow) else [DIRECT]
    # `fresh` 上面已经保证"全被冷却时退回 dns_ok"，所以这里直接拼即可；
    # 若 dns_ok 也是空的（镜像域名全解析不了），就只剩直连 —— 快速失败好过白试死域名。
    ordered = [*head, *fresh]
    return _apply_preferred_mirror(ordered, now)


def _apply_preferred_mirror(lines: list[Line], now: float) -> list[Line]:
    """把用户**手选**的镜像源排到最前面（2026-11-18）。

    - `""`（自动）⇒ 原样返回，沿用实测速度排序；
    - `"direct"` ⇒ 只给直连（用户明确要走直连，别再拿镜像往下试）；
    - 某个镜像名 ⇒ 它排第一个，**其余线路仍作兜底**（那条挂了也还能下完，
      而不是让用户看到"选了 A 之后全废"）。
    """
    preferred = get_mirror()
    if not preferred:
        return lines
    if preferred == "direct":
        return [DIRECT]
    wanted = next((line for line in DEFAULT_LINES[1:] if line.name == preferred), None)
    if wanted is None:
        return lines
    if _DNS_DEAD.get(wanted.name, 0) > now:
        emit(None, f"[线路] 你选的镜像 {wanted.name} 上次域名解析不了，这次先按兜底顺序试")
        return lines
    rest = [line for line in lines if line.name != wanted.name]
    return [wanted, *rest]