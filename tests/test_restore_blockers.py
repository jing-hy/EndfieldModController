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

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import core, game_clean, launcher, reshade_integration
from endfieldmodcontroller.api import EndfieldModControllerApi
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.launch import procs as launch_procs


class StopFileBlockersTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-restore-blockers-")
        self.root = Path(self.tmp.name)
        self.config = AppConfig(
            runtime_dir=str(self.root / "runtime"),
            library_dir=str(self.root / "library"),
            staging_mods_dir=str(self.root / "runtime" / "EFMI" / "Mods"),
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_kills_launcher_images_and_reports_them(self) -> None:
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
            stopped = launcher._stop_file_blockers_for_restore(self.config)

        self.assertEqual(stopped, ["Games.exe", "GameSDK.exe"])
        self.assertEqual(killed, ["Games.exe", "GameSDK.exe"])

    def test_returns_empty_when_nothing_is_running(self) -> None:
        with mock.patch.object(launch_procs, "_running_process_names", return_value=[]), \
             mock.patch.object(launch_procs, "_taskkill_image") as kill:
            stopped = launcher._stop_file_blockers_for_restore(self.config)
        self.assertEqual(stopped, [])
        kill.assert_not_called()


    def test_includes_game_dir_executables_so_platform_process_is_stopped(self) -> None:
        """游戏目录自带的 PlatformProcess.exe 也必须收（2026-11-29 第二次现场）。

        它把同目录的 d3dcompiler_47.dll / plugin/*.dll 映射进自己的进程，于是这些文件
        既不能改名也不能删；而它根本不在托盘里 —— 所以「把托盘的都关了」仍然失败。
        """
        game = self.root / "game"
        game.mkdir(parents=True, exist_ok=True)
        for name in ("Endfield.exe", "PlatformProcess.exe", "UnityCrashHandler64.exe"):
            (game / name).write_bytes(b"MZ")

        with mock.patch.object(reshade_integration, "detect_game_dir", lambda *a, **k: game):
            images = launcher._restore_blocker_images(self.config)

        self.assertIn("PlatformProcess.exe", images)
        self.assertIn("UnityCrashHandler64.exe", images)
        self.assertNotIn("Endfield.exe", images, "游戏本体不许收 —— 它在跑时由调用方直接拒绝还原")

class RestoreApiBlockerTests(unittest.TestCase):
    def setUp(self) -> None:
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

    def tearDown(self) -> None:
        self.running_patcher.stop()
        self.tmp.cleanup()

    def test_restore_reports_which_processes_were_stopped(self) -> None:
        payload = {"ok": True, "moved": [], "backup_dir": "", "message": "已备份并移走 0 项"}
        with mock.patch.object(launcher, "_stop_file_blockers_for_restore",
                               return_value=["Games.exe", "GameSDK.exe"]) as stopper, \
             mock.patch.object(game_clean, "backup_and_clean", return_value=dict(payload)):
            result = self.api.game_clean_backup_and_clean(True)

        stopper.assert_called_once()
        self.assertEqual(result["stopped_processes"], ["Games.exe", "GameSDK.exe"])

    def test_locked_files_failure_is_explained_in_plain_words(self) -> None:
        payload = {
            "ok": False,
            "moved": [],
            "errors": ["d3dcompiler_47.dll: [WinError 5] 拒绝访问。"],
            "message": "已备份并移走 0 项",
        }
        with mock.patch.object(launcher, "_stop_file_blockers_for_restore", return_value=[]), \
             mock.patch.object(game_clean, "backup_and_clean", return_value=dict(payload)):
            result = self.api.game_clean_backup_and_clean(True)

        self.assertFalse(result["ok"])
        self.assertTrue(result["locked_by_other_process"])
        self.assertIn("被其它进程占用", result["message"])
        self.assertIn("启动器", result["message"])


    def test_locked_files_name_the_process_and_kill_it(self) -> None:
        """失败时必须点名「哪个 PID / 哪个程序」锁着文件，并结束该收的那个。

        2026-11-29 用户要求：「加个进程追踪，提示要关掉哪个」—— 原来只说「被其它进程
        占用」，用户只能去任务管理器里瞎猜（真凶是游戏目录自带的 PlatformProcess.exe）。
        """
        game_dir = self.root / "game"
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
             mock.patch.object(game_clean, "backup_and_clean", return_value=dict(payload)), \
             mock.patch("endfieldmodcontroller.winlocks.lock_holders",
                        return_value=holders) as lock_probe, \
             mock.patch.object(launcher, "_restore_blocker_images",
                               return_value=["PlatformProcess.exe"]), \
             mock.patch.object(launcher, "_kill_process_ids", return_value=[9328]) as killer:
            result = self.api.game_clean_backup_and_clean(True)

        lock_probe.assert_called_once()
        killer.assert_called_once_with([9328])
        self.assertEqual(result["killed_pids"], [9328])
        self.assertIn("PlatformProcess.exe", result["message"])
        self.assertIn("PID 9328", result["message"])
        self.assertIn("再点一次", result["message"])

if __name__ == "__main__":
    unittest.main()

