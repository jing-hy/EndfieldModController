# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from endfieldmodcontroller import core, reshade_integration
from endfieldmodcontroller.api import EndfieldModControllerApi
from endfieldmodcontroller.config import AppConfig


class OfflineEndToEndTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-e2e-")
        self.root = Path(self.tmp.name)
        self.library = self.root / "library"
        self.runtime = self.root / "runtime"
        self.staging = self.runtime / "EFMI" / "Mods"
        self._write("陈/夏日/mod.ini", """
namespace = ChenSummer
[Constants]
global persist $cape = 0
[KeyCape]
key = no_modifiers VK_9
type = cycle
$cape = 0,1
""")
        self._write("陈/万圣/mod.ini", """
namespace = ChenHalloween
[Constants]
global persist $hat = 0
[KeyHat]
key = no_modifiers VK_7
type = cycle
$hat = 0,1
""")
        self._write("_deps/RabbitFX/mod.ini", "[Constants]\nglobal persist $enabled = 1\n")
        self.xxmi = self.root / "Resources" / "Bin" / "XXMI Launcher.exe"
        self.xxmi.parent.mkdir(parents=True)
        self.xxmi.write_bytes(b"")
        self.game = self.root / "Endfield.exe"
        self.game.write_bytes(b"")
        self.config_path = self.root / "config.json"
        AppConfig(
            library_dir=str(self.library),
            runtime_dir=str(self.runtime),
            staging_mods_dir=str(self.staging),
            xxmi_launcher=str(self.xxmi),
            game_exe=str(self.game),
            # 这条端到端链路验的是"含面板落盘"的完整流水线；面板默认载体已改成外部
            # 覆盖层（2026-11-29），这里显式声明 ReShade 载体以保住原覆盖范围。
            panel_backend="reshade",
            dependency_manifest=str(Path(__file__).resolve().parents[1] / "dependencies.json"),
        ).save(self.config_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _write(self, rel: str, text: str) -> None:
        path = self.library / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_full_offline_pipeline(self) -> None:
        api = EndfieldModControllerApi(self.config_path)
        state = api.scan()
        self.assertEqual(len(state["mods"]), 3)
        summer = next(m for m in state["mods"] if m["name"] == "夏日")
        prepare = api.prepare([summer["id"]])
        self.assertGreaterEqual(prepare["action_count"], 1)

        # Original library still has active key lines.
        original = (self.library / "陈" / "夏日" / "mod.ini").read_text(encoding="utf-8")
        self.assertIn("key = no_modifiers VK_9", original)

        # Managed staging：开关默认开 ⇒ **Mod 自带热键被锁定**（写成 `no_modifiers vk_f23`），
        # 手按原键失效、操作集中到游戏内面板 —— 治"多个 Mod 抢同一个键"。
        # 2026-10-02 晚恢复（面板已改走 F13..F24 内部通道，锁键不再影响它）。
        managed = api.config.managed_mods_path
        self.assertTrue(managed.is_dir())
        self.assertTrue((api.config.controller_dir / "controller.ini").is_file())
        staged_text = "\n".join(p.read_text(encoding="utf-8") for p in api.config.staging_mods_path.rglob("mod.ini"))
        self.assertIn("key = no_modifiers vk_f23", staged_text.lower())
        self.assertNotIn("key = no_modifiers vk_9", staged_text.lower())
        self.assertGreaterEqual(prepare["patch_count"], 1)
        # 用户的 Mod 库原件一个字节都不许动
        self.assertIn("key = no_modifiers VK_9", original)

        # 关掉开关 ⇒ 完全放手：一个键都不改写，手按原键照常（留后路）
        api.config.hotkey_takeover = False
        api.config.save()
        restored = api.prepare([summer["id"]])
        staged_text = "\n".join(p.read_text(encoding="utf-8") for p in api.config.staging_mods_path.rglob("mod.ini"))
        self.assertIn("key = no_modifiers vk_9", staged_text.lower())
        self.assertNotIn("vk_f23", staged_text.lower())
        self.assertEqual(restored["patch_count"], 0)

        # ReShade add-on and action list are deployed outside the game dir —— 且必须落在
        # **ReShade 真正会读的目录**：xxmi_extra 注入方式下就是 d3d12.dll 所在的 dlss5
        # （2026-10-01 实测 ReShade.log：`Searching for add-ons ... in '<dlss5>'`）。
        panel_dir = api.config.dlss5_path
        self.assertTrue((panel_dir / "actions.tsv").is_file())
        self.assertTrue((panel_dir / "user_ini_path.txt").is_file())
        self.assertFalse((api.config.reshade_runtime_path / "Addons" / "endfieldmodcontroller.addon").is_file())
        if reshade_integration.built_addon_path() is not None:
            self.assertTrue((panel_dir / reshade_integration.ADDON_NAME).is_file())

        # Action queue can be written and read back.
        first = prepare and json.loads((api.config.controller_dir / "actions.json").read_text(encoding="utf-8"))["actions"][0]
        core.write_action_queue(api.config.user_ini_path, str(first["id"]), "1")
        self.assertEqual(core.read_user_var(api.config.user_ini_path, "mc_controller", "controller_action"), str(first["id"]))

        # Launch preview is built without executing anything.
        # 2026-12-03 起 `launch_nogui` **默认开**；这里要验的是"关掉时只开窗口"，所以显式关。
        api.config.launch_nogui = False
        preview = api.launch_preview()
        self.assertEqual(preview["command"], [str(api.config.xxmi_launcher_path)])
        self.assertNotIn("--xxmi", preview["command"])
        self.assertNotIn("--nogui", preview["command"])

        # Rollback removes only the managed staging directory.
        rollback = api.rollback()
        self.assertFalse(managed.exists())
        self.assertIn("actions", rollback)
        self.assertTrue((self.library / "陈" / "夏日" / "mod.ini").is_file())


if __name__ == "__main__":
    unittest.main()
