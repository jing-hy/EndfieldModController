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
    # 探测连接本身没拿到任何响应（超时/断线）：不要带着 size=0、support_range=False 往下走 ——
    # 单连接分支会以 "wb" 重写工作文件，把上次已下到的半成品直接截断丢掉。
    # 这里如实报这条线路探测失败，让外层换线路，已有半成品原样保留。
    if not size and not supports_range and not head and not content_type:
        report.ok = False
        report.message = msg("download.probe_unreachable")
        report.bytes = ports.files.stat_size(ports.files.work_path(dest))
        _settle._set_speed(ports, report, started)
        return report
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
        # 小文件 / 不支持 Range / 明确不要加速 → 单连接（断了也在同一条线路上接着下）
        if not supports_range or (size and size < MIN_PARALLEL_BYTES) or policy == "never":
            reason = ("服务器不支持 Range" if not supports_range else
                      "文件较小，不值得并发" if size and size < MIN_PARALLEL_BYTES else
                      "已按设置关闭加速")
            report.reason = reason
            # 不能续传时也不要先把旧的半成品截掉：先挪到 .keep，新下载失败就放回去。
            keep = work.with_name(work.name + ".keep")
            had_old = (not supports_range and ports.files.is_file(work)
                       and ports.files.stat_size(work) > 0)
            if had_old:
                try:
                    ports.files.replace(work, keep)
                except OSError:
                    had_old = False
            try:
                total_written = _sequential_with_resume()
                if size and total_written != size:
                    raise OSError(msg("download.incomplete_bytes",
                                      actual=total_written, expected=size))
                finish(work)
            except Exception:
                if had_old:
                    if ports.files.is_file(work):
                        ports.files.unlink(work)
                    try:
                        ports.files.replace(keep, work)
                    except OSError:
                        pass
                raise
            if had_old and ports.files.is_file(keep):
                ports.files.unlink(keep)
            report.bytes = total_written
            report.ok = True
            report.message = "完成"
            _settle._set_speed(ports, report, started)
            return report

        # 大文件 + 支持 Range：**边下载边加减并发** —— 不再先单独测速再重开一轮下载。
        # 有上次调优记忆时直接从记忆的并发数起步并继续微调；没有则从 1 路起步。
        gate_allowed, gate_note = _gate._parallel_gate(url, 0.0, policy)
        can_ramp = policy == "always" or gate_allowed
        tune_key = (ports.environment.host_of(final_url or url) or line.name).strip().lower()
        load_tuning = getattr(ports.lines, "load_tuning", None)
        remember_tuning = getattr(ports.lines, "remember_tuning", None)
        saved_tune = (load_tuning(tune_key) if callable(load_tuning) else {}) or {}
        remembered_threads = int(saved_tune.get("best_threads") or 0)
        # 起步并发温和封顶 4 路：避免小文件或免费镜像一上来就被 32 路记忆值打成 429
        start_threads = (max(1, min(4, remembered_threads))
                         if (can_ramp and remembered_threads > 1) else 1)
        report.boosted = can_ramp
        report.threads = (start_threads if remembered_threads > 1
                          else (ports.pacing.recommended_threads(size) if can_ramp else 1))
        if can_ramp and start_threads > 1:
            report.reason = f"沿用上次调优 {start_threads} 路并发，继续自适应微调"
        else:
            report.reason = ("边下载边调并发（降速就关掉最后加的那几路）" if can_ramp
                             else f"单路下载（{gate_note}）")
        emit(log, report.reason)

        def _on_tuned(best_t: int, best_m: float) -> None:
            if callable(remember_tuning) and best_t >= 1 and best_m > 0:
                remember_tuning(tune_key, best_t, best_m)
                report.threads = int(best_t)

        with _STATE_LOCK:
            _STATE["active"] = int(_STATE.get("active") or 0) + 1
        try:
            report.retries = ports.transfers.download_parallel(
                url, work, size=size, start=resume_from, threads=start_threads,
                timeout=timeout, progress=progress, log=log, cancel=cancel,
                alt_urls=alt_urls, adaptive=True, step_seconds=5.0,
                max_threads=MAX_THREADS, dead_mbps=dead_mbps, can_ramp=can_ramp,
                on_tuned=_on_tuned if can_ramp else None)
        finally:
            with _STATE_LOCK:
                _STATE["active"] = max(0, int(_STATE.get("active") or 0) - 1)
        report.bytes = ports.files.stat_size(work)
        if size and report.bytes != size:
            raise OSError(msg("download.incomplete_bytes",
                              actual=report.bytes, expected=size))
        finish(work)
        report.message = "完成（边下边调并发）" if can_ramp else "完成"
        _settle._set_speed(ports, report, started)
        return report
    except (OSError, TimeoutError) as exc:
        report.ok = False
        report.message = str(exc)
        if hasattr(exc, "probe_mbps"):
            report.probe_mbps = float(getattr(exc, "probe_mbps"))
        # 失败时**保留工作文件**：下次同一条线路（或换线路）还能接着下
        report.bytes = ports.files.stat_size(work)
        _settle._set_speed(ports, report, started)
        return report

    # 校验已经在 finish() 里统一完成（所有成功路径都经过它），
    # 这里不再对同一个文件重复哈希一遍。
    _settle._set_speed(ports, report, started)
    return report
