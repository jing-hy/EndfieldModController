# SPDX-License-Identifier: AGPL-3.0-only
"""「谁锁着这个文件」的查询（2026-11-29 用户要求：「加个进程追踪，提示要关掉哪个」）。

现场：用户点了「还原游戏本体」一直失败，报 WinError 5/32，但他在任务管理器里
**不知道该结束哪个进程** —— 真凶是游戏目录自带的 `PlatformProcess.exe`，
不在托盘里、名字也不在任何名单中。这里用 Windows 自带的 Restart Manager 反查。

用例跑**真实子进程**（不 mock API），因为要证明的是"确实能查到进程"；
非 Windows 上整类跳过。
"""
from __future__ import annotations
import pytest

import os
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from endfieldmodcontroller import winlocks


class _Env_LockHolderTests:
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_lock_holder():
    if not (os.name == "nt"):
        pytest.skip("Restart Manager 只在 Windows 上可用")
    env = _Env_LockHolderTests()
    yield env
    env._teardown()


def test_reports_the_process_holding_the_file(env_lock_holder) -> None:
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / "locked.bin"
        target.write_bytes(b"x")
        assert (winlocks.lock_holders([target]) == {}), "没人开着时不该报任何进程"

        child = subprocess.Popen([
            sys.executable, "-c",
            "import sys, time\nf = open(sys.argv[1], 'r+b')\ntime.sleep(20)\n",
            str(target),
        ])
        try:
            deadline = time.monotonic() + 10
            found: dict = {}
            while time.monotonic() < deadline:
                found = winlocks.lock_holders([target])
                if found:
                    break
                time.sleep(0.2)
            assert (found), "子进程正开着这个文件，必须查得到持锁者"
            rows = next(iter(found.values()))
            assert (child.pid in [row["pid"] for row in rows])
        finally:
            child.kill()
            child.wait()


def test_missing_file_is_ignored(env_lock_holder) -> None:
    with TemporaryDirectory() as tmp:
        assert (winlocks.lock_holders([Path(tmp) / "nope.bin"]) == {})
