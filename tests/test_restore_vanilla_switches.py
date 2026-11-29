# SPDX-License-Identifier: AGPL-3.0-only
"""「还原游戏本体」之后**不许再自动注入**（2026-11-29 用户实测报的 bug）。

用户原话：「按了还原游戏本体之后 poser 居然还注入了，这是绝对不允许的行为，你必须把它
处理掉，而且以后都不允许发生」。

根因：净化只搬文件、**不动开关** —— 游戏目录当场清干净，但 poser_injection 仍是 True，
下一次「一键启动」又按开关把 plugin/poser.dll 与 loader proxy 铺回来；用户走官方启动器
时看到的就是这份被铺回的文件（proxy 会加载 plugin 下所有 dll）。

这里钉住三条契约：
  1) 净化成功 ⇒ 所有会往游戏目录写东西的开关必须同步关掉并落盘；
  2) 游戏正在跑 ⇒ 直接拒绝（运行中搬 dll 会因占用失败，静默部分成功正是误判来源）；
  3) 净化失败 ⇒ 明确报"没完成"和失败项，且**不关开关**（还原没做成就不该动用户选择）。
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import core, game_clean
from endfieldmodcontroller.api import EndfieldModControllerApi
from endfieldmodcontroller.config import AppConfig


class RestoreVanillaSwitchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-restore-vanilla-")
        self.root = Path(self.tmp.name)
        self.config_path = self.root / "config.json"
        self.config = AppConfig(
            library_dir=str(self.root / "library"),
            runtime_dir=str(self.root / "runtime"),
            staging_mods_dir=str(self.root / "runtime" / "EFMI" / "Mods"),
            dependency_manifest=str(Path(core.__file__).parents[1] / "dependencies.json"),
            poser_injection=True,
            secondary_motion_injection=True,
            dlss5_addon_enabled=True,
            firstperson_addon_enabled=True,
            minimal_injection=True,
            reshade_disabled=False,
        )
        self.config.save(self.config_path)
        self.running_patcher = mock.patch.object(
            EndfieldModControllerApi, "game_running", return_value={"running": False}
        )
        self.running_patcher.start()
        self.api = EndfieldModControllerApi(self.config_path)

    def tearDown(self) -> None:
        self.running_patcher.stop()
        self.tmp.cleanup()

    def _patch_backup(self, result: dict) -> mock.MagicMock:
        return mock.patch.object(game_clean, "backup_and_clean", return_value=result)

    def test_clean_disables_all_injection_switches_and_persists(self) -> None:
        payload = {"ok": True, "moved": [{"label": "d3dcompiler_47.dll"}],
                   "backup_dir": str(self.root / "backup"), "message": "已备份并移走 1 项"}
        with self._patch_backup(payload):
            result = self.api.game_clean_backup_and_clean(True)

        self.assertTrue(result["ok"])
        for key in ("poser_injection", "secondary_motion_injection", "dlss5_addon_enabled",
                    "firstperson_addon_enabled", "minimal_injection"):
            self.assertFalse(bool(getattr(self.api.config, key)), key)
        self.assertTrue(bool(self.api.config.reshade_disabled))
        self.assertIn("poser_injection", result["switches_disabled"])
        self.assertIn("下次启动不会再铺回来", result["message"])
        # 必须真的落盘：重启后仍然关着
        reloaded = AppConfig.load(self.config_path)
        self.assertFalse(bool(reloaded.poser_injection))
        self.assertTrue(bool(reloaded.reshade_disabled))

    def test_clean_refuses_while_game_is_running(self) -> None:
        self.running_patcher.stop()
        self.running_patcher = mock.patch.object(
            EndfieldModControllerApi, "game_running", return_value={"running": True}
        )
        self.running_patcher.start()
        with self._patch_backup({"ok": True, "moved": []}) as patched:
            result = self.api.game_clean_backup_and_clean(True)

        self.assertFalse(result["ok"])
        self.assertIn("正在运行", result["message"])
        patched.assert_not_called()          # 一个文件都不许动
        self.assertTrue(bool(self.api.config.poser_injection))   # 也不许偷偷关开关

    def test_partial_failure_is_reported_and_keeps_switches(self) -> None:
        payload = {"ok": False, "moved": [], "backup_dir": "",
                   "errors": ["plugin/poser.dll: 另一个程序正在使用此文件"],
                   "message": "已备份并移走 0 项"}
        with self._patch_backup(payload):
            result = self.api.game_clean_backup_and_clean(True)

        self.assertFalse(result["ok"])
        self.assertIn("没有完成", result["message"])
        self.assertIn("poser.dll", result["message"])
        self.assertTrue(bool(self.api.config.poser_injection))   # 还原没做成 ⇒ 不动用户开关


if __name__ == "__main__":
    unittest.main()