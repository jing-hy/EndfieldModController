# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations
import pytest

import tempfile
from pathlib import Path

from endfieldmodcontroller import core


class _Env_CoreTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-core-")
        self.root = Path(self.tmp.name)
        self.library = self.root / "library"
        self.staging = self.root / "staging"
        self._write("陈/夏日/mod.ini", """
        namespace = ChenSummer
        [Constants]
        global persist $cape = 0
        global persist $bag = 1
        [KeyCape]
        key = no_modifiers VK_9
        type = cycle
        $cape = 0,1
        [KeyBag]
        key = no_modifiers VK_8
        run = CommandListToggleBag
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
        self._write("_deps/RabbitFX/mod.ini", """
        [Constants]
        global persist $enabled = 1
        """)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()

    def _write(self, rel: str, text: str) -> Path:
        path = self.library / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


@pytest.fixture()
def env_core():
    env = _Env_CoreTests()
    yield env
    env._teardown()


def test_scan_and_actions(env_core) -> None:
    mods = core.scan_library(env_core.library, env_core.staging)
    by_name = {m.name: m for m in mods}
    assert (len(mods) == 3)
    assert (by_name["RabbitFX"].kind == "dependency")
    assert (len(by_name["夏日"].actions) >= 2)
    kinds = {a.kind for a in by_name["夏日"].actions}
    assert ("cycle" in kinds)
    assert ("command" in kinds)


def test_full_command_list_namespace(env_core) -> None:
    mods = core.scan_library(env_core.library, env_core.staging)
    summer = next(m for m in mods if m.name == "夏日")
    command = next(a for a in summer.actions if a.kind == "command")
    assert (command.run_command_full == "CommandList\\ChenSummer\\ToggleBag")


def test_patch_and_restore(env_core) -> None:
    mods = core.scan_library(env_core.library, env_core.staging)
    summer = next(m for m in mods if m.name == "夏日")
    original = (summer.path / "mod.ini").read_text(encoding="utf-8")
    records = core.patch_mod_hotkeys(summer.path, env_core.root / "backups", summer.id)
    patched = (summer.path / "mod.ini").read_text(encoding="utf-8")
    assert ("key = no_modifiers vk_f23" in patched.lower())
    assert ("[key" in patched.lower())
    core.restore_mod_hotkeys(summer.path, records)
    assert ((summer.path / "mod.ini").read_text(encoding="utf-8") == original)


def test_user_ini_action_queue(env_core) -> None:
    user_ini = env_core.root / "EFMI" / "d3dx_user.ini"
    core.write_action_queue(user_ini, "123", "1")
    assert (core.read_user_var(user_ini, "mc_controller", "controller_action") == "123")
    core.write_action_queue(user_ini, "456", "0")
    assert (core.read_user_var(user_ini, "mc_controller", "controller_action") == "456")
    text = user_ini.read_text(encoding="utf-8")
    assert (text.count("$\\mc_controller\\controller_action") == 1)


def test_path_guard(env_core) -> None:
    game_dir = env_core.root / "game"
    game_dir.mkdir()
    guard = core.PathGuard()
    guard.add_allowed(env_core.root)
    guard.add_forbidden(game_dir)
    guard.assert_writable(env_core.root / "safe.txt")
    with pytest.raises(core.PathGuardError):
        guard.assert_writable(game_dir / "d3dx.ini")


def test_dependency_detection_from_ini_text(env_core) -> None:
    mods = core.scan_library(env_core.library, env_core.staging)
    summer = next(m for m in mods if m.name == "夏日")
    # ⚠️ 2026-10-02 改：引用必须写在**正文**里 —— 只写在**注释**里不算引用。
    # 旗袍那句「Draw-local isolation from optional RabbitFX bindings」就是在声明
    # "不依赖"，早期判据扫全文把它当成引用 ⇒ 误激活 RabbitFX ⇒ 游戏崩在着色器编译器
    # （用户移走 RabbitFX 后「现在可以进入了，确认生效」）。所以这条测试现在**同时**
    # 钉住两件事：注释不算、正文算。
    (summer.path / "README.ini").write_text(
        "; note: this mod deliberately does NOT use RabbitFX\n"
            "Resource\\RabbitFX\\FXMap = ref Resource-mask\n",
        encoding="utf-8",
    )
    names = core.collect_required_dependency_names([])
    assert (names == [])
    mods = core.scan_library(env_core.library, env_core.staging)
    names = core.collect_required_dependency_names(mods)
    assert ("RabbitFX" in names)


def test_flat_layout_and_cover(env_core) -> None:
    flat = env_core.root / "flat-library"
    mod = flat / "18+陈千语多服装切换"
    mod.mkdir(parents=True)
    (mod / "mod.ini").write_text("[Constants]\nglobal persist $x = 0\n", encoding="utf-8")
    (mod / "preview.png").write_bytes(b"\x89PNG\r\n")
    mods = core.scan_library(flat, env_core.staging)
    assert (len(mods) == 1)
    assert (mods[0].group == "陈千语")
    assert (mods[0].cover_path is not None)
    assert (mods[0].cover_path.name == "preview.png")


def test_launch_helpers(env_core) -> None:
    cmd = core.build_xxmi_launch_command(Path("XXMI Launcher.exe"), Path("Endfield.exe"))
    assert (cmd == ["XXMI Launcher.exe", "--nogui", "--xxmi", "EFMI", "Endfield.exe"])
    env = core.build_reshade_launch_env(env_core.root / "runtime")
    assert (env["RESHADE_BASE_PATH_OVERRIDE"].endswith("reshade"))
