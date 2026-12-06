# SPDX-License-Identifier: AGPL-3.0-only
"""节奏控制：单次读多少、多久没数据算断流、线程开几个、谁的字节算谁的。

这些量都由实测速度决定，纯算术，不碰 IO —— 所以测试可以直接调它们。"""
from __future__ import annotations

from .constants import (
    MAX_THREADS,
    MIN_READ_CHUNK,
    READ_CHUNK,
    STALL_WINDOW_MAX,
    STALL_WINDOW_MIN,
)

def _mbps(size: int, seconds: float) -> float:
    return (size / 1048576.0 / seconds) if seconds > 0 else 0.0


def _adaptive_read_size(mbps: float) -> int:
    """这一次 `read()` 读多少字节：按"约 1.5 秒的数据量"自适应（2026-10-06 加）。

    **为什么必须自适应**：`read(n)` 会阻塞到"读满 n"或 socket 超时，而 socket 超时
    必须设得比"读满一块"更长 —— 因为 `http.client` 的响应对象**一旦超时就不能再读**
    （见 `_readable` 的说明），所以不能靠"短超时 + 重试 read"来提升响应性。
    ⇒ **单次 read 的时长 = 用户点「暂停 / 终止」后要等多久才真的停**。
    固定 256 KB 在香蕉网那种 0.008 MB/s 的线路上要 30 多秒：实测
    `10:43:29 点暂停 → 10:44:02 才「下载已终止」`（33 秒），用户反馈「按了暂停，实际没有暂停」。

    改成"约 1.5 秒的量"之后：慢线路读小块（下限 `MIN_READ_CHUNK`）⇒ 暂停 1~2 秒级生效；
    快线路照旧用满 `READ_CHUNK`（对本就毫秒级的读取没有影响）。
    """
    if mbps <= 0:
        return READ_CHUNK
    target = int(mbps * 1048576 * 1.5)
    return max(MIN_READ_CHUNK, min(READ_CHUNK, target))


def _chunk_mbps(attempt_read: int, elapsed: float) -> float:
    """**本块本轮**的实测速度（MB/s）；还没有可用的字节时返回 0。

    ⚠️ 2026-11-28 修：以前内核里写的是
        `(state["live"] / 1MB) / (now - 本块开始时间)`
    —— `state["live"]` 是**全部线程**的累计字节，除以**本块**的耗时 ⇒ 20 条并发时
    速度虚高几十倍 ⇒ 停顿窗口被压到 20 秒下限 ⇒ 慢线路上每块都"20s 没数据"超时，
    重试 4 次后整单失败（用户现场：994.9/994.9 MB 却报分块重试失败）。
    只认本块本轮的数字，别的线程的进度不参与这条判据。
    """
    if attempt_read <= 0 or elapsed <= 0:
        return 0.0
    return (attempt_read / 1048576) / elapsed


def _discard_unflushed(state: dict, attempt_read: int) -> None:
    """重试前把"本轮读到、但没落盘"的字节从 `live` 扣回去（**必须在锁内调用**）。

    ⚠️ 2026-11-28 修：不扣的话重试会再读一遍同一段，`n + live` 越滚越高直到顶满 `size`
    ⇒ 界面显示 994.9 MB / 994.9 MB，而那个块其实没下完，任务随后整单失败。
    """
    if attempt_read > 0:
        state["live"] = max(0, int(state.get("live") or 0) - int(attempt_read))


def _stall_window(piece_bytes: int, mbps: float) -> float:
    """按"这块有多大 ÷ 已知速度"算出**合理的无数据等待窗口**（秒）。

    为什么需要：固定 20 秒对**极慢但通**的线路是误杀 —— 0.008 MB/s 时读满 256 KB
    就要 32 秒，于是每一块都会"超时→重试→再超时"。这里给一个与速度匹配的窗口，
    同时用 `STALL_WINDOW_MAX` 兜住（真断流不能无限等）。
    """
    if mbps <= 0:
        return float(STALL_WINDOW_MAX)
    # 单次 read 的期望耗时（READ_CHUNK 一小块）再放宽若干倍，留出抖动余量
    expected = (READ_CHUNK / 1048576) / mbps            # 读一小块要几秒
    window = max(STALL_WINDOW_MIN, min(STALL_WINDOW_MAX, expected * 8))
    # 也别小于"整块 ÷ 速度"的很小一部分（大块时读循环是连续的，按小块算就够）
    return float(window)


def recommended_threads(size: int) -> int:
    """按体积给并发数。

    2026-09-27 实测（27.6 MB、镜像线路 gh.xmly.dev）：
        单连接 0.71 MB/s → 8 连接 3.21 MB/s → 16 连接 3.96 MB/s
    即并发是主要提速手段（5.6 倍），所以这里给得比以前大方；
2026-10-03：上限从 20 提到 32（实测"4 条不够、十几条才吃满"，大包常顶到上限）；
    同时实测"多线路混合"反而更慢（被慢线路拖累），所以只加连接、不铺线路。
    """
    by_size = max(1, size // (1536 * 1024))          # 每 1.5 MB 一个连接
    return int(max(8, min(MAX_THREADS, by_size)))
