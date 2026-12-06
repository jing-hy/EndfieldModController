# SPDX-License-Identifier: AGPL-3.0-only
"""「管理器启动不起来」的兜底：接管**窗口关了、进程还在**的残骸实例。

2026-11-29 用户实测：双击管理器没反应。日志原文是
`已有实例在运行 → 本次启动退出（防多开）`，而那个"实例"其实没有窗口、
只是关窗口时没退干净（锁一直被它占着）。

修法：判"已有实例"时，**没有可见窗口 + 锁已经放了超过 ZOMBIE_LOCK_AGE** ⇒ 判定为残骸，
结束它并接管锁。刚启动几秒内还没建窗的实例不受影响（锁还很新）。
"""
from __future__ import annotations
import pytest

import json
import os
import tempfile
import time
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import app as app_mod


class _Env_ZombieReclaimTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-zombie-")
        self.root = Path(self.tmp.name)
        self.lock = self.root / "runtime" / ".mc.lock"
        self.lock.parent.mkdir(parents=True)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()

    def _write_lock(self, pid: int, age_seconds: float) -> None:
        self.lock.write_text(json.dumps({"pid": pid, "fp": "fp"}), encoding="utf-8")
        stamp = time.time() - age_seconds
        os.utime(self.lock, (stamp, stamp))

    def _run(self, killer: mock.MagicMock) -> bool:
        with mock.patch.object(app_mod, "_instance_root", return_value=self.root), \
             mock.patch.object(app_mod, "_process_fingerprint", return_value="fp"), \
             mock.patch.object(app_mod, "_our_windows", return_value=[]), \
             mock.patch.object(app_mod, "_taskkill_pid", killer), \
             mock.patch.object(app_mod, "_log_reclaim", lambda *a, **k: None):
            return app_mod._already_running()


@pytest.fixture()
def env_zombie_reclaim():
    env = _Env_ZombieReclaimTests()
    yield env
    env._teardown()


def test_old_lock_without_window_is_reclaimed(env_zombie_reclaim) -> None:
    pid = os.getppid()                      # 活着，但不是本进程
    env_zombie_reclaim._write_lock(pid, age_seconds=120)
    killer = mock.MagicMock()

    running = env_zombie_reclaim._run(killer)

    assert (not running), "窗口早关了 + 锁很老 ⇒ 该接管，不该挡住启动"
    killer.assert_called_once_with(pid)


def test_young_lock_without_window_is_left_alone(env_zombie_reclaim) -> None:
    """刚启动几秒、窗口还没建的实例必须放行（那是"正在启动"，不是残骸）。"""
    pid = os.getppid()
    env_zombie_reclaim._write_lock(pid, age_seconds=5)
    killer = mock.MagicMock()

    running = env_zombie_reclaim._run(killer)

    assert (running)
    killer.assert_not_called()
