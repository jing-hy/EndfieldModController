# SPDX-License-Identifier: AGPL-3.0-only
"""单线路断点续传 + 分档爬坡（2026-12-12 用户要求）。

用户原话：「1 要做重试和避退，失败不清半成品，而且也要能继续下载，自动模式和强制并发模式下，
如果香蕉网很慢，就尝试慢慢增加并发数，直到降速就回退到最高速的并发」。

现场（诊断包 2026-12-10）：同一个 1019 MB 包，单连接三次分别断在 377 / 544 / 398 MB，
每次都被当成"下载失败"并且**删掉半成品** ⇒ 永远从 0 重来。32 路分块 89 秒下完。
"""
from __future__ import annotations

from pathlib import Path

from support.fakes import fake_moddl_ports

from endfieldmodcontroller.net import constants as C
from endfieldmodcontroller.usecases.net import attempt as uc_attempt


def _build_ports(transfers, state, size, threads=8, deterministic_mbps=False):
    """最小端口集：只实现 attempt_line 用到的那几个（其余按形状给空实现）。"""

    class Files:
        def work_path(self, dest):
            return Path(str(dest) + ".mcdownload")

        def adopt_existing(self, dest):
            return None

        def stat_size(self, path):
            return state["have"]

        def is_file(self, path):
            return state["have"] > 0

        def has_partial_parts(self, dest):
            return False

        def done_bytes(self, dest, size):
            return state["have"]

        def load_parts(self, dest, size):
            return set(), {}

        def clear_parts(self, dest):
            return None

        def replace(self, src, dst):
            return None

        def unlink(self, path):
            return None

        def hash_file(self, path):
            return ""

    class Http:
        def probe(self, url, *, timeout=30):
            return size, True, url, b"PK\x03\x04", "application/zip"

        def tcp_reachable(self, url, *, timeout=5.0):
            return True

    class Pacing:
        def mbps(self, size_, seconds):
            # deterministic = 把每一步都当成"正好花 1 秒"，测试里就不用真的等
            if deterministic_mbps:
                return size_ / 1048576.0
            return (size_ / 1048576.0 / seconds) if seconds > 0 else 0.0

        def recommended_threads(self, size_):
            return threads

    ports = fake_moddl_ports()
    ports.http = Http()
    ports.pacing = Pacing()
    ports.files = Files()
    ports.transfers = transfers
    ports.lines = type("L", (), {"load_cache": lambda self: {},
                                 "remember_line": lambda self, *a, **k: None})()
    ports.environment = type("E", (), {"host_of": lambda self, url: "gamebanana.com",
                                       "github_token_present": lambda self: False,
                                       "proxy": lambda self: ""})()
    return ports


class _BreakingTransfers:
    """假的下载引擎：每次"单连接"只多下 gain 字节，模拟长连接被掐断。"""

    def __init__(self, gain):
        self.gain = gain
        self.state = None
        self.size = 0
        self.calls = []

    def download_sequential(self, url, dest, *, offset=0, total=0, timeout=60,
                            progress=None, log=None, stop_after=0,
                            deadline_seconds=0, cancel=None):
        self.calls.append(offset)
        chunk = min(self.gain, self.size - self.state["have"])
        self.state["have"] += chunk
        return chunk, False, ""


def test_sequential_retries_from_breakpoint(monkeypatch):
    """★ 单连接中断后**从断点接着下**，而不是整单失败（已下的字节不白丢）。"""
    size = 4 * 1024 * 1024
    state = {"have": 0}
    transfers = _BreakingTransfers(gain=1024 * 1024)
    transfers.state, transfers.size = state, size
    ports = _build_ports(transfers, state, size)

    sleeps = []
    monkeypatch.setattr(uc_attempt.time, "sleep", lambda s: sleeps.append(s))

    logs = []
    report = uc_attempt.attempt_line(
        ports, "https://gamebanana.com/dl/1", Path("x.zip"), line=C.DIRECT,
        log=logs.append, policy="never", expected_size=size)

    assert report.ok, report.message
    assert len(transfers.calls) > 1, "断了必须重试，不能一次就判死"
    assert transfers.calls[1] > 0, "第二次必须从断点起（offset > 0）"
    assert any("从断点接着下" in line for line in logs), logs
    assert sleeps, "重试之间要退避等待"


def test_sequential_gives_up_when_line_makes_no_progress(monkeypatch):
    """★ 一次只多下几个字节 ≠ 能救：早点把线路交回上层，别拿空转把重试耗光。"""
    size = 4 * 1024 * 1024
    state = {"have": 0}
    transfers = _BreakingTransfers(gain=1024)
    transfers.state, transfers.size = state, size
    ports = _build_ports(transfers, state, size)
    monkeypatch.setattr(uc_attempt.time, "sleep", lambda s: None)

    logs = []
    report = uc_attempt.attempt_line(
        ports, "https://gamebanana.com/dl/1", Path("x.zip"), line=C.DIRECT,
        log=logs.append, policy="never", expected_size=size)

    assert not report.ok, "下不完就该如实失败"
    assert len(transfers.calls) <= 2, "没有进展就别一直试：%r" % (transfers.calls,)
    assert any("不再在它身上试" in line for line in logs), logs


def test_ramp_escalates_then_falls_back():
    """★ 慢就一档一档加并发，**加到降速就退回最好那一档**（用户原话）。"""
    size = 40 * 1024 * 1024          # 刚过爬坡门槛（32 MB）
    state = {"have": 0}
    steps = []

    class Transfers:
        def download_sequential(self, url, dest, *, offset=0, total=0, timeout=60,
                                progress=None, log=None, stop_after=0,
                                deadline_seconds=0, cancel=None):
            state["have"] += 256 * 1024        # 探测段真的下进了工作文件
            return 256 * 1024, False, "probe"

        def download_parallel(self, url, dest, *, size, start, threads, chunk=0,
                              timeout=60, progress=None, log=None, max_seconds=0,
                              cancel=None, expected_mbps=0.0, alt_urls=None):
            if max_seconds:                       # 爬坡的一档：按表给速度
                steps.append(threads)
                gain = {2: 2 << 20, 4: 4 << 20, 8: 8 << 20}.get(threads, 1 << 20)
            else:                                 # 收尾那一趟：把剩下的下完
                gain = size - state["have"]
            state["have"] = min(size, state["have"] + gain)
            return 0

    ports = _build_ports(Transfers(), state, size, deterministic_mbps=True)
    logs = []
    report = uc_attempt.attempt_line(
        ports, "https://gamebanana.com/dl/1", Path("x.zip"), line=C.DIRECT,
        log=logs.append, policy="auto", expected_size=size)

    assert report.ok, report.message
    assert steps[:3] == [2, 4, 8], "应当一档一档加：%r" % (steps,)
    assert 16 in steps, "要试过降速的那一档才知道该退回去"
    # 最后一档（收尾那一趟）不再记进 steps，所以看线程数：必须退回**最好那一档**（8 路）
    assert report.threads == 8, "最后一档必须退回最好那一档：steps=%r threads=%r" % (steps, report.threads)
    assert any("反而慢" in line for line in logs), logs