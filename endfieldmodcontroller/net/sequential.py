# SPDX-License-Identifier: AGPL-3.0-only
"""单连接下载：从 offset 起顺序读，每读一块检查一次"用户是不是点了暂停"。

返回 `(本次写入字节数, 是否被卡住打断, 说明)` —— 判定留给用例层，这里只报事实。"""
from __future__ import annotations

import time
import urllib.error
from pathlib import Path
from typing import Callable

from ..messages import msg
from . import http as _http
from . import pacing as _pacing
from .constants import POLL_SECONDS, READ_CHUNK, STALL_SECONDS, Cancelled, Log, Progress

def _download_sequential(
    url: str,
    dest: Path,
    *,
    offset: int = 0,
    total: int = 0,
    timeout: int = 60,
    progress: Progress = None,
    log: Log = None,
    stop_after: int = 0,
    deadline_seconds: float = 0,
    cancel: Callable[[], bool] | None = None,
) -> tuple[int, bool, str]:
    """单连接下载（offset 起）。

    返回 (本次写入字节数, 是否被"卡住"打断, 说明)。
    stop_after > 0 时下够这么多字节就主动停下（用于测速探测）；
    deadline_seconds > 0 时超过该秒数也停下 —— 慢线路（实测直连 0.05 MB/s
    下 1 MB 要 20 秒）不能让它把探测拖成几十秒。
    cancel 返回 True 时抛 `Cancelled`（每个数据块检查一次，够快也够省）。
    """
    headers = {"Range": f"bytes={offset}-"} if offset else {}
    written = 0
    mode = "ab" if offset else "wb"
    started = time.time()
    try:
        with _http._open(url, headers=headers, timeout=timeout) as response:
            with open(dest, mode) as fh:
                # ⚠️ **必须在循环外初始化**（2026-10-03）：放循环里会被每轮重置，
                # 于是"无数据等待"永远累计不到窗口 ⇒ 超时后无限空转。
                # 真正"多久算断流"由它累计判断；socket 超时只用作**轮询粒度**，
                # 这样每秒都能检查一次 `cancel()` ⇒ 点「暂停/终止」立刻生效。
                _seq_waited = 0.0
                _seq_window = float(STALL_SECONDS)
                # ⚠️ **`_mbps` 也必须在循环外兜底**（2026-10-07）：它原来只在
                # `if _sock is not None:` 那个分支里被赋值，而下面的
                # `response.read(_pacing._adaptive_read_size(_mbps))` 是**无条件**用的 ⇒
                # 取不到底层 socket 时（Python 版本 / TLS 包装 / 代理差异）直接
                # `UnboundLocalError: cannot access local variable '_mbps'`，下载当场中断。
                # 实测：`tests/test_dependencies.py::DependencyTests::test_update_from_url_zip`
                # 就是这个异常（它走的是真实下载路径）。
                _mbps = 0.0
                while True:
                    if cancel and cancel():
                        raise Cancelled(msg("download.cancelled_user"))
                    # ⚠️ 把 socket 超时压到"块间停顿"这个尺度（2026-10-03）：
                    # 只影响"等下一块"的等待，不会误杀慢速但活着的连接（慢线路只是块间隔长，
                    # 仍在持续给数据）。超时会抛 `TimeoutError`，由下面 except 统一转成
                    # `stalled=True` ⇒ 上层自动换镜像线路。
                    # 不这么做的话，遇到"服务器建了连接却吊着不发数据"，`read()` 会一直阻塞：
                    # 没有进度、没有换线路、日志停在"开始下载 X（138.0 MB）"—— 用户实测就是这样。
                    try:
                        _sock = getattr(getattr(getattr(response, "fp", None), "raw", None), "_sock", None)
                        if _sock is not None:
                            # ⚠️ **自适应无数据窗口**（2026-10-03）：固定 20 秒对"极慢但通"的
                            # 线路是误杀 —— 香蕉网无 VPN 时实测 0.008 MB/s，读满 256 KB 要 32 秒，
                            # 于是每块都"超时→重试→再超时"，用户看到的就是"速度出来很慢"。
                            # 这里按"已读速度"估窗口；没有速度就用下限兜底。
                            _elapsed = max(time.time() - started, 1e-6)
                            _mbps = (written / 1048576) / _elapsed if written else 0.0
                            _seq_window = _pacing._stall_window(READ_CHUNK, _mbps)
                        # ⚠️ **探测期间别拿 180 秒的窗口去等 12 秒的探测**：
                        # 有 deadline 时，单轮最多等到 deadline 剩余时间就够了。
                        if deadline_seconds:
                            _left = deadline_seconds - (time.time() - started)
                            _seq_window = max(1.0, min(_seq_window, _left))
                            # ⚠️ socket 超时用**轮询粒度**（不是整个窗口）：每秒都能检查一次 `cancel()`
                            # ⇒ 点「暂停/终止」立刻生效（原来要等整个窗口走完，实测 3 分钟）。
                            # 真正"多久算断流"由 `_seq_waited` 累计判断。
                            _sock.settimeout(POLL_SECONDS)
                    except Exception:  # noqa: BLE001 - 拿不到底层 socket 就保持原样
                        pass
                    # ⚠️ **短超时轮询**（同并行）：每秒检查一次 cancel，
                    # 累计无数据超过自适应窗口才判线路不通。
                    # ⚠️ `_seq_waited` 必须**在循环外**初始化 —— 放循环里会被每轮重置，
                    # 于是永远累计不到窗口、超时后无限空转。
                    # ⚠️ **用 `select()` 探测可读，绝不"重试 read()"**（2026-10-03）：
                    # `http.client` 的响应对象一旦超时就不能再读
                    #（`cannot read from timed out object`）。
                    if not _http._readable(response, POLL_SECONDS):
                        _seq_waited += POLL_SECONDS
                        # ⚠️⚠️ **没数据时也要检查 deadline**（2026-10-03 修「死等 180 秒才换线路」）：
                        # 探测的 `PROBE_SECONDS`(12s) 上限原来只在"成功读到一块之后"检查，
                        # 而完全没数据的线路上流程一直走这条 `continue` 分支
                        # ⇒ 那个上限形同虚设 ⇒ 只能等满 `_seq_window`（初始速度未知时是 180 秒）。
                        # 用户实测：点下载后 3 分钟无任何反应、一个字节都没进来。
                        if deadline_seconds and (time.time() - started) > deadline_seconds:
                            return written, False, (
                                f"探测超时（{deadline_seconds:.0f}s 内只下到 "
                                f"{written / 1048576:.1f} MB）")
                        if _seq_waited >= _seq_window:
                            return 0, True, (f"连接建立后 {int(_seq_waited)}s 内没有收到任何数据（线路不通）")
                        continue
                    _seq_waited = 0.0
                    # ⚠️ **同并行：读之前把预算放回去**（否则慢线路上每次 read 都 1 秒超时）
                    _http._restore_sock_timeout(response, _seq_window)
                    # 按当下速度决定这一次读多少（慢线路读小块 ⇒ 暂停秒级生效）
                    chunk = response.read(_pacing._adaptive_read_size(_mbps))
                    _http._sock_timeout(response, POLL_SECONDS)
                    if not chunk:
                        break
                    fh.write(chunk)
                    written += len(chunk)
                    if progress:
                        progress(offset + written, total)
                    if stop_after and written >= stop_after:
                        return written, False, "probe"
                    if deadline_seconds and (time.time() - started) > deadline_seconds:
                        return written, False, (
                            f"探测超时（{deadline_seconds:.0f}s 内只下到 {written / 1048576:.1f} MB）")
    except (TimeoutError, urllib.error.URLError, OSError) as exc:
        if isinstance(exc, urllib.error.HTTPError):
            exc.close()          # 带文件体：不关会漏句柄（ResourceWarning）
        if written:
            # `stalled=True` ⇒ 上层会判定这条线路不行并**自动换镜像线路**（这正是我们要的）
            return written, True, f"读取中断（已下 {written / 1048576:.1f} MB）: {exc}"
        if isinstance(exc, TimeoutError):
            # 一个字节都没收到就超时 ⇒ 同样算"线路不通"，交上层换线路。
            # 别 `raise` 出去把整次下载打成失败（那样用户只看到一句报错、也没有重试）。
            return 0, True, f"连接建立后 {STALL_SECONDS}s 内没有收到任何数据（线路不通）"
        raise
    return written, False, ""
