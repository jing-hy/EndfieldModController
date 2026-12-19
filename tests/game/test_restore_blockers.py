# SPDX-License-Identifier: AGPL-3.0-only
"""还原游戏目录时"文件被别的进程锁住"的处理（2026-11-29 用户实测）。

用户原话：「现在还原游戏本体一直报错，但我游戏都没开」。

现场（本机取证）：
  * `Endfield.exe` 没在跑；
  * 但 `Games.exe` / `GameSDK.exe`（官方启动器与它的 SDK）在后台；
  * `d3dcompiler_47.dll` / `vulkan-1.dll` / `plugin/poser.dll` 的移动全部
    `[WinError 5] 拒绝访问`，`plugin/*_log.txt` 是 `[WinError 32]`。

映射进进程的 dll 既不能改名也不能删 ⇒ 还原必然失败。这里钉住三件事：
  1) 还原前主动收掉这些会锁文件的进程（与一键启动前关官方启动器同一套动作）；
  2) 失败时把"被其它进程占用"说明白，而不是只丢一串 WinError；
  3) 结果里回传到底收了谁（日志与界面都要能看到）。
"""
from __future__ import annotations
import pytest

import tempfile
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import core, game_clean, launcher, reshade_integration
from endfieldmodcontroller.api import EndfieldModControllerApi
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.launch import procs as launch_procs


class _Env_StopFileBlockersTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-restore-blockers-")
        self.root = Path(self.tmp.name)
        self.config = AppConfig(
            runtime_dir=str(self.root / "runtime"),
            library_dir=str(self.root / "library"),
            staging_mods_dir=str(self.root / "runtime" / "EFMI" / "Mods"),
        )

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()


@pytest.fixture()
def env_stop_file_blockers():
    env = _Env_StopFileBlockersTests()
    yield env
    env._teardown()


def test_kills_launcher_images_and_reports_them(env_stop_file_blockers) -> None:
    killed: list[str] = []
    calls = {"n": 0}

    def fake_running(names):
        calls["n"] += 1
        # 第一次：两个都在；复核那次：都没了
        return ["Games.exe", "GameSDK.exe"] if calls["n"] == 1 else []

    with mock.patch.object(launch_procs, "_running_process_names", side_effect=fake_running), \
         mock.patch.object(launch_procs, "_taskkill_image", side_effect=lambda n: killed.append(n)), \
         mock.patch.object(launcher, "_append_log", lambda *a, **k: None), \
         mock.patch.object(launcher.time, "sleep", lambda *_: None):
        stopped = launcher._stop_file_blockers_for_restore(env_stop_file_blockers.config)

    assert (stopped == ["Games.exe", "GameSDK.exe"])
    assert (killed == ["Games.exe", "GameSDK.exe"])


def test_returns_empty_when_nothing_is_running(env_stop_file_blockers) -> None:
    with mock.patch.object(launch_procs, "_running_process_names", return_value=[]), \
         mock.patch.object(launch_procs, "_taskkill_image") as kill:
        stopped = launcher._stop_file_blockers_for_restore(env_stop_file_blockers.config)
    assert (stopped == [])
    kill.assert_not_called()


def test_includes_game_dir_executables_so_platform_process_is_stopped(env_stop_file_blockers) -> None:
    """游戏目录自带的 PlatformProcess.exe 也必须收（2026-11-29 第二次现场）。

        它把同目录的 d3dcompiler_47.dll / plugin/*.dll 映射进自己的进程，于是这些文件
        既不能改名也不能删；而它根本不在托盘里 —— 所以「把托盘的都关了」仍然失败。
        """
    game = env_stop_file_blockers.root / "game"
    game.mkdir(parents=True, exist_ok=True)
    for name in ("Endfield.exe", "PlatformProcess.exe", "UnityCrashHandler64.exe"):
        (game / name).write_bytes(b"MZ")

    with mock.patch.object(reshade_integration, "detect_game_dir", lambda *a, **k: game):
        images = launcher._restore_blocker_images(env_stop_file_blockers.config)

    assert ("PlatformProcess.exe" in images)
    assert ("UnityCrashHandler64.exe" in images)
    assert ("Endfield.exe" not in images), "游戏本体不许收 —— 它在跑时由调用方直接拒绝还原"


class _Env_RestoreApiBlockerTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-restore-api-blockers-")
        self.root = Path(self.tmp.name)
        self.config_path = self.root / "config.json"
        AppConfig(
            library_dir=str(self.root / "library"),
            runtime_dir=str(self.root / "runtime"),
            staging_mods_dir=str(self.root / "runtime" / "EFMI" / "Mods"),
            dependency_manifest=str(Path(core.__file__).parents[1] / "dependencies.json"),
        ).save(self.config_path)
        self.running_patcher = mock.patch.object(
            EndfieldModControllerApi, "game_running", return_value={"running": False}
        )
        self.running_patcher.start()
        self.api = EndfieldModControllerApi(self.config_path)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.running_patcher.stop()
        self.tmp.cleanup()


@pytest.fixture()
def env_restore_api_blocker():
    env = _Env_RestoreApiBlockerTests()
    yield env
    env._teardown()


def test_restore_reports_which_processes_were_stopped(env_restore_api_blocker) -> None:
    payload = {"ok": True, "moved": [], "backup_dir": "", "message": "已备份并移走 0 项"}
    with mock.patch.object(launcher, "_stop_file_blockers_for_restore",
                           return_value=["Games.exe", "GameSDK.exe"]) as stopper, \
         mock.patch.object(game_clean, "backup_and_clean", return_value=dict(payload)):
        result = env_restore_api_blocker.api.game_clean_backup_and_clean(True)

    stopper.assert_called_once()
    assert (result["stopped_processes"] == ["Games.exe", "GameSDK.exe"])


def test_locked_files_failure_is_explained_in_plain_words(env_restore_api_blocker) -> None:
    payload = {
        "ok": False,
        "moved": [],
        "errors": ["d3dcompiler_47.dll: [WinError 5] 拒绝访问。"],
        "message": "已备份并移走 0 项",
    }
    with mock.patch.object(launcher, "_stop_file_blockers_for_restore", return_value=[]), \
         mock.patch.object(game_clean, "backup_and_clean", return_value=dict(payload)):
        result = env_restore_api_blocker.api.game_clean_backup_and_clean(True)

    assert (not result["ok"])
    assert (result["locked_by_other_process"])
    assert ("被其它进程占用" in result["message"])
    assert ("启动器" in result["message"])


def test_locked_files_name_the_process_and_kill_it(env_restore_api_blocker) -> None:
    """失败时必须点名「哪个 PID / 哪个程序」锁着文件，并结束该收的那个。

        2026-11-29 用户要求：「加个进程追踪，提示要关掉哪个」—— 原来只说「被其它进程
        占用」，用户只能去任务管理器里瞎猜（真凶是游戏目录自带的 PlatformProcess.exe）。
        """
    game_dir = env_restore_api_blocker.root / "game"
    game_dir.mkdir(parents=True, exist_ok=True)
    target = game_dir / "d3dcompiler_47.dll"
    target.write_bytes(b"MZ")
    payload = {
        "ok": False,
        "moved": [],
        "game_dir": str(game_dir),
        "failed": [{"relative": "d3dcompiler_47.dll", "error": "[WinError 5] 拒绝访问。"}],
        "errors": ["d3dcompiler_47.dll: [WinError 5] 拒绝访问。"],
        "message": "已备份并移走 0 项",
    }
    holders = {str(target): [{"pid": 9328, "name": "PlatformProcess.exe",
                              "app": "PlatformProcess.exe"}]}
    with mock.patch.object(launcher, "_stop_file_blockers_for_restore", return_value=[]), \
         mock.patch.object(game_clean, "backup_and_clean",
                            side_effect=[dict(payload), dict(payload)]) as cleaner, \
         mock.patch("endfieldmodcontroller.winlocks.lock_holders",
                    return_value=holders) as lock_probe, \
         mock.patch.object(launcher, "_restore_blocker_images",
                           return_value=["PlatformProcess.exe"]), \
         mock.patch.object(launcher, "_kill_process_ids", return_value=[9328]) as killer:
        result = env_restore_api_blocker.api.game_clean_backup_and_clean(True)

    # 第一次失败杀掉持锁进程后会自动重试一次，仍失败才把占用信息报出来。
    assert cleaner.call_count == 2
    assert lock_probe.call_count >= 1
    killer.assert_called_with([9328])
    assert (result["killed_pids"] == [9328])
    assert ("PlatformProcess.exe" in result["message"])
    assert ("PID 9328" in result["message"])
    assert ("再点一次" in result["message"])


def test_locked_files_retry_succeeds_after_killing_blocker(env_restore_api_blocker) -> None:
    """杀掉白名单持锁进程后自动重试一次，成功就不再报失败让用户手点第二次。"""
    game_dir = env_restore_api_blocker.root / "game"
    game_dir.mkdir(parents=True, exist_ok=True)
    target = game_dir / "d3dcompiler_47.dll"
    target.write_bytes(b"MZ")
    fail_payload = {
        "ok": False,
        "moved": [],
        "game_dir": str(game_dir),
        "failed": [{"relative": "d3dcompiler_47.dll", "error": "[WinError 5] 拒绝访问。"}],
        "errors": ["d3dcompiler_47.dll: [WinError 5] 拒绝访问。"],
        "message": "已备份并移走 0 项",
    }
    ok_payload = {"ok": True, "moved": [{"relative": "d3dcompiler_47.dll"}], "backup_dir": "", "message": "已备份并移走 1 项"}
    holders = {str(target): [{"pid": 9328, "name": "PlatformProcess.exe", "app": "PlatformProcess.exe"}]}
    with mock.patch.object(launcher, "_stop_file_blockers_for_restore", return_value=[]), \
         mock.patch.object(game_clean, "backup_and_clean",
                            side_effect=[dict(fail_payload), dict(ok_payload)]) as cleaner, \
         mock.patch("endfieldmodcontroller.winlocks.lock_holders", return_value=holders), \
         mock.patch.object(launcher, "_restore_blocker_images", return_value=["PlatformProcess.exe"]), \
         mock.patch.object(launcher, "_kill_process_ids", return_value=[9328]):
        result = env_restore_api_blocker.api.game_clean_backup_and_clean(True)

    assert cleaner.call_count == 2
    assert result["ok"] is True
    assert result["killed_pids"] == [9328]
