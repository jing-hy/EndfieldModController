# SPDX-License-Identifier: AGPL-3.0-only
"""并发分块下载：共享块队列 + 线程池，块级断点续传，多线路动态抢块。

块规划、长块优先、连挂两次淘汰、进度高水位都在这里 —— 那是"怎么读得快而不撒谎"，
不是"要不要并发"（后者在 `usecases/net/gate.py` 与 `plan.py`）。"""
from __future__ import annotations

import threading
import time
import urllib.error
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

from ..messages import msg
from . import chunks as _chunks
from . import http as _http
from . import pacing as _pacing
from . import parts as _parts
from .constants import CHUNK_BYTES, MAX_PIECES, PIECES_PER_THREAD, POLL_SECONDS, Cancelled, Log, Progress
from .log import _log

class _WorkerRemoved(Exception):
    """自适应爬坡里被“关掉最后加的那几路”的线程用：落盘已读字节后退出，块留给别人续。"""


def _pick_line_url(urls: list[str], dead: set[str], attempt: int) -> str:
    """多线路动态抢块：这一块这次该用哪条线路。

    规则：**第 1 次用主线路（列表首位 = 最快的），失败才轮换到别的可用线路**；
    已淘汰（连挂两次）的不再选，全被淘汰时退回全部（宁可再试一次，也不能把它卡死）。

    ⚠️⚠️ **不许让不同线程从不同线路起步**（2026-10-04 实测，用户报「**速度怎么掉下去了**」）：
    为了修"26 个线程全撞同一条主线路"，我曾按块序号把线程**均匀分散**到各条线路 ——
    结果变成了**静态等分**：慢线路各分到 1/4 的线程、整体被最慢的那条拖住。
    实测同一份 28.5 MB 资产：**分散 0.669 MB/s（42.6 秒） vs 主线路优先 2.955 MB/s（9.6 秒）**，
    **慢了 4.4 倍**。这跟 2026-09-27「多线路混合 4+4+4 只有 1.16 MB/s，是负优化」是同一条教训。
    正确做法：**集中用最快的线路，失败才换下一条**；"撞上一条连得上但不给数据的线路"
    那个问题由 `_http._probe_lines()` 的**预检**解决（抢块前先各取 1 字节），不是靠分散。
    """
    live = [item for item in urls if item not in dead] or urls
    if not live:
        return urls[0] if urls else ""
    return live[attempt % len(live)]


def _download_parallel(
    url: str,
    dest: Path,
    *,
    size: int,
    start: int,
    threads: int,
    chunk: int = CHUNK_BYTES,
    timeout: int = 60,
    progress: Progress = None,
    log: Log = None,
    max_seconds: float = 0,
    cancel: Callable[[], bool] | None = None,
    expected_mbps: float = 0.0,      # ⚠️ 已知单连接速度：用于算"无数据等待窗口"（2026-10-03）
    alt_urls: list[str] | None = None,   # ★ 多线路动态抢块：同一条块的候选线路（2026-10-04）
    adaptive: bool = False,          # ★ 边下载边加减并发（不再单独测速再下载）
    step_seconds: float = 5.0,
    max_threads: int = 0,
    dead_mbps: float = 0.0,
    can_ramp: bool = True,
    on_tuned: Callable[[int, float], None] | None = None,
) -> int:
    """并发分块下载，**块级断点续传**：已完成的块记在 sidecar 里，中断后不重下。

    start：没有块记录时（单连接顺序下载的残留）把前 start 字节视为已完成。
    max_seconds > 0：**试用窗口** —— 到点就不再提交新块（在跑的让它跑完），
    用于"先试试并发到底有没有用，没用就切回单连接"（见 `_attempt_line` 的②段）。
    """
    # 块大小跟着线程数与文件大小走（PCL 的分片意图见上面的常量注释）。
    # 原来固定 2 MB：大文件会切成上千块（每块一次 Range 请求），
    # 而且线程数一多，尾部总有几个块在单独跑、其它线程空转。
    if adaptive:
        cap_threads = int(max_threads or 32)
        piece_chunk = max(512 << 10, min(CHUNK_BYTES,
                                            -(-size // max(1, cap_threads * PIECES_PER_THREAD))))
    else:
        piece_chunk = max(CHUNK_BYTES, -(-size // max(1, threads * PIECES_PER_THREAD)))
    # ⚠️ 2026-12-12：**调用方显式给的 chunk 是上界**（爬坡要"每档 8 秒能测出速度"，
    #    而 2 路时按上式切出来的块能有 130 MB —— 一块就要半分钟，档位根本测不准）。
    #    不传或传默认值时行为与以前完全一致。
    if not adaptive and chunk and chunk > CHUNK_BYTES:
        piece_chunk = max(CHUNK_BYTES, min(piece_chunk, int(chunk)))
    piece_chunk = max(piece_chunk, -(-size // MAX_PIECES))
    spans = [(pos, min(pos + piece_chunk - 1, size - 1)) for pos in range(0, size, piece_chunk)]
    done_spans, partial_spans = _parts._load_parts(dest, size)
    # ⚠️⚠️ **sidecar 不能盲信**（2026-10-04 审计发现的**数据损坏**级坑）。
    #
    # sidecar 只说"这些块下好了"，但工作文件可能已经被删/被截断过（上一次失败清理只删了
    # `.mcdownload` 而漏删 sidecar；或用户手工删过工作文件）。这时如果照 sidecar 跳过这些块，
    # 新 touch 出来的文件里对应区间**就是空洞**，而块是 seek 写的 ⇒ 文件长度照样能到 `size`
    # ⇒ 上层"`report.bytes == size`"判据通过 ⇒ `finish()` 落位 ⇒ **报成功却给出一个坏包**
    #（rar/7z 只查 8 字节头，坏包会静默进 Mod 库）。
    #
    # 判据：**块必须完全落在文件当前长度之内**才算"真的有这些字节"。
    #   * 正常续传：文件长度 = 已下块的最大结束位置 ⇒ 最后一块 `b == actual - 1 < actual` ✓ 全部保留；
    #   * 空洞场景：工作文件被删后被 touch 成 0 字节 ⇒ 全部过滤 ⇒ **老老实实重下**。
    if done_spans:
        try:
            actual_size = dest.stat().st_size
        except OSError:
            actual_size = 0
        if actual_size < size:
            done_spans = {(a, b) for a, b in done_spans if b < actual_size}
    if not done_spans and not partial_spans and start > 0:
        done_spans = {(a, b) for a, b in spans if b < start}
    # **长块优先**：对应 PCL 的"寻找最大碎片"——先让大块开跑，
    # 避免收尾时剩一个大块、其它线程都在空转（那是最典型的"最后 5% 特别慢"）。
    todo = sorted((s for s in spans if s not in done_spans),
                  key=lambda sp: sp[1] - sp[0], reverse=True)

    lock = threading.Lock()
    written_partial = {span: partial_spans[span[0]] for span in spans
                       if span[0] in partial_spans and span not in done_spans}
    state = {
        # **已完成**：整块 + 未完成块里已经落盘的那一段（续传就从这后面接着下）
        "n": sum(b - a + 1 for a, b in done_spans)
        + sum(int(end_at) - span[0] + 1 for span, end_at in written_partial.items()),
        "written_partial": written_partial,
        # ⚠️ `live` = **已接收但还没落盘的字节**，只用于进度上报（2026-10-03）。
        # 不分这两个量的话，"边下边报"会把同一份字节算两次（读到时加一次、落盘时又加一次）。
        "live": 0,
        # ⚠️ **上报用的高水位**（2026-10-03 修「进度条老是往回跳」）：
        # 进度只能增不能减 —— 重试会把 `live` 清零，直接拿 `n + live` 上报就会往回跳。
        "reported": 0,
        "retries": 0,
    }
    if not dest.exists():
        dest.touch()
    _parts._save_parts(dest, size, done_spans, {s[0]: e for s, e in written_partial.items()})
    if progress:
        progress(min(state["n"], size), size)
    if done_spans:
        _log(log, f"续传：已完成 {state['n'] // 1048576} MB / {size // 1048576} MB，"
                  f"还需下 {len(todo)} 块")

    # ⚠️ 2026-10-04：**多线路动态抢块**（用户「测一下混合动态并发」→ 实测后落地）。
    # 下面这个 `todo` 队列本来就是"共享队列 + 谁空谁领" ⇒ **动态分配天然成立**
    # （快的线程自然领得多），实测：单线路 0.664 MB/s、静态等分 0.508（**负优化**）、
    # 动态抢块 **0.975 MB/s（+47%）**；复跑脚本 `scripts/speedtest_mixed.py`。
    # 这里只补两件事：① 每次块重试**换一条线路**；② 某条线路连续失败就**淘汰**它。
    urls = [url] + [item for item in (alt_urls or []) if item and item != url]
    line_fails: dict[str, int] = {}
    dead_urls: set[str] = set()
    total_spans = len(done_spans) + len(todo)
    last_parts_flush = [time.monotonic()]
    if len(urls) > 1 and todo:
        # 先体检：把"连得上但不给数据"的线路挡在门外
        urls = _http._probe_lines(urls, log=log)
        _log(log, f"多线路动态抢块：{len(urls)} 条线路共用 {len(todo)} 块"
                  f"（谁空谁领，连挂两次的线路本次淘汰）")

    def _short(target: str) -> str:
        try:
            return urlsplit(target).netloc or target
        except ValueError:
            return target

    def _flush_partial(span: tuple[int, int], from_offset: int, data: bytes) -> None:
        """把**块内已经读到**的那一段先落盘，并记进 `partial`。

        什么时候用：用户暂停/终止，以及**分块失败要重试之前**。块最小 2 MiB，不落盘就是
        "点一次暂停白读一整块"、"失败一次白下好几 MB"（2026-12-13 用户：
        「有没有办法如果下失败只删除每块最后一点」——落盘之后重试从它后面接着下，
        失败的代价就只剩"这一块里还没下到的那一小截"）。
        """
        if not data:
            return
        try:
            with open(dest, "r+b") as fh:
                fh.seek(from_offset)
                fh.write(data)
        except (OSError, ValueError):
            return
        with lock:
            end_at = from_offset + len(data) - 1
            state["written_partial"][span] = max(state["written_partial"].get(span, -1), end_at)
            _parts._save_parts(dest, size, done_spans,
                               {s[0]: e for s, e in state["written_partial"].items()})

    # 尾块动态分裂 / 竞争接管阈值
    TAIL_SPLIT_MIN_BYTES = 1 << 20     # 剩余 >= 1 MB 才对半切分，避免把 512 KB 小块切碎撞限流
    TAIL_MIN_AGE_SECONDS = 3.0         # 至少跑满 3.0s 才介入，避免正常收尾块误切
    TAIL_HEDGE_SECONDS = 4.0           # 分不了的小尾块跑满 4.0s 且有备用线路时才开竞争接管
    active_jobs: dict[int, dict[str, object]] = {}
    job_seq = [0]
    last_chunks_pub = [0.0]

    def _maybe_publish_chunks(force: bool = False) -> None:
        now_m = time.monotonic()
        if not force and (now_m - last_chunks_pub[0]) < 0.25:
            return
        last_chunks_pub[0] = now_m
        _chunks.publish_chunks(spans, done_spans, active_jobs, size)

    def _steal_tail_or_hedge() -> tuple[str, tuple[int, int], dict[str, object] | None]:
        """当待领队列为空时，检查是否有慢尾块可动态切分或竞争接管。

        返回：("split", new_span, None) | ("hedge", span, target_job) | ("none", (0, 0), None)
        """
        now_m = time.monotonic()
        with lock:
            if not active_jobs:
                return ("none", (0, 0), None)
            # 挑剩余字节最多的在跑块
            candidates = sorted(
                active_jobs.values(),
                key=lambda j: int(j["end"]) - int(j["cur"]),  # type: ignore[arg-type]
                reverse=True,
            )
            for job in candidates:
                age = now_m - float(job["started"])  # type: ignore[arg-type]
                if age < TAIL_MIN_AGE_SECONDS:
                    continue
                cur = int(job["cur"])  # type: ignore[arg-type]
                old_end = int(job["end"])  # type: ignore[arg-type]
                remain = old_end - cur + 1
                if remain >= TAIL_SPLIT_MIN_BYTES:
                    mid = cur + remain // 2
                    if cur <= mid < old_end:
                        job["end"] = mid
                        orig_s = job["orig_span"]
                        new_span = (mid + 1, old_end)
                        # 把 spans 里的原区间精确替换为两段不重叠子区间，避免断电续传时误判整块完成
                        if orig_s in spans:
                            spans.remove(orig_s)
                            left_span = (int(orig_s[0]), mid)  # type: ignore[index]
                            spans.append(left_span)
                            job["orig_span"] = left_span
                        spans.append(new_span)
                        _log(log, f"尾块切分：剩余 {remain // 1024} KB 偏慢 → 分出 {mid + 1}-{old_end} 并行加速")
                        return ("split", new_span, None)
            # 分不了（剩余 < 1 MB）：仅当存在备用线路时才对跑满 4 秒的慢小尾块启动竞争接管
            if len(urls) > 1:
                for job in candidates:
                    age = now_m - float(job["started"])  # type: ignore[arg-type]
                    if age < TAIL_HEDGE_SECONDS or job.get("hedged"):
                        continue
                    cur = int(job["cur"])  # type: ignore[arg-type]
                    end = int(job["end"])  # type: ignore[arg-type]
                    if cur > end:
                        continue
                    job["hedged"] = True
                    _log(log, f"尾块接管：剩余 {(end - cur + 1) // 1024} KB 无法再切分，交由备用线路竞争完成")
                    return ("hedge", (cur, end), job)
        return ("none", (0, 0), None)

    def fetch(span: tuple[int, int], worker_stop: threading.Event | None = None,
              hedge_of: dict[str, object] | None = None) -> None:
        orig_span = span
        begin, end = span
        # 续传：这一块上次已经写入到哪了？从它后面接着读。
        with lock:
            written_to = state["written_partial"].get(orig_span)
        if hedge_of is None and written_to is not None and written_to >= begin:
            begin = min(end + 1, written_to + 1)
        if begin > end:                     # 上次其实已经写满这一块
            with lock:
                done_spans.add(orig_span)
                state["written_partial"].pop(orig_span, None)
                _parts._save_parts(dest, size, done_spans,
                                   {s[0]: e for s, e in state["written_partial"].items()})
            return
        with lock:
            job_seq[0] += 1
            job_id = job_seq[0]
            job: dict[str, object] = {
                "orig_span": orig_span,
                "begin": begin,
                "end": end,
                "cur": begin,
                "started": time.monotonic(),
                "hedged": hedge_of is not None,
                "stop": threading.Event(),
            }
            if hedge_of is None:
                active_jobs[job_id] = job
        _maybe_publish_chunks()
        last_error: Exception | None = None
        try:
            for attempt in range(4):
                # 竞争接管请求优先从备用线路起步（attempt + 1）
                attempt_started = time.time()
                attempt_read = 0
                if cancel and cancel():
                    raise Cancelled(msg("download.cancelled_user"))
                if (worker_stop is not None and worker_stop.is_set()) or job["stop"].is_set():  # type: ignore[union-attr]
                    if hedge_of is not None or job["stop"].is_set():  # type: ignore[union-attr]
                        return
                    raise _WorkerRemoved()
                target_url = (
                    _pick_line_url(urls, dead_urls, attempt + 1)
                    if hedge_of is not None
                    else _pick_line_url(urls, dead_urls, attempt)
                )
                try:
                    with lock:
                        end = int(job["end"]) if hedge_of is None else int(hedge_of["end"])  # type: ignore[arg-type]
                    if begin > end:
                        return
                    headers = {"Range": f"bytes={begin}-{end}"}
                    with _http._open(target_url, headers=headers, timeout=timeout) as response:
                        _elapsed = max(time.time() - attempt_started, 1e-6)
                        _live_mbps = _pacing._chunk_mbps(attempt_read, _elapsed)
                        _window = _pacing._stall_window(max(1, end - begin + 1),
                                                _live_mbps or float(expected_mbps or 0.0))
                        try:
                            response.fp.raw._sock.settimeout(POLL_SECONDS)  # type: ignore[attr-defined]
                        except (AttributeError, OSError):
                            pass
                        buf = bytearray()
                        _waited = 0.0
                        while True:
                            if cancel and cancel():
                                raise Cancelled(msg("download.cancelled_pause"))
                            if job["stop"].is_set():  # type: ignore[union-attr]
                                return
                            if worker_stop is not None and worker_stop.is_set():
                                raise _WorkerRemoved()
                            if not _http._readable(response, POLL_SECONDS):
                                _waited += POLL_SECONDS
                                if _waited >= _window:
                                    raise TimeoutError(msg(
                                        "download.no_data_after_connect", waited=int(_waited)))
                                continue
                            _http._restore_sock_timeout(response, _window)
                            read_size = _pacing._adaptive_read_size(_live_mbps)
                            read1 = getattr(response, "read1", None)
                            chunk = read1(read_size) if callable(read1) else response.read(read_size)
                            _http._sock_timeout(response, POLL_SECONDS)
                            if not chunk:
                                break
                            _waited = 0.0
                            with lock:
                                cur_end = int(job["end"]) if hedge_of is None else int(hedge_of["end"])  # type: ignore[arg-type]
                                need = cur_end - begin + 1
                                remaining = max(0, need - len(buf))
                                if remaining <= 0:
                                    break
                                if len(chunk) > remaining:
                                    chunk = chunk[:remaining]
                                buf.extend(chunk)
                                attempt_read += len(chunk)
                                end = cur_end
                                if hedge_of is None:
                                    job["cur"] = begin + attempt_read
                                state["live"] += len(chunk)
                                if progress:
                                    _cur = min(state["n"] + state["live"], size)
                                    if _cur > state["reported"]:
                                        state["reported"] = _cur
                                    progress(state["reported"], size)
                                if len(buf) >= need:
                                    break
                        data = bytes(buf)
                    with lock:
                        end = int(job["end"]) if hedge_of is None else int(hedge_of["end"])  # type: ignore[arg-type]
                    expected_len = end - begin + 1
                    if expected_len <= 0:
                        return
                    if len(data) != expected_len:
                        raise OSError(msg("download.chunk_length_mismatch",
                                          actual=len(data), expected=expected_len))
                    # 竞争接管：先检查原块是否已由另一条连接完成
                    if hedge_of is not None:
                        with lock:
                            if hedge_of["stop"].is_set():  # type: ignore[union-attr]
                                return
                            # 抢先完成：叫停原慢连接
                            hedge_of["stop"].set()  # type: ignore[union-attr]
                    try:
                        with open(dest, "r+b") as fh:
                            fh.seek(begin)
                            fh.write(data)
                    except FileNotFoundError as exc:
                        _parts._clear_parts(dest)
                        raise OSError(msg("download.workfile_vanished_midway",
                                          name=dest.name)) from exc
                    with lock:
                        target_span = job["orig_span"] if hedge_of is None else hedge_of["orig_span"]  # type: ignore[assignment]
                        if hedge_of is not None:
                            done_spans.add(target_span)  # type: ignore[arg-type]
                            state["written_partial"].pop(target_span, None)  # type: ignore[arg-type]
                        else:
                            # 原块可能被尾块切分收缩过，只记录实际完成的不重叠子区间
                            actual_done_span = (int(target_span[0]), end)  # type: ignore[index]
                            done_spans.add(actual_done_span)
                            state["written_partial"].pop(orig_span, None)
                            state["written_partial"].pop(target_span, None)  # type: ignore[arg-type]
                        state["n"] += len(data)
                        state["live"] = max(0, state["live"] - len(data))
                        now_mono = time.monotonic()
                        if len(done_spans) >= total_spans or (now_mono - last_parts_flush[0]) >= 1.5:
                            _parts._save_parts(dest, size, done_spans,
                                               {s[0]: e for s, e in state["written_partial"].items()})
                            last_parts_flush[0] = now_mono
                        if progress:
                            _cur = min(state["n"] + state["live"], size)
                            if _cur > state["reported"]:
                                state["reported"] = _cur
                            progress(state["reported"], size)
                        _maybe_publish_chunks(force=len(done_spans) >= total_spans)
                    return
                except Cancelled:
                    if hedge_of is None and "buf" in locals():
                        _flush_partial(orig_span, begin, bytes(buf))
                    raise
                except _WorkerRemoved:
                    if hedge_of is None and "buf" in locals() and buf:
                        _flush_partial(orig_span, begin, bytes(buf))
                    return
                except (urllib.error.URLError, OSError, TimeoutError) as exc:
                    last_error = exc
                    if isinstance(exc, urllib.error.HTTPError):
                        exc.close()
                    if hedge_of is not None:
                        # 竞争接管失败安静退出，不影响原块继续完成
                        with lock:
                            _pacing._discard_unflushed(state, attempt_read)
                        return
                    flushed = 0
                    if "buf" in locals() and buf:
                        flushed = len(buf)
                        _flush_partial(orig_span, begin, bytes(buf))
                        with lock:
                            new_begin = state["written_partial"].get(orig_span)
                        if new_begin is not None and new_begin >= begin:
                            begin = min(end + 1, new_begin + 1)
                            job["cur"] = begin
                        buf = bytearray()
                    if len(urls) > 1:
                        line_fails[target_url] = line_fails.get(target_url, 0) + 1
                        if line_fails[target_url] >= 2 and len(dead_urls) < len(urls) - 1:
                            dead_urls.add(target_url)
                            _log(log, f"多线路：{_short(target_url)} 连挂两次，本次不再用它")
                    with lock:
                        state["retries"] += 1
                        retry_no = state["retries"]
                        if flushed:
                            state["n"] += flushed
                            state["live"] = max(0, int(state.get("live") or 0) - flushed)
                        _pacing._discard_unflushed(state, attempt_read - flushed)
                    if retry_no <= 6:
                        _log(log, f"分块 {begin}-{end} 第 {attempt + 1} 次失败：{exc}")
                    time.sleep(0.4 * (attempt + 1))
            if hedge_of is None:
                raise OSError(msg("download.chunk_retries_exhausted",
                                  begin=begin, end=end, last_error=last_error))
        finally:
            if hedge_of is None:
                with lock:
                    active_jobs.pop(job_id, None)

    def _run_adaptive(todo_spans: list[tuple[int, int]]) -> int:
        """边下载边加减并发：先 1 路真实下载，按窗口实测速度逐档加倍；
        看到降速就把最后加的那批连接停掉（已读字节落盘、块放回队列），
        剩下的交给保留下来的那批连接下完。没有单独的测速阶段。"""
        pending = deque(todo_spans)
        pending_lock = threading.Lock()
        failure: list[BaseException] = []
        failure_lock = threading.Lock()
        workers: list[dict[str, object]] = []
        # 公共镜像站按连接严格限流（32 路必撞 HTTP 429）：识别为镜像站时自适应并发封顶 8 路
        is_mirror = any(host in url.lower() for host in ("ghproxy.", "gh.monlor.", "gh.nxnow.", "gh-proxy."))
        cap = min(int(max_threads or 32), 8) if is_mirror else int(max_threads or 32)
        limit = max(1.0, float(step_seconds or 5.0))

        def _worker(stop_ev: threading.Event) -> None:
            while not stop_ev.is_set():
                with failure_lock:
                    if failure:
                        return
                span: tuple[int, int] | None = None
                hedge_target: dict[str, object] | None = None
                with pending_lock:
                    if pending:
                        span = pending.popleft()
                if span is None:
                    action, stolen_span, target_job = _steal_tail_or_hedge()
                    if action == "split":
                        span = stolen_span
                    elif action == "hedge":
                        span = stolen_span
                        hedge_target = target_job
                    else:
                        return
                try:
                    fetch(span, stop_ev, hedge_of=hedge_target)
                except BaseException as exc:  # noqa: BLE001
                    if hedge_target is not None:
                        continue
                    with failure_lock:
                        failure.append(exc)
                    with pending_lock:
                        pending.appendleft(span)
                    return
                if stop_ev.is_set():
                    if hedge_target is None:
                        with pending_lock:
                            pending.appendleft(span)
                    return

        def _spawn(count: int) -> list[dict[str, object]]:
            batch: list[dict[str, object]] = []
            for _ in range(max(0, int(count))):
                ev = threading.Event()
                th = threading.Thread(target=_worker, args=(ev,), daemon=True)
                th.start()
                item: dict[str, object] = {"thread": th, "stop": ev, "alive": True}
                workers.append(item)
                batch.append(item)
            return batch

        def _alive() -> list[dict[str, object]]:
            out: list[dict[str, object]] = []
            for item in workers:
                if item["alive"] and item["thread"].is_alive():  # type: ignore[union-attr]
                    out.append(item)
                else:
                    item["alive"] = False
            return out

        def _stop_workers(items: list[dict[str, object]]) -> None:
            for item in items:
                item["stop"].set()  # type: ignore[union-attr]
            for item in items:
                item["thread"].join(timeout=5)  # type: ignore[union-attr]

        start_n = max(1, min(cap, int(threads or 1)))
        last_batch = _spawn(start_n)
        ramping = bool(can_ramp)
        best_threads = start_n
        best_mbps = 0.0
        first_window = True
        zero_grace_used = False
        last_time = time.time()
        last_sample = state["n"] + state["live"]
        def _notify_tuned() -> None:
            if on_tuned and best_mbps > 0 and best_threads >= 1:
                try:
                    on_tuned(int(best_threads), float(best_mbps))
                except Exception:  # noqa: BLE001
                    pass
        while True:
            if cancel and cancel():
                _stop_workers(list(workers))
                raise Cancelled(msg("download.cancelled_pause"))
            with failure_lock:
                if failure:
                    for item in workers:
                        item["stop"].set()  # type: ignore[union-attr]
                    for item in workers:
                        item["thread"].join(timeout=5)  # type: ignore[union-attr]
                    raise failure[0]
            alive = _alive()
            with pending_lock:
                has_pending = bool(pending)
            if not alive and not has_pending:
                break
            if not alive:
                # 上一批被关掉后还有剩余块：留一路把剩下的下完（不再爬坡）
                _spawn(1)
                alive = _alive()
            now = time.time()
            elapsed = now - last_time
            if elapsed >= limit and alive:
                total = state["n"] + state["live"]
                mbps = max(0.0, (total - last_sample) / 1048576.0 / max(elapsed, 1e-6))
                last_time = now
                last_sample = total
                count = len(alive)
                if first_window:
                    # 刚建连首个窗口若为 0 字节，多给一个窗口等待首包（避免把正常慢镜像直接误杀）
                    if dead_mbps and mbps < dead_mbps:
                        if mbps <= 0.0 and not zero_grace_used:
                            zero_grace_used = True
                            _log(log, f"边下边测：{count} 路首窗口暂未收到数据，再等一轮确认…")
                            continue
                        err = OSError(msg("download.probe_too_slow",
                                          mbps=mbps, dead=dead_mbps))
                        try:
                            err.probe_mbps = mbps  # type: ignore[attr-defined]
                        except Exception:  # noqa: BLE001
                            pass
                        _stop_workers(list(workers))
                        raise err
                    first_window = False
                    best_mbps = mbps
                    best_threads = count
                    _log(log, f"边下边测：{count} 路 {mbps:.2f} MB/s")
                if ramping:
                    if mbps >= best_mbps * 0.85:
                        if mbps > best_mbps:
                            best_mbps = mbps
                            best_threads = count
                        if count < cap and has_pending:
                            new_total = min(cap, max(count + 1, count * 2))
                            add_n = new_total - count
                            _log(log, f"{count} 路实测 {mbps:.2f} MB/s 未降速 → 再加 {add_n} 路并发")
                            last_batch = _spawn(add_n)
                        else:
                            ramping = False
                            _notify_tuned()
                    else:
                        keep_n = max(1, count - len(last_batch))
                        _log(log, f"{count} 路实测 {mbps:.2f} MB/s 比最好 {best_mbps:.2f} 慢"
                                  f" → 关掉最后加的 {len(last_batch)} 路，用 {keep_n} 路下完")
                        if last_batch and count > len(last_batch):
                            _stop_workers(last_batch)
                            last_batch = []
                        else:
                            # 初次起步就比最佳慢（记忆值本身偏高）：降回 1 路
                            best_threads = 1
                            _stop_workers(list(workers))
                            last_batch = _spawn(1)
                        last_sample = state["n"] + state["live"]
                        ramping = False
                        _notify_tuned()
            time.sleep(0.15 if has_pending else 0.25)
        for item in workers:
            item["thread"].join(timeout=5)  # type: ignore[union-attr]
        with failure_lock:
            if failure:
                raise failure[0]
        _notify_tuned()
        if len(done_spans) >= len(spans):
            _parts._clear_parts(dest)
        return state["retries"]

    if adaptive and todo:
        return _run_adaptive(todo)

    if todo:
        with ThreadPoolExecutor(max_workers=max(1, min(threads, len(todo)))) as pool:
            futures = []
            deadline = (time.time() + max_seconds) if max_seconds else 0.0
            for index, span in enumerate(todo):
                # 试用窗口到点：不再提交新块（已经在跑的等它跑完），剩下的留给调用方决定
                if deadline and index >= max(1, min(threads, len(todo))) and time.time() > deadline:
                    break
                futures.append(pool.submit(fetch, span))
            for future in futures:
                future.result()
    if len(done_spans) >= len(spans):
        _parts._clear_parts(dest)      # 块齐了才算下完
    return state["retries"]
