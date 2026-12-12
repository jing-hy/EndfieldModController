# SPDX-License-Identifier: AGPL-3.0-only
"""这条失败**算不算"网太慢/连不上"** —— 决定前端弹「建议开 VPN」还是只报失败。

现场（用户 2026-10-02 实测，日志原文）：
```
所有线路都失败 → 直连: 探测速度仅 0.01 MB/s（低于 0.3 MB/s 可用线），放弃这条线路
```
—— **10 KB/s 就是没开加速器的典型症状**，用户的原话是要「**弹窗建议开 vpn** 而不是纯失败」，
所以这种失败要能被单独认出来（前端据此弹提示），不能混进"文件坏了"那类错误里。
"""
from __future__ import annotations

#: "网太慢 / 连不上"的关键词（命中任意一条就算）。
SLOW_HINTS: tuple[str, ...] = (
    "探测速度", "低于", "所有线路都失败", "放弃这条线路", "线路",
    "timed out", "超时", "timeout", "10060", "10054", "10053",
    "connection reset", "connection aborted", "远程主机强迫", "不能连接", "拒绝",
    # 被拒绝/被限流也归到"网络这条路不通"：对用户的建议同样是"开代理再试"
    # （实测 fastnet 的报错会写成 `HTTP Error 403: Forbidden` / `HTTP Error 429: …`）
    "403", "forbidden", "429", "too many requests",
)


class GameBananaUnreachable(RuntimeError):
    """访问不上香蕉网（超时 / DNS / 证书 / 被地区限制）—— 调用方据此提示"检查 VPN"。"""


def looks_like_slow(error: str) -> bool:
    """这条报错是不是"网太慢/连不上"那一类？"""
    text = (error or "").lower()
    return any(hint in text for hint in SLOW_HINTS)


#: 这些失败是"**内容**不对"，半成品留着也没用（下次只会再拿到同一份坏内容）——
#: 其余一律当"网络断了"，**保留半成品**，点「继续」能接着下（2026-12-12 用户要求）。
CONTENT_FAILURE_HINTS: tuple[str, ...] = (
    "sha256 校验失败", "sha256_mismatch",
    "这条线路给的不是安装包", "内容不是 .zip", "内容不是 .7z", "内容不是 .rar",
    "返回的是网页", "返回的内容是 HTML",
)


def keeps_partial(error: str) -> bool:
    """这次失败要不要**保留**半成品（工作文件 + 分块记录）？

    ⚠️ 2026-12-12 改口径（用户：「失败不清半成品，而且也要能继续下载」）：
    旧口径是"失败一律清干净"，代价是**每次断线都从 0 重来** —— 香蕉网那条唯一线路
    每 300~500 MB 就掐一次长连接，1 GB 的包永远下不完（日志里三次断在 377/544/398 MB）。
    现在只有"内容不对"才清；网络类失败保留，下次同源下载会直接续传。
    """
    text = (error or "").lower()
    return not any(hint.lower() in text for hint in CONTENT_FAILURE_HINTS)
