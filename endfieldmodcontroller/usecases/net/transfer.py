# SPDX-License-Identifier: AGPL-3.0-only
"""**多线路**下载：哪一个目标文件、按什么顺序试哪几条线路、失败怎么记账与回退。

两条用户规则落在这里：① 同一个目标文件串行化（撞车就明确拒绝，不共写临时文件）；
② 没有 token 的慢直连先换镜像去抢块，抢完不如直连就**回直连单连接**下完。"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

from ...messages import msg
from ...net.constants import (
    DEAD_MBPS,
    DIRECT,
    DIRECT_TCP_TIMEOUT,
    DNS_DEAD_TTL,
    DownloadReport,
    LINE_MODES,
    LINE_RATE_LIMIT_TTL,
    LINE_TIMEOUT_MULTI,
    POLICIES,
    SLOW_MBPS,
    Log,
    Progress,
)
from . import attempt as _attempt
from . import gate as _gate
from . import lines as _lines
from . import settle as _settle
from . import state as _state
from .log import emit
from .ports import Ports as _Ports
from .state import _DNS_DEAD

def download(ports: _Ports, url: str, dest: Path, **kwargs: Any) -> "DownloadReport":
    """下载一个文件（完整说明见 `_download_impl`）。

    ★ 2026-11-28 加：**同一个目标文件的下载串行化**。用户日志实测（`changescreens_183.zip`
    那次一键更新）：两个流程同时下 `ReShade_Setup_6.8.0_Addon.exe`，两者共用同一个
    `…exe.mcdownload` 与 `.mcparts`，于是互相删/覆盖，分块报「工作文件在下载过程中不见了
    （…mcdownload）」。拿不到锁就**明确拒绝**：两个任务共写一个分块临时文件可能写出
    长度正确、内容却带空洞的坏包，这个风险比"这一份让别人下"严重得多。
    （拒绝只在真正撞车时发生；上层重试时对方多半已经下完，直接命中缓存。）
    """
    target = Path(dest)
    lock = ports.files.destination_lock(target)
    if not lock.acquire(blocking=False):
        raise OSError(msg("download.destination_busy"))
    try:
        return download_file(ports, url, target, **kwargs)
    finally:
        lock.release()


def download_file(
    ports: _Ports,
    url: str,
    dest: Path,
    *,
    log: Log = None,
    progress: Progress = None,
    timeout: int = 60,
    policy: str = "",
    force_boost: bool = False,
    expected_size: int = 0,
    expected_sha256: str = "",
    line_mode: str = "",
    dead_mbps: float | None = None,
    cancel: Callable[[], bool] | None = None,
) -> DownloadReport:
    """下载一个文件；慢/抖时**临时**启用并发分块，直连不通时**临时**换镜像线路。

    三件事都是按需的、用完即放的：并发线程池在函数内销毁，镜像只是本次替换 URL，
    不装证书、不改 hosts、不起代理、也没有后台线程残留。

    policy:    auto（默认，慢才并发）/ always（直接并发）/ never（只单连接）
    line_mode: auto（直连优先，慢/断才切镜像）/ direct（只直连）/ mirror（只用镜像）
    """
    policy = (policy or _state.get_policy() or "auto").lower()
    if policy not in POLICIES:
        policy = "auto"
    if force_boost:
        policy = "always"
    mode = (line_mode or _state.get_line_mode() or "auto").lower()
    if mode not in LINE_MODES:
        mode = "auto"
    # 「低于这个速度就放弃这条线路」的阈值在这里先归一化 —— **必须在任何分支之前**，
    # 因为 `policy="always"`（强制并发）会跳过下面整段探测逻辑，那里面才赋值的话
    # 就会 UnboundLocalError（2026-10-02 当场踩到）。
    dead_mbps = DEAD_MBPS if dead_mbps is None else max(0.0, float(dead_mbps))

    # 建目标目录属于「怎么动手」：接口层的 prepare_target 就干这件事，这里不自己动手。
    dest = ports.files.prepare_target(dest)
    lines = _lines.resolve_lines(ports, url, mode)
    started = time.time()
    errors: list[str] = []

    # ★ 速度的**全局出口**（2026-10-04）：不管调用方给不给 progress，都记一份全局速度。
    # 起因：一键启动那条路（`launcher.launch`）没传 byte_progress ⇒ 依赖页速度卡一直横线。
    # 在这里统一采样，任何下载路径（一键启动 / 安装组件 / Mod 下载）都能被 UI 读到。
    def _tracked(done: int, total: int) -> None:
        _state._note_speed(done, total)
        if progress:
            progress(done, total)

    # ★ 多线路动态抢块（2026-10-04 落地）：把其它候选线路的 URL 交给**第一条**线路的
    # 并发分块去共用 —— 实测比"单线路内并发"快 47%，而"每条线路各下自己那段"（静态等分）
    # 反而更慢（0.508 vs 0.664）。只给第一条：后面几条是它失败后的兜底，走原逻辑。
    # ★ 「慢直连去抢块、抢块不如直连就回直连」（用户 2026-10-05 原话：
    #   「只要直连不达到单片 1.5MB/s，而且没有 ghtoken，就直接进动态抢块测试，
    #     如果抢块比直连快就继续，比直连慢就恢复直连」＋「**抢块不包含直连**」）。
    #   `multi_alt` 一直就是"镜像线路池"、**不含直连** ✓；这里补的是两个新判据：
    #   ① 无 token 的直连把判死门槛提到 `SLOW_MBPS` —— 慢就直接换线路去抢块；
    #   ② 后面的线路以"直连实测速度"为下限 —— 抢块不如直连快就判死，最后回直连单连接。
    direct_probe_mbps = 0.0        # 直连实测速度（给后面的线路当门槛）
    slow_direct_skipped = False    # 直连因"太慢"被跳过 → 最后要回它兜底
    no_token = not _state.ensure_token(ports)
    multi_alt = [line.apply(url) for line in lines[1:] if line is not DIRECT]
    if len(multi_alt) >= 1:
        # ⚠️ 措辞必须精确（2026-11-07 用户被自己的日志绕晕过）：这里说的是
        # **抢块池里有哪些镜像**，而直连仍会按顺序先做单连接尝试 —— 所以不能写
        # 「已启用…不含直连」，紧接着又打一行「尝试线路：直连」，看起来自相矛盾。
        emit(log, "备用镜像抢块池（**不含直连**，后面真开抢块时才会加入）： "
                  + "、".join(f"{line.name}" for line in lines[1:])
                  + "（谁空谁领，连挂两次的线路本次淘汰）")

    for index, line in enumerate(lines):
        if len(lines) > 1:
            emit(log, f"尝试线路：{line.name}")
        # ⚠️ **直连先做一次 TCP 预检**（2026-10-04 实测后加）：连不上就立刻换镜像，
        # 不要白赔十几秒。只在多线路时做 —— `mode=direct` 是用户明确要直连，不许替他跳。
        # 判据是"连不上"，不是"慢"，所以不会误杀可用的慢直连（见 `_tcp_reachable` 的说明）。
        if line is DIRECT and len(lines) > 1 and not ports.http.tcp_reachable(url):
            message = f"直连不可达（{DIRECT_TCP_TIMEOUT:g}s 内连不上 {ports.environment.host_of(url)}）"
            emit(log, f"{message} → 直接换镜像线路，不再等超时")
            ports.lines.remember_line(line.name, False, 0.0)
            errors.append(f"{line.name}: {message}")
            continue
        # 多线路时单条线路的等待要短，坏线路要快速跳过
        line_timeout = timeout if len(lines) == 1 else min(timeout, LINE_TIMEOUT_MULTI)
        # ★ 这一条线路的"判死门槛"
        line_dead = dead_mbps
        if line is DIRECT and len(lines) > 1:
            # 有备用镜像时，直连实测低于 SLOW_MBPS 就换镜像（有没有 token 都一样；
            # 以前只有无 token 才换，结果有 token 的慢直连会一直磨到完，镜像站根本不用）。
            line_dead = max(dead_mbps, SLOW_MBPS)
        elif direct_probe_mbps > 0:
            # **抢块不如直连快就恢复直连**：拿直连实测速度当门槛，后面的线路连这个都达不到
            # 就判死 → 换下一条 → 都不行时由循环外的兜底回直连单连接。
            line_dead = max(dead_mbps, direct_probe_mbps)
        report = _attempt.attempt_line(ports, 
            line.apply(url), dest, line=line,
            alt_urls=multi_alt if index == 0 and multi_alt else None,
            log=log, progress=_tracked, timeout=line_timeout, policy=policy,
            expected_size=expected_size, expected_sha256=expected_sha256,
            dead_mbps=line_dead, cancel=cancel,
        )
        if report.ok:
            ports.lines.remember_line(line.name, True, report.mbps)
            if line is not DIRECT:
                emit(log, f"直连不通，已临时改用镜像线路 {line.name}"
                          f"（第三方中转，仅用于公开文件，下载后会校验完整性）")
                report.reason = f"{report.reason}；经镜像线路 {line.name}".strip("；")
            report.line = line.name
            _settle._set_speed(ports, report, started)
            return report
        # 只有"这条线路自己的问题"才算它的账：DNS 解析失败 / 网络不可达属于**全网故障**
        # （所有线路都会一样），记进去只会把最快的好线路冤枉地封掉 —— 实测踩过：
        # gh.xmly.dev 因一次 DNS 抖动被跳过，结果只能退到最慢的那条（0.26 MB/s）。
        message = str(report.message)
        network_wide = ("getaddrinfo" in message or "Name or service not known" in message
                        or "No address associated" in message)
        # **HTTPS 证书不匹配**：这条线路在这个网络下被劫持/域名失配，是确定性失败，
        # 一次就该跳过（否则每次下载都要白试一遍）。2026-10-01 issue #6 实证。
        cert_error = ("CERTIFICATE_VERIFY_FAILED" in message
                      or "certificate verify failed" in message.lower())
        # 被 403/429 拒绝也是**确定性失败**：PCL（`SourceFail`）就直接把源禁用掉。
        # ⚠️ 但冷却用**限流专用的 5 分钟**（`LINE_RATE_LIMIT_TTL`），不要复用证书错误那个
        # 30 分钟 —— 限流会自己恢复，停半小时等于白瞎一条好线路（2026-10-04 修）。
        rate_limited = _gate._looks_rate_limited(message)
        if rate_limited and not cert_error:
            emit(log, f"（{line.name} 返回 403/429 —— 这条线路在限流或拒绝访问，"
                      f"本次先跳过它 {int(LINE_RATE_LIMIT_TTL / 60)} 分钟，换个线路继续）")
        if network_wide:
            # ⚠️ 2026-10-04：**不再只是"不计入失败"** —— 那样域名已经没了的线路会永远
            # 排在候选里被反复白试（用户实测日志：一秒刷十几遍「gh.xmly.dev 失败」）。
            # 现在给它一个短冷却，到点自动放行；真正的临时抖动代价只是 10 分钟不试这条。
            _DNS_DEAD[line.name] = time.time() + DNS_DEAD_TTL
            emit(log, f"（{line.name} 这次解析不了域名 —— 已临时跳过它 {int(DNS_DEAD_TTL / 60)} 分钟，"
                      f"先换其它线路继续；域名要是真没了，它不会再拖慢每一次下载）")
        else:
            ports.lines.remember_line(line.name, False, 0.0, cert_error=cert_error, rate_limited=rate_limited)
        errors.append(f"{line.name}: {report.message}")
        emit(log, f"线路 {line.name} 失败：{report.message}")
        if line is DIRECT:
            # 记下直连实测速度：后面的镜像线路要拿它当"至少得比这个快"的门槛；
            # 同时记住"直连是因为太慢被跳过的"，好在最后回它兜底。
            probe = float(getattr(report, "probe_mbps", 0) or 0)
            if probe > 0:
                direct_probe_mbps = probe
            if "低于" in message and "可用线" in message:
                slow_direct_skipped = True
        if cert_error:
            emit(log, f"（{line.name} 的 HTTPS 证书与你当前网络返回的不符 —— 常见于加速器/运营商"
                      f"劫持镜像域名；已临时跳过这条线路，不影响其它线路）")
        # **不动 dest**：目标文件要么是上一次下载好的完整文件，要么是用户自己的
        # 文件 —— 一条线路失败不代表它该被删（2026-10-01 修：原实现会 unlink 它，
        # 等于"这条线路不通就把你已下好的东西删了"）。半成品始终在 work 文件里，
        # 且只有 finish() 校验通过后才会原子落位到 dest。

    # ★ **抢块都没比直连快 ⇒ 回直连、用单连接把它下完**（用户 2026-10-05：
    # 「如果抢块比直连快就继续，**比直连慢就恢复直连**」）。直连慢，但我们没别的选择。
    # 用 `policy="never"` + `dead_mbps=0`：强制单连接、且不再因慢判死自己。
    if slow_direct_skipped and any(line is DIRECT for line in lines):
        emit(log, f"各线路都没比直连快（直连实测 {direct_probe_mbps:.2f} MB/s）→ 回到直连、"
                  f"用**单连接**下完（不并发：没有 token 时直连开多连接只会撞 GitHub 限流）")
        try:
            fallback_policy = "never" if no_token else policy
            fallback = _attempt.attempt_line(ports, 
                url, dest, line=DIRECT, log=log, progress=_tracked, timeout=timeout,
                policy=fallback_policy, expected_size=expected_size,
                expected_sha256=expected_sha256, dead_mbps=0.0, cancel=cancel,
            )
        except Exception as exc:  # noqa: BLE001
            fallback = DownloadReport(path=str(dest), ok=False, message=str(exc))
        if fallback.ok:
            fallback.line = DIRECT.name
            fallback.reason = f"{fallback.reason}；抢块不如直连，已回直连单连接".strip("；")
            ports.lines.remember_line(DIRECT.name, True, fallback.mbps)
            _settle._set_speed(ports, fallback, started)
            return fallback
        errors.append(f"{DIRECT.name}(回退): {fallback.message}")

    report = DownloadReport(
        ok=False, path=str(dest),
        message="所有线路都失败 → " + "；".join(errors),
    )
    report.seconds = time.time() - started
    emit(log, f"下载失败：{report.message}")
    _settle._emit_finish(report)
    return report
