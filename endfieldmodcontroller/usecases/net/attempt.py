# SPDX-License-Identifier: AGPL-3.0-only
"""**一条**线路上的下载：探测 → 假包判死 → 已存在 → 续传/单连接/试用并发 → 统一校验落位。

顺序只写在这一处（`download_file` 只决定"轮哪条线路"，不重写这里的步骤）。
所有成功路径都必须经过同一个 `finish()` —— 否则"有没有 sha256 校验"会取决于网速。"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from ...messages import msg
from ...net.constants import (
    BOOST_FIRST_THREADS,
    BOOST_FLOOR_MBPS,
    BOOST_KEEP_RATIO,
    BOOST_RAMP_BUDGET_SECONDS,
    BOOST_RAMP_MIN_BYTES,
    BOOST_RAMP_PIECE_BYTES,
    BOOST_RAMP_STEP_SECONDS,
    BOOST_SLOWDOWN_RATIO,
    BOOST_TRIAL_SECONDS,
    DEAD_MBPS,
    LINE_RESUME_ATTEMPTS,
    LINE_RESUME_BACKOFF,
    RESUME_MIN_GAIN_BYTES,
    DownloadReport,
    Line,
    MAX_THREADS,
    MIN_PARALLEL_BYTES,
    PROBE_BYTES,
    PROBE_SECONDS,
    PROBE_TIMEOUT,
    SLOW_MBPS,
    Cancelled,
    Log,
    Progress,
)
from . import gate as _gate
from . import payload as _payload
from . import settle as _settle
from .log import emit
from .ports import Ports as _Ports
from .state import _STATE, _STATE_LOCK

def attempt_line(
    ports: _Ports,
    url: str,
    dest: Path,
    *,
    line: Line,
    log: Log = None,
    progress: Progress = None,
    timeout: int = 60,
    policy: str = "auto",
    expected_size: int = 0,
    expected_sha256: str = "",
    dead_mbps: float = DEAD_MBPS,
    cancel: Callable[[], bool] | None = None,
    alt_urls: list[str] | None = None,      # ★ 多线路动态抢块：其它候选线路的 URL
) -> DownloadReport:
    """在**一条**线路上完成下载；慢/抖时临时上并发。不负责计时汇总与日志收尾。"""
    report = DownloadReport(path=str(dest))
    started = time.time()


    size, supports_range, final_url, head, content_type = ports.http.probe(
        url, timeout=min(timeout, PROBE_TIMEOUT))
    if not size:
        size = expected_size
    # ★ 假包早判（2026-11-07）：镜像返回网页/错误页时**这一步就判死**，
    #   不要等整包下完再让 sha256 来发现（用户实测那次白等了 15 秒）。
    payload_ok, payload_why = _payload.validate_payload(head, content_type, dest.name)
    if not payload_ok:
        emit(log, f"这条线路给的不是安装包：{payload_why} → 直接判死、换下一条")
        raise OSError(payload_why)
    emit(log, f"开始下载 {dest.name}"
             + (f"（{size / 1048576:.1f} MB）" if size else ""))

    # 已经下完（大小一致 **且没有未完成的分块记录**）→ 直接跳过。
    # 有 expected_sha256 时必须**核对内容**才算数：大小一致但内容被换掉的文件
    # 不能当成"已下好"，否则镜像/缓存投毒会直接落位（2026-10-01 修）。
    if (ports.files.is_file(dest) and size and ports.files.stat_size(dest) == size
            and not ports.files.has_partial_parts(dest)):
        if not expected_sha256 or ports.files.sha256_file(dest).lower() == ports.files.norm_sha256(expected_sha256):
            report.bytes = size
            report.seconds = 0.0
            report.reason = "文件已存在且大小一致"
            report.message = "已存在"
            emit(log, "已存在且大小一致，跳过下载")
            return report
        emit(log, "已存在的文件 sha256 与期望不符 → 丢弃并重新下载")
        ports.files.unlink(dest)

    # 一切下载都写"工作文件"，**成功后才落位到目标路径**。
    # 这样任何一条线路失败、任何一次中断都不会破坏已经下到的数据，
    # 换线路 / 重试时还能继续用（之前的写法是直接写目标文件，直连失败那次
    # 就把续传数据截断了，等于白下）。
    # 「已下到的目标文件连它的分块记录一起搬成工作文件」只在接口层实现一次（`net/files.py`），
    # 这里只决定"搬不搬"；以前这段在本函数里是第二份拷贝，改一处就漏一处。
    work = ports.files.work_path(dest)
    ports.files.adopt_existing(dest)

    partial = ports.files.stat_size(work)
    # sidecar 还在 = 上次分块下载没完成。**此时不能只看大小**：块是 seek 写的，
    # 文件大小可能已经等于总量、里面却是空洞。
    incomplete = ports.files.has_partial_parts(work)

    # 断点续传：支持 Range 且已有部分数据（或上次的分块记录还在）
    resume_from = partial if (supports_range and size and 0 < partial < size) else 0
    if incomplete and supports_range and size:
        resume_from = partial
    if resume_from and size:
        emit(log, f"发现未下载完的数据（{partial // 1048576} MB / {size // 1048576} MB），"
                  f"{'按上次的分块记录' if incomplete else '从断点'}继续")
        report.resumed_from = partial

    def finish(work_path: Path) -> None:
        """校验通过后把工作文件落位到目标路径。

        **所有成功路径都必须经过这里。** sha256 校验原先写在函数末尾，而
        单连接 / 断点续传 / 文件已存在这几条分支都在前面 return 了 ——
        等于"有没有校验"取决于网速（2026-10-01 实测：单连接路径期望值与实际
        哈希完全不同也照样报成功）。现在把校验收口到落位之前，任何一条路径
        都无法绕过。
        """
        # ⚠️ 2026-11-07：工作文件可能在收尾前被删（杀软隔离 / 并发清理）。
        # 直接走 sha256_file 只会抛一个光秃秃的 ENOENT，看不出发生了什么。
        if not ports.files.is_file(work_path):
            ports.files.clear_parts(work_path)
            raise OSError(msg("download.workfile_vanished_before_move",
                              name=work_path.name))
        if expected_sha256:
            actual = ports.files.sha256_file(work_path).lower()
            expected = ports.files.norm_sha256(expected_sha256)
            if actual != expected:
                # 内容不符：连同工作文件与分块记录一起丢弃，
                # 否则下一次续传会把这份错误内容当成"已下好的部分"。
                ports.files.clear_parts(work_path)
                ports.files.unlink(work_path)
                raise OSError(msg("download.sha256_mismatch_discarded",
                                  expected=expected[:12], actual=actual[:12]))
        ports.files.clear_parts(work_path)
        ports.files.replace(work_path, dest)

    def _progress_bytes() -> int:
        """这次下载**到底已经有多少字节**（三种账合起来，爬坡/续传都读它）。

        * 分块下载：已完成块 + 未完成块里已落盘的那一段（done_bytes）；
        * 单连接/探测：它们是**顺序写**的，没有分块记录，只能看文件长度；
        * 块**全部**下完时 download_parallel 会清掉分块记录 ⇒ done_bytes 回来是 0，
          这时必须认"文件长度到了就是下完了"，否则爬坡会把"刚下完"误读成"掉速到 0"
          （2026-12-12 本地实测踩到：40 MB 的包 2 路就跑完，却打出「2 路反而慢 0.00 MB/s」）。
        """
        got = ports.files.done_bytes(work, size)
        actual = ports.files.stat_size(work)
        if size and actual >= size:
            return int(size)              # 长度到齐 = 下完了（分块记录可能已被清掉）
        if not ports.files.has_partial_parts(work):
            got = max(got, actual)        # 没有分块记录 ⇒ 这些字节是顺序写下去的
        return int(min(got, size)) if size else int(got)

    def _sequential_with_resume() -> int:
        """单连接把剩下的下完，**中途断了就接着下**（2026-12-12 用户要求）。

        现场：香蕉网唯一线路会在 300~500 MB 处掐断长连接，旧代码一次 `break` 就当整单失败、
        并且外层会删半成品 ⇒ 每次都从 0 重来，1 GB 的包永远下不完。
        这里只在**同一条线路上**续传（工作文件与分块记录都保留），每次至少要多下
        `RESUME_MIN_GAIN_BYTES`，否则视为"这条线路真的不通"，把重试早点交回上层换线路。

        ⚠️ 起点一律现量工作文件长度（探测段可能刚截断重写过它），不要拿进函数时的快照算。
        """
        for round_no in range(LINE_RESUME_ATTEMPTS + 1):
            have = int(ports.files.stat_size(work)) if supports_range else 0
            written, stalled, note = ports.transfers.download_sequential(
                url, work, offset=have, total=size, timeout=timeout,
                progress=progress, log=log, cancel=cancel)
            total_written = have + written
            if not size or total_written >= size:
                return total_written
            if round_no >= LINE_RESUME_ATTEMPTS:
                break
            # 服务器不支持 Range ⇒ 续传只能从 0 重来，再试一遍没有意义，直接交给上层换线路
            if not supports_range:
                break
            if written < RESUME_MIN_GAIN_BYTES:
                emit(log, f"这条线路又断了（本轮只多下 {written / 1048576:.2f} MB）"
                          f"→ 不再在它身上试，交回上层换线路")
                break
            backoff = LINE_RESUME_BACKOFF[min(round_no, len(LINE_RESUME_BACKOFF) - 1)]
            emit(log, f"连接中断，已下 {total_written / 1048576:.0f} MB / {size // 1048576} MB"
                      f" → {backoff:g} 秒后从断点接着下（第 {round_no + 1}/{LINE_RESUME_ATTEMPTS} 次）")
            time.sleep(backoff)
        return total_written

    def _ramp_parallel() -> int:
        """**一档一档加并发**，直到某档变慢就退回最好那一档（2026-12-12 用户要求）。

        「自动模式和强制并发模式下，如果香蕉网很慢，就尝试慢慢增加并发数，直到降速就回退到最高速的并发」。
        所以这里不预设"这个源该几路"：从 `BOOST_FIRST_THREADS` 起逐档翻倍，每档跑
        `BOOST_RAMP_STEP_SECONDS` 秒，拿**这一档的实测速度**和目前最好的一档比；
        掉到 `BOOST_SLOWDOWN_RATIO` 以下就算降速 —— 用最好那一档把剩下的下完。
        （块规划由 `download_parallel` 保证兼容：每档都用同一套块大小公式，换档不会重下。）
        """
        best_threads = 1
        best_mbps = float(report.probe_mbps or 0.0)
        started_at = time.time()
        candidate = min(MAX_THREADS, int(BOOST_FIRST_THREADS))
        while candidate > best_threads:
            if time.time() - started_at > BOOST_RAMP_BUDGET_SECONDS:
                emit(log, f"试档位到时间上限（{BOOST_RAMP_BUDGET_SECONDS:.0f}s）"
                          f"→ 用目前最好的 {best_threads} 路把剩下的下完")
                break
            done_now = _progress_bytes()
            if done_now >= size:
                return done_now
            emit(log, f"试 {candidate} 路并发（目前最好 {best_threads} 路 / {best_mbps:.2f} MB/s）")
            step_started = time.time()
            # ⚠️⚠️ **这一档必须能被"到点"打断**（2026-12-12 实测踩到）：只给 max_seconds
            # 只是"不再提交新块"，已经在跑的那些（慢链路上每块几十秒、还要重试 4 次）
            # 会把一档拖成好几分钟 —— 用户看到的就是"试 2 路"之后再没动静。
            # 所以这里额外拿一个**到点就返回 True 的 cancel**：DownloadParallel 会干净地停下，
            # 已读到的字节也会落盘（块内续传那段逻辑），下次换档接着下，不白读。
            step_end = step_started + BOOST_RAMP_STEP_SECONDS
            timed_out = {"hit": False}

            def _step_cancel() -> bool:
                if cancel and cancel():
                    return True                 # 用户点的暂停/终止：照常抛上去
                if time.time() > step_end:
                    timed_out["hit"] = True
                    return True
                return False

            try:
                report.retries += ports.transfers.download_parallel(
                    url, work, size=size, start=done_now, threads=candidate,
                    # 这一档的块要小到"这段时间里能看出快慢"（默认块在 2 路时能到 130 MB）
                    chunk=BOOST_RAMP_PIECE_BYTES,
                    timeout=timeout, progress=progress, log=log,
                    max_seconds=BOOST_RAMP_STEP_SECONDS, cancel=_step_cancel)
            except Cancelled:
                if not timed_out["hit"]:
                    raise                       # 用户真的在停：原样抛
            done_after = _progress_bytes()
            step_seconds = max(time.time() - step_started, 1e-6)
            gained = max(done_after - done_now, 0)
            if done_after >= size:
                return done_after
            step_mbps = ports.pacing.mbps(gained, step_seconds)
            if step_mbps > best_mbps:
                emit(log, f"{candidate} 路更快（{step_mbps:.2f} MB/s ＞ {best_mbps:.2f}）→ 再加一档")
                best_threads, best_mbps = candidate, step_mbps
                candidate = min(MAX_THREADS, max(candidate * 2, candidate + 1))
                continue
            emit(log, f"{candidate} 路反而慢（{step_mbps:.2f} MB/s ＜ {best_mbps:.2f}）"
                      f"→ 退回 {best_threads} 路把剩下的下完")
            break
        report.threads = best_threads
        done_now = _progress_bytes()
        if done_now < size:
            report.retries += ports.transfers.download_parallel(
                url, work, size=size, start=done_now, threads=best_threads,
                timeout=timeout, progress=progress, log=log, cancel=cancel)
        return int(ports.files.stat_size(work))

    try:
        # 断点续传优先：直接用分块把缺的补齐（哪怕设置里关了加速也续，否则前面的白下）
        # ⚠️ 续传分支**也要**遵守"这个源不许分片"（多角度审查抓到：原先只在小文件分支判了
        #    `_may_parallel`，续传路径直接进并发，于是 github.com 这类限流源在续传时照样开多连接）。
        # ⚠️ 续传分支**仍按源层面判**（`_may_parallel`）：没有 token 的直连不许自己开多连接
        # —— 用户 2026-10-05：「**抢块不包含直连**」。
        if ((incomplete or resume_from) and supports_range and size
                and policy != "never" and _gate._may_parallel(url)):
            threads = ports.pacing.recommended_threads(size)
            report.boosted = True
            report.threads = threads
            report.reason = (f"断点续传：{size // 1048576} MB 中已下 {partial // 1048576} MB，"
                             f"用 {threads} 连接补齐剩余")
            emit(log, report.reason)
            with _STATE_LOCK:
                _STATE["active"] = int(_STATE.get("active") or 0) + 1
            try:
                report.retries = ports.transfers.download_parallel(
                    url, work, size=size, start=resume_from, threads=threads,
                    timeout=timeout, progress=progress, log=log, cancel=cancel,
                    alt_urls=alt_urls)
            finally:
                with _STATE_LOCK:
                    _STATE["active"] = max(0, int(_STATE.get("active") or 0) - 1)
            report.bytes = ports.files.stat_size(work)
            if report.bytes != size:
                raise OSError(msg("download.incomplete_bytes",
                                  actual=report.bytes, expected=size))
            finish(work)
            report.message = "完成（断点续传）"
            _settle._set_speed(ports, report, started)
            return report

        # 小文件 / 不支持 Range / 明确不要加速 → 老老实实单连接
        # PCL 的 `TryBeginThread` 里对 github.com 这类源直接 Return Nothing（不分片）——
        # 它们按连接数限流，分片只会更容易被拒。
        # ⚠️ 续传 + **没有 token 的直连**：不许直连并发（抢块不含直连），但已知它慢时也不该
        # 在这儿单连接慢慢磨 —— **放弃这条线路**，让 `download()` 换到镜像去抢块。
        # 消息里带"低于…可用线"，与探测判死那句同格式：外层据此认出"是慢直连被跳过"，
        # 好在所有线路都不如它时回它兜底。
        last_mbps = _gate._direct_last_mbps(ports, url)
        if ((incomplete or resume_from) and supports_range and size
                and policy != "never" and not _gate._may_parallel(url)
                and 0 < last_mbps < SLOW_MBPS):
            raise OSError(msg("download.slow_direct_no_token",
                              mbps=last_mbps, slow=SLOW_MBPS))

        # ⚠️⚠️ **不再在这里用 `_may_parallel` 一票否决**（2026-10-05 用户要求：
        # 「只要直连不达到单片 1.5MB/s，而且没有 ghtoken，就直接进动态抢块测试，
        #  如果抢块比直连快就继续，比直连慢就恢复直连」）。
        # 真实 GitHub 直连在没有 token 时该不该并发，要看**实测速度** —— 慢到 `SLOW_MBPS`
        # 以下就进抢块试用，那必须等下面的单连接探测拿到速度才能判。所以这里只留与速度无关的几条。
        if not supports_range or (size and size < MIN_PARALLEL_BYTES) or policy == "never":
            reason = ("服务器不支持 Range" if not supports_range else
                      "文件较小，不值得并发" if size and size < MIN_PARALLEL_BYTES else
                      "已按设置关闭加速")
            report.reason = reason
            # ⚠️ 这里**不再是一次单连接**：断了就在同一条线路上从断点接着下
            #（香蕉网唯一线路会掐长连接，只试一次等于永远下不完 —— 2026-12-12 用户实测）。
            total_written = _sequential_with_resume()
            report.bytes = total_written
            if size and total_written != size:
                raise OSError(msg("download.incomplete_bytes",
                                  actual=total_written, expected=size))
            report.ok = True
            report.message = "完成"
            finish(work)
            _settle._set_speed(ports, report, started)
            return report

        # ① 单连接探测：先下 PROBE_BYTES / PROBE_SECONDS 看看这条链路到底行不行
        #
        # ⚠️⚠️ **测速的秒表必须从"开始读数据"起算**（2026-12-12 修）：原来用的是
        # `time.time() - started`，而 `started` 在函数最开头就取了 —— 它把上面的
        # `probe()`（建连 + 首字节，最长 PROBE_TIMEOUT=8s）也算进了分母，
        # 于是同一个连接会被报成 0.02 MB/s，而它真实能跑 3.6 MB/s。
        # 实测现场：探测报 0.02 → 被判定"极慢"；随后单连接 103 秒下到 377 MB（3.6 MB/s）。
        # 探测值偏低会同时坑两件事：判死门槛误杀、爬坡起档速度算错。
        probe_target = PROBE_BYTES if size > MIN_PARALLEL_BYTES else size
        probe_started = time.time()
        written, stalled, note = ports.transfers.download_sequential(
            url, work, total=size, timeout=timeout, progress=progress, log=log,
            stop_after=probe_target, deadline_seconds=PROBE_SECONDS, cancel=cancel)
        probe_seconds = max(time.time() - probe_started, 1e-6)
        report.probe_mbps = ports.pacing.mbps(written, probe_seconds)
        # 探测**极慢**就放弃这条线路，别硬起并发死磕：实测直连 0.05 MB/s 时上了 17 个连接，
        # 每块重试 4 次全失败，白耗 83 秒；换到 gh.xmly.dev 后 3.5 秒就下完了剩下的 26 MB。
        #
        # `dead_mbps` 由调用方覆盖（用户 2026-10-02：「这个限速感觉有点高了」）——
        # GitHub 组件那边有镜像可换，用默认 0.3 让"极慢的直连"尽早换线路是对的；
        # 而 Mod 下载（香蕉网之类**没有镜像**的站点）宁可慢也不该直接判死，所以传更宽松的值。
        # `policy="always"`（并行加速）下**根本不判这条**。阈值在函数开头已归一化。
        if report.probe_mbps < dead_mbps and policy != "always":
            raise OSError(msg("download.probe_too_slow",
                              mbps=report.probe_mbps, dead=dead_mbps))
        slow = report.probe_mbps < SLOW_MBPS
        # ⚠️⚠️ **2026-10-03 拆掉"太慢就不许并发"这道门槛**。
        #
        # 原先这里是 `too_slow_to_boost = 0 < probe_mbps < BOOST_FLOOR_MBPS(0.1)` ——
        # 探测低于 0.1 MB/s 就把并发压回单连接。它当时的依据是一次实测
        #（"探测 0.036 时单连接 0.229、8 连接 0.174，并发反而慢 24%"）。
        #
        # **但今天无 VPN 直连香蕉网的三组对照结论正好相反**：
        #     单连接   0.008 MB/s
        #     4 连接   0.034 MB/s   （快 4.3 倍）
        #     16 连接  0.104 MB/s   （快 13 倍）—— 16 条连接全部拿到数据，没被限流拒连
        # **恰恰是最慢的线路上并发收益最大**，而这道门槛正好把最该用并发的场景排除了。
        #
        # 现在：**极慢线路也照样上并发**，去留完全交给下面的**试用窗口**决定 ——
        # 上并发先跑 BOOST_TRIAL_SECONDS 秒，拿实测速度与单连接探测值比，
        # 不划算就切回单连接（那套逻辑本来就在，比一个静态阈值可靠得多）。
        # 只把线程数按探测速度收敛一点：极慢时别一上来就 20 条连接。
        # ⚠️⚠️ **`threads` 必须在任何分支之前就有值**（2026-10-03 又踩一次）：
        # 下面那块"极慢线路也照样上并发"的代码会 `threads = max(12, min(threads, ...))`
        # —— 而 `threads` 原本要到更下面（真正要并发时）才赋值。
        # 以前 `DEAD_MBPS=0.3` 总能把慢线路判死、走不到那段，所以一直没暴露；
        # 阈值降到 0.02 后判死不再触发，当场 `UnboundLocalError: threads`。
        # （这个坑 2026-10-02 因为 `policy="always"` 跳过探测段踩过一次，同因。）
        if not size:
            threads = ports.pacing.recommended_threads(0)
        else:
            threads = ports.pacing.recommended_threads(max(size - written, 1))

        # ⚠️ **别把线程数压太低**（2026-10-03 两组实测的教训）：
        #   * 无 VPN：单连接 0.008 → 4 连接 0.034 → **16 连接 0.104**（13 倍）
        #   * 开 VPN：单连接 0.129 → 4 连接 0.090（**反而慢**）→ **16 连接 0.641**（5 倍）
        # 两次都是"4 条不够、16 条才吃满"。所以慢线路也把线程数抬到 12 起步
        #（MAX_THREADS 是上限，块大小会按线程数自适应，不会切碎）。
        #
        # ⚠️ 2026-11-07：这里原来**先打一行「仍用 12 连接试」**，而下面 ② 又把线程数
        # 重新算成 ports.pacing.recommended_threads(...)（实测打出 8）—— 用户看到"12 连接"紧跟
        # "8 连接"两个数字，根本不知道到底几条。现在这里只调数值、不报数，
        # 只在最终定下来之后打**一行**（见 ② 里那句）。
        # ★ **这一刻允不允许并发**（用户 2026-10-05 的规则，判据都在 `_parallel_gate` 里）：
        # 没有 token 的真实 GitHub 直连，只有慢到 `SLOW_MBPS` 以下才放行进抢块试用。
        gate, gate_note = _gate._parallel_gate(url, report.probe_mbps, policy)
        need_boost = policy == "always" or (gate and (slow or stalled))
        if gate and need_boost:
            emit(log, f"决定启用并发抢块：{gate_note}")

        if not need_boost:
            # 两种情形都走这里：链路够快（不折腾），或这个源此刻不许并发
            report.reason = (f"单连接 {report.probe_mbps:.2f} MB/s（够快，不启用加速）"
                             if gate else
                             f"单连接 {report.probe_mbps:.2f} MB/s（{gate_note}）")
            emit(log, report.reason)
            # 同样走"断了就接着下"：探测段已经下进工作文件（`partial`/`written` 都是它的字节数）
            report.bytes = _sequential_with_resume()
            if size and report.bytes != size:
                raise OSError(msg("download.incomplete_bytes",
                                  actual=report.bytes, expected=size))
            report.message = "完成"
            finish(work)
            _settle._set_speed(ports, report, started)
            return report

        # ② 慢/抖 → 并发分块（真正的"加速"）。
        # ⚠️ 2026-12-12 起**不再"只试一档 12 秒就定生死"**：用户要求"慢就慢慢加连接，
        # 加到降速就退回最高速那一档"，所以交给 `_ramp_parallel` 一档一档试（2 → 4 → 8 …），
        # 每档拿实测速度跟目前最好那档比，掉到 BOOST_SLOWDOWN_RATIO 以下就退回去。
        # 旧逻辑（先试 12 秒、不如单连接就切回单连接）保留在下面的注释里作为历史依据：
        # 实测过 8 连接反而比单连接慢 24%（2026-10-02 用户：「应该动态，慢就并发，更慢就切回来」）。
        threads = ports.pacing.recommended_threads(size - written)
        # 极慢线路上别一上来就 20 条连接（爬坡本来就从 2 路起，这里只是把上限收敛一点）
        if 0 < report.probe_mbps < BOOST_FLOOR_MBPS:
            threads = max(BOOST_FIRST_THREADS, min(threads, MAX_THREADS))
        report.boosted = True
        report.threads = threads
        report.resumed_from = written
        report.reason = (
            f"探测速度 {report.probe_mbps:.2f} MB/s（低于 {SLOW_MBPS} MB/s 阈值）→ 逐档加并发，降速就退回"
            if slow else
            (f"单连接中断 → 逐档加并发续传，降速就退回" if stalled else
             f"已按设置强制启用并发（逐档加到降速为止）")
        )
        emit(log, report.reason)
        with _STATE_LOCK:
            _STATE["active"] = int(_STATE.get("active") or 0) + 1
        try:
            # 小包不值得爬坡：试档位的时间比下载本身还长
            if size and size < BOOST_RAMP_MIN_BYTES:
                report.threads = threads
                report.retries = ports.transfers.download_parallel(
                    url, work, size=size, start=written, threads=threads,
                    timeout=timeout, progress=progress, log=log, cancel=cancel,
                    alt_urls=alt_urls, expected_mbps=float(report.probe_mbps or 0.0))
            else:
                _ramp_parallel()
        finally:
            with _STATE_LOCK:
                _STATE["active"] = max(0, int(_STATE.get("active") or 0) - 1)
        report.bytes = ports.files.stat_size(work)
        if size and report.bytes != size:
            raise OSError(msg("download.incomplete_bytes",
                              actual=report.bytes, expected=size))
        finish(work)
        report.message = "完成（并发加速）"
    except (OSError, TimeoutError) as exc:
        report.ok = False
        report.message = str(exc)
        # 失败时**保留工作文件**：下次同一条线路（或换线路）还能接着下
        report.bytes = ports.files.stat_size(work)
        _settle._set_speed(ports, report, started)
        return report

    # 校验已经在 finish() 里统一完成（所有成功路径都经过它），
    # 这里不再对同一个文件重复哈希一遍。
    _settle._set_speed(ports, report, started)
    return report