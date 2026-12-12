# SPDX-License-Identifier: AGPL-3.0-only
"""分块失败只重下「这一块最后那一点」，其余已落盘的块一个字节都不动（2026-12-13）。

用户原话：「有没有办法如果下失败只删除每块最后一点」。

以前每个分块失败时，这一轮读到的东西只活在内存的 `buf` 里 —— 一失败就整段丢掉，
重试又从**块首**重来。慢线路上每块 4 MB、还老在最容易出事的地方失败，
等于把已经下到的那几 MB 反复白扔。

现在：失败时先把这一轮读到的**落盘**，然后从它后面接着 Range —— 失败代价只剩
"这一块里还没下到的那一小截"。这里守的就是这条：
  ① 重试的起点**落在块内部**（不是块边界）；
  ② 最终文件内容与源**逐字节一致**（错位拼接会让内容坏而长度却对得上，这条是底线）。
"""
from __future__ import annotations

import http.server
import socketserver
import threading
from pathlib import Path

import pytest

from endfieldmodcontroller import fastnet

PIECE = 1 << 20                      # 让块 = 1 MB，好观察"块内续传"
DROP_AT = 300 * 1024                 # 每条被掐的连接只给 300 KB
DROP_TIMES = 6                       # 只掐前 6 条连接，之后正常给（否则永远下不完）
BODY = b"PK\x03\x04" + bytes((i * 37 + 11) % 251 for i in range(PIECE * 8))[4:]


class _DropHandler(http.server.BaseHTTPRequestHandler):
    """Range 语义完全正常，但前 N 条连接只给 DROP_AT 字节就断（模拟中途失败）。"""

    starts: list[int] = []
    lock = threading.Lock()
    left = DROP_TIMES

    def log_message(self, *args: object) -> None:
        pass

    def do_GET(self) -> None:                                  # noqa: N802
        raw = self.headers.get("Range") or ""
        start, end = 0, len(BODY) - 1
        if raw.startswith("bytes="):
            head, _, tail = raw[6:].partition("-")
            start = int(head) if head else 0
            end = int(tail) if tail else len(BODY) - 1
        with _DropHandler.lock:
            _DropHandler.starts.append(start)
            drop = _DropHandler.left > 0
            if drop:
                _DropHandler.left -= 1
        piece = BODY[start:end + 1]
        self.send_response(206 if raw else 200)
        self.send_header("Content-Length", str(len(piece)))
        self.send_header("Accept-Ranges", "bytes")
        if raw:
            self.send_header("Content-Range",
                             f"bytes {start}-{end}/{len(BODY)}")
        self.send_header("Content-Type", "application/zip")
        self.end_headers()
        try:
            self.wfile.write(piece[:DROP_AT] if drop else piece)
            self.wfile.flush()
            if drop:
                self.close_connection = True
        except OSError:
            pass


@pytest.fixture()
def drop_server():
    _DropHandler.starts = []
    _DropHandler.left = DROP_TIMES
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _DropHandler)
    srv.daemon_threads = True
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{port}/x.zip"
    finally:
        srv.shutdown()
        srv.server_close()


def test_retry_resumes_inside_the_chunk(tmp_path: Path, drop_server: str) -> None:
    """★ 分块失败后从**块内部**接着下，不是从块首重来；最终内容必须逐字节一致。"""
    dest = tmp_path / "x.zip"
    fastnet._download_parallel(
        drop_server, dest, size=len(BODY), start=0, threads=2,
        chunk=PIECE, timeout=20, log=lambda _m: None)

    assert dest.read_bytes() == BODY, "内容必须与源逐字节一致（错位拼接会坏包）"
    assert not (tmp_path / "x.zip.mcparts.json").exists(), "下完了就该清掉分块记录"

    starts = sorted(set(_DropHandler.starts))
    inside = [s for s in starts if s % PIECE != 0 and 0 < s < len(BODY)]
    assert inside, ("重试应当从块内部接着下，实际起点全是块边界：%r" % (starts,))