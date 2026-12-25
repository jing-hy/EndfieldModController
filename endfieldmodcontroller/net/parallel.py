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

    def fetch(span: tuple[int, int], worker_stop: threading.Event | None = None) -> None:
        begin, end = span
        # 续传：这一块上次已经写入到哪了？从它后面接着读。
        with lock:
            written_to = state["written_partial"].get(span)
        if written_to is not None and written_to >= begin:
            begin = min(end + 1, written_to + 1)
        if begin > end:                     # 上次其实已经写满这一块
            with lock:
                done_spans.add(span)
                state["written_partial"].pop(span, None)
                _parts._save_parts(dest, size, done_spans,
                                   {s[0]: e for s, e in state["written_partial"].items()})
            return
        last_error: Exception | None = None
        for attempt in range(4):
            # ⚠️ 每次重试都从零记「本轮读了多少 / 花了多久」—— 窗口与进度都只认这两个数
            #    （见下面 `_live_mbps` 与失败分支的 `state["live"]` 扣减）。
            attempt_started = time.time()
            attempt_read = 0
            if cancel and cancel():
                raise Cancelled(msg("download.cancelled_user"))
            if worker_stop is not None and worker_stop.is_set():
                raise _WorkerRemoved()
            # 换线路：第 1 次用**最快的**主线路，失败才轮到别的（连续失败的已淘汰）。
            # ⚠️ 不要按块序号分散 —— 那等于"静态等分"，会被最慢的线路拖住（实测慢 4.4 倍）
            target_url = _pick_line_url(urls, dead_urls, attempt)
            try:
                headers = {"Range": f"bytes={begin}-{end}"}
                with _http._open(target_url, headers=headers, timeout=timeout) as response:
                    # ⚠️⚠️ **必须分块读 + 单块间隔超时**（2026-10-03 修「下载到一半一直不动」）。
                    # 原来是 `data = response.read()` **一次性读整块** —— 那个调用只在
                    # `timeout` 到点或数据读完时才返回，**中途一个字节都不给就无限期挂着**，
                    # 单连接那条路的 `STALL_SECONDS` 保护在这里完全不生效。
                    # 实测现场：912 MB 的包切了 20 个并发连接，**全部挂起**，
                    # sidecar 里 `done: []`（一个块都没完成），文件停在 768 KB 不动，
                    # 日志里连一条重试都没有（因为失败路径不记日志）。
                    # 现在跟单连接一个规格：每读一小块就重设"多久没数据算卡死"。
                    # ⚠️ **自适应无数据窗口**（2026-10-03）：固定 20 秒对极慢但通的线路是误杀
                    #（0.008 MB/s 时读满 256 KB 要 32 秒 ⇒ 每块都"超时→重试→再超时"）。
                    # 这里按"这块多大 ÷ 已知速度"给窗口，拿不到速度就用下限兜底。
                    # 速度优先用"这块已经读了多少 / 花了多久"（更贴近当下），
                    # 没有就用调用方给的探测值 —— 两者都没有就落到窗口下限。
                    # ⚠️⚠️ 2026-11-28 修：这里原来用**全局** `state["live"]` 除以**本块**耗时 ——
                    #   20 条并发线程时等于把别人的字节算进自己的速度，虚高几十倍 ⇒ 窗口被压到
                    #   20 秒下限 ⇒ 慢/抖线路每块都「20s 没数据」超时、重试 4 次整单失败。
                    #   用户现场正是：进度 994.9/994.9 MB 却报「分块 839504693-847655223
                    #   重试 4 次仍失败：连接建立后 20s 内没有收到任何数据」。
                    #   现在只认**本块本轮**读到的字节与耗时。
                    _elapsed = max(time.time() - attempt_started, 1e-6)
                    _live_mbps = _pacing._chunk_mbps(attempt_read, _elapsed)
                    _window = _pacing._stall_window(max(1, end - begin + 1),
                                            _live_mbps or float(expected_mbps or 0.0))
                    try:
                        response.fp.raw._sock.settimeout(POLL_SECONDS)  # type: ignore[attr-defined]
                    except (AttributeError, OSError):
                        pass
                    buf = bytearray()
                    # ⚠️⚠️ **轮询用 `select()` 探测，绝不"重试 read()"**（2026-10-03）：
                    # 上一版我在超时后又调了一次 `response.read()` —— 而 `http.client` 的
                    # 响应对象**一旦超时就不能再读**（`cannot read from timed out object`），
                    # 于是每轮"轮询"都变成一次失败、白触发重试，还让进度往回跳。
                    # `select.select([sock], [], [], POLL_SECONDS)` 只是"看一眼有没有数据"，
                    # **不改变 socket 状态**，超时了可以继续等。
                    _waited = 0.0
                    while True:
                        if cancel and cancel():
                            raise Cancelled(msg("download.cancelled_pause"))
                        if worker_stop is not None and worker_stop.is_set():
                            raise _WorkerRemoved()
                        if not _http._readable(response, POLL_SECONDS):
                            _waited += POLL_SECONDS
                            if _waited >= _window:
                                raise TimeoutError(msg(
                                    "download.no_data_after_connect", waited=int(_waited)))
                            continue
                        # ⚠️⚠️ **真读之前要把超时预算放回去**（2026-10-03 修「下载到最后崩了」）：
                        # `select()` 只是"看一眼有没有数据"，1 秒粒度正好；
                        # 但 `read()` 要用**这个块的窗口**做预算 —— 慢线路上读满 256 KB
                        # 可能要几十秒，用 1 秒必然超时 ⇒ 每一块都被记成"失败"。
                        _http._restore_sock_timeout(response, _window)
                        # 优先使用 read1() 只读缓冲区已到字节（毫秒级返回），避免慢网阻塞到 read(256KB) 满才响应暂停
                        read_size = _pacing._adaptive_read_size(_live_mbps)
                        read1 = getattr(response, "read1", None)
                        chunk = read1(read_size) if callable(read1) else response.read(read_size)
                        # 读完立刻收回短超时，下一轮轮询才能 1 秒内响应"暂停"
                        _http._sock_timeout(response, POLL_SECONDS)
                        if not chunk:
                            break
                        _waited = 0.0
                        buf.extend(chunk)
                        attempt_read += len(chunk)
                        # ⚠️⚠️ **边下边报字节**（2026-10-03 修「进度条不动、速度横杠」）。
                        # 原来只在**整块下完**才 `progress()` 一次，而 912 MB 的包一块是
                        # 11.4 MB ⇒ 在 0.01 MB/s 的线路上要 **19 分钟**才报一次，
                        # 界面看起来就是完全卡住。现在每读一小块（256 KB）就报一次。
                        with lock:
                            state["live"] += len(chunk)
                            if progress:
                                # ⚠️ **单调不减**（高水位）：重试会把 live 清零，
                                # 直接上报 `n + live` 就会往回跳（用户实测报过）。
                                _cur = min(state["n"] + state["live"], size)
                                if _cur > state["reported"]:
                                    state["reported"] = _cur
                                progress(state["reported"], size)
                    data = bytes(buf)
                if len(data) != end - begin + 1:
                    raise OSError(msg("download.chunk_length_mismatch",
                                      actual=len(data), expected=end - begin + 1))
                # 每个线程自己开句柄 + seek，互不干扰
                try:
                    with open(dest, "r+b") as fh:
                        fh.seek(begin)
                        fh.write(data)
                except FileNotFoundError as exc:
                    # ⚠️ 2026-11-07 实测现场：日志里只有一句
                    #   「线路 ghproxy.net 失败：No such file or directory: ...zip.mcdownload」
                    # —— 工作文件在下载**过程中**消失了（杀软隔离这类会真删文件的行为，
                    # 或上一轮失败清理与本轮重试撞车）。此时**分块记录必须一起作废**：
                    # 那些"已完成"的块对应的字节已经不在文件里了，照旧续传就会写出一份
                    # 内部是空洞、长度却正确的坏包（本项目踩过这个数据损坏级坑）。
                    _parts._clear_parts(dest)
                    raise OSError(msg("download.workfile_vanished_midway",
                                      name=dest.name)) from exc
                with lock:
                    done_spans.add(span)
                    state["written_partial"].pop(span, None)
                    state["n"] += len(data)
                    # 这块的"已接收"已经并入 `n`，从 live 里扣掉（否则同一份字节算两次）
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
                return
            except Cancelled:
                # 用户点了暂停 / 终止：这一块已经读到的字节先落盘，下次从它后面接着下。
                # （不落盘 = 白白丢掉一整块：块最小 2 MiB，几 MB 的 Mod 就是"从头来"。）
                if "buf" in locals():
                    _flush_partial(span, begin, bytes(buf))
                raise
            except _WorkerRemoved:
                if "buf" in locals() and buf:
                    _flush_partial(span, begin, bytes(buf))
                return
            except (urllib.error.URLError, OSError, TimeoutError) as exc:
                if isinstance(exc, urllib.error.HTTPError):
                    exc.close()      # 带文件体：不关会漏句柄（ResourceWarning）
                last_error = exc
                # ⚠️⚠️ 2026-12-13（用户：「有没有办法如果下失败只删除每块最后一点」）：
                #   这一轮已经读到的字节**先落盘，然后从它后面接着重试** —— 而不是整块重来。
                #   以前这些字节只活在内存的 `buf` 里，一失败就整段丢弃，重试又从块首下
                #   ⇒ 慢线路上每块 4 MB，失败一次白下 4 MB（还是最容易出事的那 4 MB）。
                #   现在失败的代价 = **这一块里还没下到的那一小截**，其它一个字节都不重下。
                #   （重试用的是**更靠后的 Range 起点**，服务端按偏移返回的字节是确定的，
                #     所以"接着下"不会拼出错位内容 —— 这一点和暂停续传是同一个道理。）
                flushed = 0
                if "buf" in locals() and buf:
                    flushed = len(buf)
                    _flush_partial(span, begin, bytes(buf))
                    with lock:
                        new_begin = state["written_partial"].get(span)
                    if new_begin is not None and new_begin >= begin:
                        begin = min(end + 1, new_begin + 1)
                    buf = bytearray()
                # 多线路：连续失败两次就淘汰这条（只淘汰它的 URL，不影响别人）
                if len(urls) > 1:
                    line_fails[target_url] = line_fails.get(target_url, 0) + 1
                    if line_fails[target_url] >= 2 and len(dead_urls) < len(urls) - 1:
                        dead_urls.add(target_url)
                        _log(log, f"多线路：{_short(target_url)} 连挂两次，本次不再用它")
                with lock:
                    state["retries"] += 1
                    retry_no = state["retries"]
                    if flushed:
                        # 这些字节已经真的写进文件了 ⇒ 从"已接收未落盘"挪进"已完成"
                        state["n"] += flushed
                        state["live"] = max(0, int(state.get("live") or 0) - flushed)
                    # ⚠️⚠️ 2026-11-28 修「进度显示 994.9/994.9 MB，结果整单报失败」：
                    #   这一块本轮读到但**没有落盘**的字节必须先扣回去 —— 否则重试会再读一遍，
                    #   `n + live` 越滚越高、一路顶到 size（进度条满格），而块本身仍然没完成。
                    #   扣减在锁内做，别的线程的 live 不受影响。
                    _pacing._discard_unflushed(state, attempt_read - flushed)
                # ⚠️ **失败必须可见**（原来这条路径一声不响：20 个连接全挂、日志里什么都没有，
                # 用户只能看到"下载中但进度条不动"）。前几次记一条，避免刷屏。
                if retry_no <= 6:
                    _log(log, f"分块 {begin}-{end} 第 {attempt + 1} 次失败：{exc}")
                time.sleep(0.4 * (attempt + 1))
        raise OSError(msg("download.chunk_retries_exhausted",
                          begin=begin, end=end, last_error=last_error))

    def _run_adaptive(todo_spans: list[tuple[int, int]]) -> int:
        """边下载边加减并发：先 1 路真实下载，按窗口实测速度逐档加倍；
        看到降速就把最后加的那批连接停掉（已读字节落盘、块放回队列），
        剩下的交给保留下来的那批连接下完。没有单独的测速阶段。"""
        pending = deque(todo_spans)
        pending_lock = threading.Lock()
        failure: list[BaseException] = []
        failure_lock = threading.Lock()
        workers: list[dict[str, object]] = []
        cap = int(max_threads or 32)
        limit = max(1.0, float(step_seconds or 5.0))

        def _worker(stop_ev: threading.Event) -> None:
            while not stop_ev.is_set():
                with failure_lock:
                    if failure:
                        return
                with pending_lock:
                    if not pending:
                        return
                    span = pending.popleft()
                try:
                    fetch(span, stop_ev)
                except BaseException as exc:  # noqa: BLE001
                    with failure_lock:
                        failure.append(exc)
                    with pending_lock:
                        pending.appendleft(span)
                    return
                if stop_ev.is_set():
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
                    first_window = False
                    if dead_mbps and mbps < dead_mbps:
                        err = OSError(msg("download.probe_too_slow",
                                          mbps=mbps, dead=dead_mbps))
                        try:
                            err.probe_mbps = mbps  # type: ignore[attr-defined]
                        except Exception:  # noqa: BLE001
                            pass
                        _stop_workers(list(workers))
                        raise err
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
