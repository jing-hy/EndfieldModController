# SPDX-License-Identifier: AGPL-3.0-only
"""并发门禁：**这个源、这一刻**允不允许分片。

两条用户规则落在这里（别改措辞，也别改成"看起来更合理"的阈值）：
① 没有 token 的真实 GitHub 直连**自己永远不开多连接**；
② 但它慢到 `SLOW_MBPS` 以下时，放行"换镜像去抢块"，去留交给试用窗口的实测比较。"""
from __future__ import annotations

from ...net.constants import (
    DIRECT,
    NO_SPLIT_HOSTS,
    RATE_LIMIT_MARKERS,
)
from ...net.urls import _host_of
from .ports import Ports as _Ports
from .state import token_present

def _may_parallel(url: str) -> bool:
    """这个源**在源层面**允许分片吗？（不含"这一刻快不快"的判断）

    ⚠️⚠️ **2026-12-12 起香蕉网也在"允许"这一侧**（见 `net/constants.py` 里 `NO_SPLIT_HOSTS`
    上面那段复测注释）。当时的现场是：香蕉网只有一条线路，而它会中途掐断长连接
    （300~500 MB 处），禁分块 ⇒ 单连接永远下不完大包，用户看到的就是"极慢/反复失败"。
    现在"该开几路"由 `ramp.py` 按实测爬坡决定：慢就一档一档加，降到最好那档以下就退回去。

    ⚠️⚠️ **直连（真实 GitHub 主机）在没有 token 时禁止并发**（2026-10-03 用户明确要求：
    「**直连应该在没有 ghtoken 的时候禁止并发**」）。

    理由：GitHub 对**未认证**请求按 IP 限流 —— 直连开并发只是让同一个 IP 在更短时间内
    发更多请求，更容易 403/429，反而更慢甚至直接失败；有 token 时额度 5000 次/小时，
    并发才有意义。
    **只作用于直连**：镜像线路走第三方中转，请求不计在 GitHub 的 IP 限流上 ——
    实测 `ghproxy.net` 16 连接 2.05 MB/s（单连接 0.19，10 倍），所以镜像照常并发。

    另：`NO_SPLIT_HOSTS` 里那批主机（照 PCL 的经验）仍然一律单线程。

    ⚠️ **2026-10-05 修订**（用户原话：「只要直连不达到单片 1.5MB/s，而且没有 ghtoken，
    就直接进动态抢块测试，如果抢块比直连快就继续，比直连慢就恢复直连」）：
    本函数返回 `False` **不再等于"这一趟一定单连接"** —— 是不是真的禁用并发，由
    `_parallel_gate()` 在**拿到单连接实测速度之后**决定：慢到 `SLOW_MBPS`（1.5 MB/s）
    以下就放行进抢块试用，去留交给试用窗口的实测比较。
    本函数仍是**源层面**的判据（也被"续传"分支用），别把它当成最终结论。
    """
    host = _host_of(url)
    if not host:
        return True
    for blocked in NO_SPLIT_HOSTS:
        if host == blocked or host.endswith("." + blocked):
            # ⚠️ 这里的 blocked 名单里就有 github.com 等 —— 但按用户 2026-10-03 的规则，
            # **有 token 时直连也允许并发**（他实测直连 16 连接 0.203 MB/s vs 单连接 0.032，6.3 倍）。
            # 所以对"真实 GitHub 主机"改成看 token；其它主机（bmclapi 等）照旧禁止。
            if _is_github_host(host):
                return token_present()
            return False
    return True


def _is_github_host(host: str) -> bool:
    """是不是**真实的** GitHub 主机（不是镜像中转域名）。"""
    host = (host or "").lower()
    return any(host == h or host.endswith("." + h)
               for h in ("github.com", "githubusercontent.com", "githubassets.com"))


def _direct_last_mbps(ports: _Ports, url: str) -> float:
    """这条**直连**上次实测的速度（`0` = 没有记录 / 不是 GitHub 直连）。

    只给**续传**分支用：那一刻还没做单连接探测，但线路成绩缓存里有上次的值。
    """
    if not _is_github_host(_host_of(url)):
        return 0.0
    return float((ports.lines.load_cache().get(DIRECT.name) or {}).get("mbps") or 0)


def _parallel_gate(url: str, probe_mbps: float, policy: str) -> tuple[bool, str]:
    """**这一刻允许进并发抢块吗**？返回 `(允许, 说明)`。

    规则来自用户 2026-10-05 的原话：「**只要直连不达到单片 1.5MB/s，而且没有 ghtoken，
    就直接进动态抢块测试，如果抢块比直连快就继续，比直连慢就恢复直连**」。

    * `policy="always"`：调用方（或用户）**显式**要加速 ⇒ 允许，不再看下面的门禁；
    * **真实 GitHub 直连**且**没有 token**：
        - 实测 ≥ `SLOW_MBPS`（1.5 MB/s）⇒ **不许并发**（已经够快，没必要拿未认证 IP
          去撞 GitHub 的限流）；
        - 实测 < 1.5 MB/s ⇒ **允许进抢块试用** —— 慢到这份上试一把多连接是值得的，
          去留完全交给试用窗口的实测比较（`BOOST_TRIAL_SECONDS` 后与探测值比，
          不如就把剩下的切回单连接，见 `_attempt_line` 里那段）；
    * 其它**源层面**不许分片的（bmclapi 等，见 `NO_SPLIT_HOSTS`）⇒ 不许；
    * 其余（镜像线路等）⇒ 允许。

    ⚠️ 这是对 2026-10-03「直连在没有 ghtoken 的时候禁止并发」的**延伸**，而不是推翻：
    用户 2026-10-05 又补了一句「**抢块不包含直连**」—— 所以**直连自己永远不开多连接**
    （有没有 token、快不快，都不开）；"慢直连"要走的不是"直连并发"，而是
    **换去镜像抢块**：由 `download()` 对无 token 的直连把 `dead_mbps` 提到 `SLOW_MBPS`，
    让它慢到 1.5 MB/s 以下时直接换线路，镜像那边才开多线路并发抢块。
    """
    if policy == "always":
        return True, "已按设置强制启用并发"
    host = _host_of(url)
    for blocked in NO_SPLIT_HOSTS:
        if host == blocked or host.endswith("." + blocked):
            if _is_github_host(host):
                if token_present():
                    return True, "有 GitHub token，直连允许并发"
                # 没 token：**直连自己一律不并发**（未认证并发只会撞 GitHub 限流）；
                # 它慢的时候由 `download()` 换到镜像去抢块，而不是在这儿把直连拆成多连接。
                return False, ("没有 token 的直连不开并发（抢块不含直连）—— "
                               "慢的话换镜像线路去抢块")
            return False, "这个下载源按连接数限流，单连接反而更快"
    return True, "这条线路允许并发"


def _looks_rate_limited(message: str) -> bool:
    """这条线路是不是"被拒/被限流"？（确定性失败，应当记账并快速跳过）"""
    text = (message or "").lower()
    return any(marker in text for marker in RATE_LIMIT_MARKERS)