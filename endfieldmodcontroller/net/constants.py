# SPDX-License-Identifier: AGPL-3.0-only
"""多线下载器的**纯数据**：阈值、线路模型、下载报告、错误类型。

这一层不碰网络 / 磁盘 / 线程，供接口层 `net/*` 与用例层 `usecases/net/*` 共用 ——
用例层对接口层的唯一例外就是 `import net.constants`（结构守护测试钉住）。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from ..version import USER_AGENT

# ── 线路模型 ───────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Line:
    name: str
    prefix: str = ""

    def apply(self, url: str) -> str:
        return url if not self.prefix else f"{self.prefix}{url}"


DIRECT = Line("直连")

# ⚠️ 2026-10-04 实测（用户机器，裸网）：**`gh.xmly.dev` 的域名已经不存在了**
# （`Resolve-DnsName` 回"DNS 名称不存在"）—— 它原本排在镜像第一位，于是每次下载都
# 先白试它一遍；而它抛的是 `getaddrinfo failed`，命中下面那段"网络/DNS 故障不计入失败
# 记录"的豁免 ⇒ **永远不进冷却、永远排第一、永远重试**，日志里一秒内能刷十几遍
# 「线路 gh.xmly.dev 失败」+「下载失败：所有线路都失败」。
# ★ 2026-11-07 全量复测（本机裸网、取真实 Release 资产的 3 MB 前缀，8 秒窗口）：
#   gh.monlor.com   0.49 MB/s ✓✓（本次最快，新加进默认表）
#   ghproxy.net     0.18–0.21 MB/s ✓
#   gh.nxnow.top    0.12 MB/s ✓（2026-10 那次是 0.39，线路有波动）
#   gh-proxy.com    0.04 MB/s ✓（能用但很慢，留作最后兜底）
#   （同一时刻直连只有 0.007 MB/s —— 这就是为什么默认要用镜像）
#
# ⚠️ **2026-11-07 复测最值得记的一条：一批"看起来能用"的候选其实返回的是网页**
#   （HTTP 200 + text/html）：ghps.cc / ghproxy.cfd / ghproxy.link / gh-proxy.net /
#   gh.tryxd.cn —— 下载器原来会**当安装包一路下完、最后才 sha256 不符**（用户实测白等
#   15 秒）。现在 `validate_payload()` 在探测那一步就看首字节/Content-Type，直接判死。
#   另有：ghproxy.cc / cf.ghproxy.cc / fast.ghproxy.cc / gh.zzbjb.com 证书不符；
#   gh.ddlc.top 429；github.ur1.fun 402；ghproxy.homeboyc.cn 403；
#   gh.xxooo.cf / ghproxy.0309.io / hub.gitmirror.com / gh-proxy.top 域名没了。
#   不可用的一律不进默认表 —— 它们只会白占一次尝试。
DEFAULT_LINES: tuple[Line, ...] = (
    DIRECT,
    Line("gh.monlor.com", "https://gh.monlor.com/"),
    Line("ghproxy.net", "https://ghproxy.net/"),
    Line("gh.nxnow.top", "https://gh.nxnow.top/"),
    Line("gh-proxy.com", "https://gh-proxy.com/"),
)


@dataclass
class DownloadReport:
    ok: bool = True
    path: str = ""
    bytes: int = 0
    seconds: float = 0.0
    mbps: float = 0.0
    boosted: bool = False          # 本次是否真的启用了并发加速
    reason: str = ""               # 为什么启用/没启用
    threads: int = 0
    probe_mbps: float = 0.0
    retries: int = 0
    resumed_from: int = 0
    line: str = ""                 # 最终成功的是哪条线路
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok, "path": self.path, "bytes": self.bytes,
            "seconds": round(self.seconds, 2), "mbps": round(self.mbps, 2),
            "boosted": self.boosted, "reason": self.reason, "threads": self.threads,
            "probe_mbps": round(self.probe_mbps, 2), "retries": self.retries,
            "resumed_from": self.resumed_from, "line": self.line, "message": self.message,
        }

# 低于这个速度判定为"链路慢"，值得临时上并发
SLOW_MBPS = 1.5
# 先用这么多字节探一下单连接到底有多快
PROBE_BYTES = 1 << 20
# 小于这个体积不值得并发（小文件起线程的损耗大于收益）
# ⚠️ 2026-11-28 用户要求「**应该默认抢块**」：阈值从 4 MB 降到 512 KB。
#   实测现场（他的网络：直连约 0.028 MB/s、4 线路抢块约 1.7 MB/s）：
#   `XXMI-Libs-Package` 3.4 MB 卡在旧阈值下**只走单连接**，122 秒才下完；
#   同样内容走抢块约 30 秒。0.5 MB 以下的小包（EFMI 0.1 MB）照旧单连接 ——
#   那点体积不值得为探测再多等一次。
MIN_PARALLEL_BYTES = 512 << 10
# 每块大小 / 最大线程数
CHUNK_BYTES = 2 << 20
# ── 照 PCL（ModNet.vb `TryBeginThread`）的分片策略（2026-10-03）──────────────
# PCL 不预先切死：它每次要开新线程时去找**当前最大的未完成碎片**，从它的
# `DownloadEnd - DownloadUndone * 0.4` 处切开，并且用 `FilePieceLimit` 兜底。
# 我们这边线程数在开始时就定了，所以把那套意图落成两条等价规则：
#   * **每线程至少 PIECES_PER_THREAD 块** —— 收尾时不会有"最后一个巨块"拖后腿；
#   * **块数不超过 MAX_PIECES** —— 大文件别切成上千个碎块（请求开销反而更大）。
PIECES_PER_THREAD = 4
MAX_PIECES = 256
# ⚠️ 实测"4 条不够、十几条才吃满"，而工程上 20 条对 588 MB 的大包也常顶到上限；
# 若服务端是**按连接限速**，加连接能近似线性提速 ⇒ 提到 32（2026-10-03）。
MAX_THREADS = 32
READ_CHUNK = 262144
# **单次 `read()` 的字节下限**（2026-10-06 加）。见 `_adaptive_read_size()`：
# `read(n)` 会阻塞到"读满 n"或 socket 超时，而 socket 超时必须设得比"读满一块"更长
# （超时后 `http.client` 的响应对象就不能再读了）⇒ **单次 read 的时长就是"点暂停后
# 多久才真的停"**。固定 256 KB 在 0.008 MB/s 的线路上要 30 多秒 ⇒ 用户实测
# 「10:43:29 点暂停 → 10:44:02 才 下载已终止」= 33 秒。慢线路上读小块即可秒级响应。
MIN_READ_CHUNK = 16384
# 单次读多久没数据算"抖动/卡死"，切并发续传
# ⚠️ **"多久收不到数据算断流"的下限**（2026-10-03 再调）。
# 它原来是硬性的 20 秒，但那只适合正常线路：香蕉网无 VPN 时实测 0.008 MB/s，
# **读满一个 256 KB 缓冲要 32 秒** ⇒ 20 秒必然超时 → 重试 → 再超时，
# 4 次重试白耗 80 秒、块还是下不完。用户看到的就是"速度出来很慢"。
# 现在它只是**下限**，真正的等待窗口由 `_stall_window()` 按"块大小 ÷ 实测速度"算。
STALL_SECONDS = 20
# 自适应窗口的上下限（秒）：够慢的线路等得起，真断流也别无限期挂着。
STALL_WINDOW_MIN = 20
STALL_WINDOW_MAX = 180
# **轮询粒度**：读循环把 socket 超时设成它，于是每秒都能检查一次
# 「用户是不是点了暂停/终止」—— 否则要等整个无数据窗口走完才响应（实测要 3 分钟）。
POLL_SECONDS = 1.0
# 探测连接的超时（要短，坏线路要快速跳过；实测直连会直接超时 15s，白等太久）
PROBE_TIMEOUT = 8
# 探测阶段的时间上限：慢线路不能把探测拖成几十秒
# ⚠️ 2026-11-28 用户要求（同一条：「应该默认抢块」）：12 → 6 秒。
#   每个包下载前都要先探一次单连接速度，12 秒在大包串行下载时就是纯等待；
#   6 秒足够判出"直连慢、该换线路抢块"，判错也只是由后面的试用窗口兜回来。
PROBE_SECONDS = 6
# 探测速度低于此值就直接放弃这条线路（连并发都不值得起）
# ⚠️⚠️ **这个阈值从 0.3 降到 0.02**（2026-10-03 实测修正）：
# 0.3 是个**绝对**判据，它假设「低于 0.3 MB/s 就算死线」。可这台机器（开着 Steam++）
# **最快也只有 0.28** ⇒ **每条线路都被判死**，只能靠「全被跳过时退回全部」这条兜底
# 捡回**最慢**的那条来用。实测现场：ghproxy.net 探测 0.20 被判死，
# 而它其实是当场最快的一条（0.279），最后只能用更慢的 gh-proxy.com（0.124）。
#
# 现在它只用来拦「**整条链路都不可用**」（比如 0.008 MB/s 那种）。
# 「谁快谁慢」交给**已经按实测速度排好序的线路表**：最快的先试，
# 试不动就走「并发试用窗口」按实测速度决定去留 —— 比一个静态阈值可靠得多。
DEAD_MBPS = 0.02
# 低于这个速度**连并发都别上**：实测（2026-10-02，用户开 VPN 的家宽）同一个 6.6 MB 文件，
# 探测 0.036 MB/s 时 —— 单连接 0.229 MB/s、8 连接只有 0.174 MB/s（**并发反而慢 24%**）。
# 并发只对"本来就还行、只是慢"的线路有效（历史上 0.71 → 3.96 MB/s 那次），
# 对**极慢**的线路纯粹是抢带宽 + 反复建连。
BOOST_FLOOR_MBPS = 0.1
# 并发**试用窗口**：上并发先跑这么久，然后拿实测速度跟单连接探测值比 ——
# 不划算就切回单连接（用户 2026-10-02：「应该动态，慢就并发，更慢就切回来」）。
BOOST_TRIAL_SECONDS = 12
# 并发要"值得继续"至少得比单连接快这么多倍（1.1 = 快 10%）
BOOST_KEEP_RATIO = 1.1
# ── 分档加并发（2026-12-12 用户要求）──────────────────────────────────────
# 「自动模式和强制并发模式下，如果香蕉网很慢，就尝试慢慢增加并发数，直到降速就回退到最高速的并发」
# 起档 2 路（1 路已经在单连接探测里试过了），之后逐档翻倍，MAX_THREADS 封顶。
BOOST_FIRST_THREADS = 2
# 这一档比「目前最好那一档」慢到这个比例以下，就算降速 → 退回最好那一档。
BOOST_SLOWDOWN_RATIO = 0.85
# 每档至少跑这么久（太短测不出真实速度）；整段爬坡最多花这么久（别让用户干等）。
BOOST_RAMP_STEP_SECONDS = 8.0
BOOST_RAMP_BUDGET_SECONDS = 120.0
# 小于这个体积不值得爬坡（试档位的时间比下载本身还长）
BOOST_RAMP_MIN_BYTES = 32 << 20
# 爬坡时每块多大：必须小到"BOOST_RAMP_STEP_SECONDS 内能看出快慢"。
# 实测（2026-12-12，香蕉网 1019 MB / 0.02~0.2 MB/s）：
#   * 默认块在 2 路时是 130 MB，一块要 40 多分钟 ⇒ 档位根本测不出来；
#   * 4 MB 也还是太大（0.2 MB/s 时两块就要 40 秒，整段爬坡预算全耗在第一档）；
#   ⇒ 1 MB：最慢的链路上 2 路一轮也就 10 秒上下，档位能被真实测出来。
BOOST_RAMP_PIECE_BYTES = 512 << 10

# ── 单线路断点续传重试（2026-12-12）────────────────────────────────────
# 现场：香蕉网唯一那条线路会掐断长连接（300~500 MB 处），旧代码把它当"下载失败"并**删掉半成品**，
# 于是每次都从 0 重来 —— 1 GB 的包永远下不完（日志里三次分别断在 377 / 544 / 398 MB）。
# 现在：中断**保留**工作文件与分块记录，同一条线路上接着下；最多这么多次，按下面的退避等。
LINE_RESUME_ATTEMPTS = 4
LINE_RESUME_BACKOFF = (1.0, 2.0, 4.0, 8.0)
# 一次续传至少要多下这么多字节，否则算"这条线路真的不通"（别拿 0 字节空转把重试耗光）
RESUME_MIN_GAIN_BYTES = 256 << 10
# 多线路时单条线路的等待上限
LINE_TIMEOUT_MULTI = 15
# 「直连实测速度慢于最快镜像的多少倍，就让它排到镜像后面」（2026-10-03）。
# 用倍数而不是绝对值，避免一次抖动就把直连永久降权（实测 0.009 vs 0.648 = 72 倍）。
DIRECT_SLOW_RATIO = 2.0
# 某条线路失败后多久再试
# （别设太长：一次偶发失败——比如网络抖动导致 DNS 解析失败——就把最快的线路
#   封掉半小时，反而会让用户只能退到慢线路，这正是"感觉还是很慢"的原因之一）
LINE_FAIL_TTL = 5 * 60
# ⚠️ **直连单独用更长的冷却**（2026-10-03 实测）：5 分钟就解封 ⇒
# 「慢→拉黑→用镜像→解封→又试直连」无限循环，用户感受就是"不稳定"。
# 直连慢/不通通常是**这台机器到 GitHub 的稳定事实**而非抖动。
DIRECT_FAIL_TTL = 60 * 60
# 连续失败几次才把线路临时封掉
LINE_FAIL_THRESHOLD = 2
# **HTTPS 证书不匹配**的线路要封得久一点：它不是"网络抖动"，而是这个网络端对这条线路
# 做了劫持/篡改（或镜像域名失配），同一网络里不会自愈，每次重试都必然失败。
# 2026-10-01 issue #6 实证：反馈者那边 `https://ghproxy.net/` 返回的证书不含 ghproxy.net
# （`Hostname mismatch`）—— 而我这边同一时刻实测它是 200 正常的，所以**不能因此删掉这条线路**，
# 只能在他那种网络下快速跳过。
LINE_CERT_FAIL_TTL = 30 * 60
# 403/429（限流）单独一档：它是**临时**状态，不该跟证书错误一样冷却半小时
# （多角度审查：复用 30 分钟会把很快恢复的镜像错误排除掉）。
LINE_RATE_LIMIT_TTL = 5 * 60

# ── 照 PCL（ModNet.vb `TryBeginThread` / `SourceFail`）补的两条判据 ─────────
#
# ① **有些源不要分片**：PCL 对 `github.com` / `bmclapi` / `pcl2-server` 这类源**强制单线程** ——
#    它们按连接数限流或干脆限速，开多线程只会更容易被拒、总速度还更慢。
#    注意这里比的是**主机名**（精确后缀），所以 `gh.xmly.dev` 这种镜像**不受影响**、照常分片。
NO_SPLIT_HOSTS = (
    "github.com", "githubusercontent.com", "githubassets.com",
    "bmclapi2.bangbang93.com", "pcl2-server", "meloong.com",
    "optifine.net", "momot.rs",
)
# ⚠️⚠️ **香蕉网（GameBanana）于 2026-12-12 从本名单移除**，依据是实测而不是"看起来更合理"：
#   * 2026-10-06 那条结论（4 路分块 0.08 MB/s、慢 15 倍）的前提是**直连且没开加速器**；
#   * 2026-12-12 本机复测（同一个 1019 MB 包，走本地代理），每档跑 6 秒取平均：
#       1 路 0.04 / 2 路 0.04 / 4 路 0.10 / 8 路 0.17 / 16 路 0.25 / **32 路 0.49 MB/s**
#     —— 连接越多越快；而 32 路把整包下完只要 89 秒，单连接每次都断在 30~50%。
#   * 更要紧的是：它只有**一条**线路，而那条线路会中途掐断长连接（300~500 MB / 两分钟），
#     单连接压根下不完大包 —— 禁分块等于把用户钉死在最脆的那条路上。
#   ⇒ 现在香蕉网和其它源一样**允许分片**；快慢不再由"源"决定，而由 `ramp.py` 按实测档位决定
#     （慢就一档一档加连接，加到降速就退回最好那一档）。

# ② **被限流/拒绝要算这条线路自己的账**：PCL 的做法是 `403/429` 就禁用该源
#    （`SourceFail` 里 `(403)`/`(429)` 直接 `SourcesOnce.Remove`）。
#    否则每次下载都要白试一遍被限的线路，用户看到的就是"卡在 0%"。
RATE_LIMIT_MARKERS = ("403", "429", "too many requests", "rate limit", "forbidden")

# 线路成绩缓存（下次优先用快的），只放几 KB，不常驻
LINE_CACHE = "_net/lines.json"
BASE_HEADERS = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}

POLICIES = ("auto", "always", "never")
# 下载线路策略：auto=直连优先，慢/断才切镜像；direct=只直连；mirror=只用镜像
LINE_MODES = ("auto", "direct", "mirror")

Progress = Callable[[int, int], None] | None
Log = Callable[[str], None] | None

# ── 「GitHub 镜像源」：用户明确指定走哪一条（2026-11-18 用户要求）─────────
#
# 用户原话：「另外要加一下 github 镜像表」+ 截图（界面上「选择源」的单选列表：
# 每项一个名字 + 地址、选中的打勾、旁边还有「测试连通性」）。
# 语义：
#   ""        = 自动（沿用原来的"直连优先，慢/断才换镜像"，镜像内部按实测速度排序）
#   "direct"  = 只用直连
#   "<host>"  = 优先用这条镜像（其余线路仍然兜底，免得那条也挂了就彻底下不动）
# 注意它和 `line_mode` 不是一回事：line_mode 决定"要不要用镜像"，这里决定"用哪一条"。
MIRROR_MODES = ("", "direct")


def _known_mirror_names() -> list[str]:
    return [line.name for line in DEFAULT_LINES[1:]]

# 各类型安装包的"首字节签名"，只用来回答一个朴素的问题：**这到底是不是个安装包**。
_PAYLOAD_MAGIC: dict[str, tuple[bytes, ...]] = {
    ".zip": (b"PK\x03\x04", b"PK\x05\x06"),
    ".7z": (b"7z\xbc\xaf\x27\x1c",),
    ".rar": (b"Rar!\x1a\x07\x00", b"Rar!\x1a\x07\x01\x00"),
    ".exe": (b"MZ",),
    ".dll": (b"MZ",),
    ".addon64": (b"MZ",),
    ".addon": (b"MZ",),
}

class Cancelled(Exception):
    """用户主动停下（点了「终止」或「暂停」）—— 不是网络故障，别当失败上报。"""


class HttpStatusError(OSError):
    """线路回了 4xx/5xx（调用方没选择容忍错误码时）。

    带 `code` / `url` / `body`：用例层据此记账，**不需要 import `urllib`**（红线）。
    """

    def __init__(self, code: int, url: str, body: bytes = b"") -> None:
        super().__init__(f"HTTP Error {code}")
        self.code = code
        self.url = url
        self.body = body

# ⚠️ **直连的 TCP 预检**（2026-10-04 实测后加）。
#
# 现场：`github.com` 在**没有加速器**的网络下直连是**连不上**的（实测用真实 IP 直连，
# 20 秒后 `WinError 10060`），而 `github.com` 的页面请求之所以"看起来正常",
# 是因为那台机器开着 Steam++（hosts 把 github.com 指向 127.0.0.1 走它的反代）。
# 关掉加速器后，`DEFAULT_LINES` 里排第一的**直连**每次都要先赔掉十几秒才轮到镜像
# —— 用户看到的就是"下载一直卡着 / 20 秒超时"。
#
# 这条预检把"**连不上**"与"**连得上但慢**"分开：只做一次 TCP 连接（不读数据），
# 连不上就**立刻跳到镜像**，连得上就完全按原来的逻辑走（慢线路照样会被探测到、不会被误杀
# —— 记忆里"最快的镜像反被判死"就是这么来的，不能重蹈）。
DIRECT_TCP_TIMEOUT = 5.0

# 域名解析失败的线路临时跳过多久（秒）。
DNS_DEAD_TTL = 600.0

# 镜像能代理的主机：`github.com`（Release 资产 / 仓库页）与 **`raw.githubusercontent.com`**（raw 文件）。
# ⚠️ 2026-10-04 补（用户：「看看是不是所有下载都接上去了」）：原先只认 `github.com`，
# 于是"角色表 / 乳摇参数 / 公告"这些**走 raw 的请求永远不会换线路** —— 直连一断就整块失败，
# 而镜像其实是支持的（实测 `https://ghproxy.net/https://raw.githubusercontent.com/...` 返回 200）。
# `codeload.github.com`（整仓 tar.gz）与 `objects.githubusercontent.com`（Release 资产的
# 真实落点）同理，一并接上。
MIRRORABLE_HOSTS = (
    "github.com",
    "www.github.com",
    "raw.githubusercontent.com",
    "codeload.github.com",
    "objects.githubusercontent.com",
    # ⚠️ **2026-10-04 补：`release-assets.githubusercontent.com` —— Release 资产的真实落点。**
    #
    # 实测（本机 hosts + DNS）：Steam++（Watt Toolkit）的 hosts 覆盖了
    # `objects.githubusercontent.com`，**却没有覆盖 `release-assets.githubusercontent.com`**
    # （前者解析成 127.0.0.1 走它的反代，后者仍是真实的 185.199.x.x）。而 GitHub 现在把
    # `…/releases/download/…` **302 到这里** —— 于是链路是：
    #   github.com 拿到 302（有加速/镜像时能通）→ 落点这个域名**不在加速规则里**
    #   → 直连 185.199.x → **20 秒连接超时（WinError 10060）**。
    # 这正是"Release 大文件总是超时、而页面请求正常"的机制。
    # 补进来之后，302 之后的 URL 才能被 `_mirrorable()` 认出来、**也去尝试镜像前缀**。
    "release-assets.githubusercontent.com",
    # 老式/备用落点（早期 Release 资产曾走它，留着不吃亏）
    "github-releases.githubusercontent.com",
)
