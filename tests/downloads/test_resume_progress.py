# SPDX-License-Identifier: AGPL-3.0-only
"""暂停 → 继续：**进度接着走、块内已下的字节不白下**（2026-12-12 用户实测）。

用户原话：「下载页暂停不应该专门弹窗，如果暂停后再继续，进度条又会从零开始」。

根因：分块下载按「整块」记账，块最小 2 MiB，块内已读到的字节**只存在内存里**
⇒ 点一次暂停就白读一整块；续传起点退回上一个整块（几 MB 的 Mod 等于从头来），
界面上的百分比也跟着回到 0。

修法：暂停那一刻把块内已写入的那一段落盘并记进 sidecar 的 `partial`，
续传从它后面接着读、进度也从它接着报。

要守住的三条：
1. 暂停后 sidecar 里**有** `partial`（块内已写区间），不是空的；
2. 继续后**第一个**进度回调就接着上次的字节数走，不能是 0 / 只剩尾巴那一小块；
3. 续传出来的文件与源文件**逐字节一致**（续传最容易出坏包，这条不能松）。
"""
from __future__ import annotations

import http.server
import io
import socketserver
import threading
import time
import zipfile
from pathlib import Path

import pytest

from endfieldmodcontroller import fastnet

SIZE = 6_000_000


def _zip_bytes(size: int) -> bytes:
    """造一个真的 zip（`moddl.download` 会先嗅包，假数据会被判成「不是 zip」）。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("payload.bin", bytes(range(256)) * (size // 256))
    return buf.getvalue()


DATA = _zip_bytes(SIZE)


class _SlowHandler(http.server.BaseHTTPRequestHandler):
    """支持 Range、每 32 KB 睡一会儿 —— 让「暂停」能落在**某个块的中途**。"""

    def log_message(self, *args):        # noqa: D102
        pass

    def do_GET(self):                    # noqa: N802
        rng = self.headers.get("Range")
        start, end = 0, len(DATA) - 1
        if rng and rng.startswith("bytes="):
            first, _, last = rng[6:].partition("-")
            start = int(first) if first else 0
            end = int(last) if last else len(DATA) - 1
        body = DATA[start:end + 1]
        self.send_response(206 if rng else 200)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Accept-Ranges", "bytes")
        if rng:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, len(DATA)))
        self.end_headers()
        step = 32 * 1024
        for offset in range(0, len(body), step):
            try:
                self.wfile.write(body[offset:offset + step])
                self.wfile.flush()
            except OSError:
                return
            time.sleep(0.005)


@pytest.fixture()
def slow_server():
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _SlowHandler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield "http://127.0.0.1:%d/mod.zip" % server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()


def test_resume_keeps_progress_and_bytes(tmp_path: Path, slow_server: str) -> None:
    """暂停后再继续：进度接着上次的字节数走，且最终文件与源逐字节一致。

    用 `policy="always"` 直接走并发分块 —— 只有它按「整块」记账，才谈得上"块内已下"。
    （单连接那条路本来就是边下边写，续传天然接着走。）
    """
    dest = tmp_path / "mod.zip"
    stopper = {"stop": False}

    def maybe_pause(done: int, total: int) -> None:
        """等过了「单连接探测」那一兆，再往前 400 KB 就"点暂停"。

        ⚠️ 必须越过探测段：探测走单连接（边下边写，天然可续），
        真正按「整块」记账的是**并发分块**那一段 —— 那才是这次要守的地方。
        """
        if done >= (1 << 20) + 400_000:
            stopper["stop"] = True

    with pytest.raises(fastnet.Cancelled):
        fastnet.download(slow_server, dest, policy="always", progress=maybe_pause,
                         cancel=lambda: stopper["stop"])

    from endfieldmodcontroller.net import parts as _parts
    work = tmp_path / "mod.zip.mcdownload"
    _done, partial = _parts._load_parts(work, len(DATA))
    assert partial, (
        "暂停后 sidecar 里没有「块内已写」记录 ⇒ 续传会从头下；目录内容 "
        + str(sorted(p.name for p in tmp_path.iterdir())))
    # partial = {块起点: 已写到哪}；把各块已写的字节数加起来才是"续传真能跳过多少"
    paused_bytes = sum(written - start_at + 1 for start_at, written in partial.items())

    seen_second = []
    fastnet.download(slow_server, dest, policy="always",
                     progress=lambda done, total: seen_second.append(done),
                     cancel=lambda: False)
    assert seen_second, "继续后一次进度回调都没有"
    assert seen_second[0] >= paused_bytes * 0.9, (
        "继续后第一条进度回调只有 %d 字节（暂停时已下 %d）—— 进度条又从零开始了"
        % (seen_second[0], paused_bytes))
    assert dest.read_bytes() == DATA, "续传出来的文件与源不一致（坏包）"
