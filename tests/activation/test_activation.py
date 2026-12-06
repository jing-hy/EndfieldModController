# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations
import pytest

import tempfile
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import activation, core


class _Env_ActivationTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-act-")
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
def env_activation():
    env = _Env_ActivationTests()
    yield env
    env._teardown()


def test_conflict_resolution(env_activation) -> None:
    mods = core.scan_library(env_activation.library, env_activation.staging)
    chars = [m for m in mods if m.kind == "character"]
    active, report = activation.resolve_active_set(mods, [m.id for m in chars])
    assert (len([m for m in active if m.kind == "character"]) == 1)
    assert (len(report.dropped) == 1)


def test_dependency_activated_only_when_required(env_activation) -> None:
    """依赖按需激活：没有被 requires 引用到的依赖不进 active 集合。

        2026-09-27 修正 —— 原先 `resolve_active_set` 无条件取 `_deps` 下全部依赖，
        与用户选了什么无关。于是只选一个不需要依赖的 Mod，也会被动背上会改写游戏
        shader 的库（RabbitFX 的 [ShaderRegex*] 段），游戏直接闪退；而手动把 Mod
        放进 Mods 目录时这些依赖并不存在，所以不崩 —— 用户正是这么发现的。
        """
    mods = core.scan_library(env_activation.library, env_activation.staging)
    chars = [m for m in mods if m.kind == "character"]
    active, report = activation.resolve_active_set(mods, [m.id for m in chars])
    assert (not any(m.kind == "dependency" for m in active))
    assert (report.dependencies == [])


def test_dependency_activated_when_required(env_activation) -> None:
    """被 requires 真正引用到的依赖仍必须激活（含传递依赖）。

        ⚠️ 显式关掉"跳过已知有害依赖"：本测试的依赖 fixture 名字里就含 `rabbitfx`，
        而默认开启的那道闸（用户 2026-10-02 要求「自动不加载默认开」）会把它挡住 ——
        那是另一条独立行为，由 `test_dependency_activation.py` 里的专项测试覆盖。
        """
    mods = core.scan_library(env_activation.library, env_activation.staging)
    char = next(m for m in mods if m.kind == "character")
    dep = next(m for m in mods if m.kind == "dependency")
    char.requires = [dep.name]
    active, report = activation.resolve_active_set(
        mods, [char.id], skip_known_bad_dependencies=False
    )
    assert (dep.id in [m.id for m in active])
    assert (report.dependencies == [dep.id])


def test_stage_does_not_touch_library(env_activation) -> None:
    env_activation.staging.mkdir(parents=True, exist_ok=True)
    keep = env_activation.staging / "keep_me.txt"
    keep.write_text("unmanaged", encoding="utf-8")
    mods = core.scan_library(env_activation.library, env_activation.staging)
    summer = next(m for m in mods if m.name == "夏日")
    original = (summer.path / "mod.ini").read_bytes()
    result = activation.stage_and_prepare(env_activation.library, env_activation.staging, env_activation.runtime, selected_ids=[summer.id])
    assert (keep.is_file())
    assert (len(result["actions_manifest"]["actions"]) >= 1)
    assert ((summer.path / "mod.ini").read_bytes() == original)
    staged_text = "\n".join(p.read_text(encoding="utf-8") for p in env_activation.staging.rglob("mod.ini"))
    assert ("[key" in staged_text.lower())
    assert ((Path(result["reshade_dir"]) / "actions.tsv").is_file())
    assert ((Path(result["reshade_dir"]) / "user_ini_path.txt").is_file())


def test_stage_keeps_original_hotkeys_by_default(env_activation) -> None:
    """**默认不再改写 Mod 热键**（2026-10-01 用户拍板：「那个控制面板还没做好，
        在此之前先恢复快捷键」）。

        以前 staging 会把每个 Mod 的 `[Key*]` 一律改成 `no_modifiers VK_F23` —— 本意是
        把操作权交给控制器面板，但那个面板（自研 ReShade addon）既没随包、也没装进
        ReShade 真正读取的目录，于是"键被改死了、面板却不存在"，Mod 自带的快捷键与
        `CTRL 0`／`ALT 1` 那类控制菜单全都用不了。
        """
    env_activation.staging.mkdir(parents=True, exist_ok=True)
    mods = core.scan_library(env_activation.library, env_activation.staging)
    summer = next(m for m in mods if m.name == "夏日")
    result = activation.stage_and_prepare(env_activation.library, env_activation.staging, env_activation.runtime, selected_ids=[summer.id])

    assert (result["patch_count"] == 0)
    staged = [p for p in env_activation.staging.rglob("mod.ini")]
    assert (staged)
    for path in staged:
        text = path.read_text(encoding="utf-8").lower()
        assert ("vk_f23" not in text), f"{path} 的热键不该被改写"
        assert ("no_modifiers vk_9" in text)      # 测试 Mod 自带的键保持原样


def test_hotkey_lock_applies_when_asked_and_switch_is_on(env_activation) -> None:
    """开关打开时**真的锁键**（2026-10-02 晚恢复「Mod 快捷键锁定」，默认开）。

        锁键 = 把 Mod 的 `key` 行改写成 `no_modifiers vk_f23`，手按原键失效、操作集中到
        游戏内面板 —— 这样**多个 Mod 抢同一个真实键**时不会互相干扰（用户原话：
        「解释为 mod 间快捷键可能冲突，上锁可以从 mod 菜单调整，避免冲突」）。

        面板现在走 **F13..F24 内部通道**（切档逻辑注入在 Mod 自己的 ini 里），
        **与 Mod 的 `key` 段无关** ⇒ 锁键不影响面板（这正是它今天能重新启用的原因）。
        """
    env_activation.staging.mkdir(parents=True, exist_ok=True)
    mods = core.scan_library(env_activation.library, env_activation.staging)
    summer = next(m for m in mods if m.name == "夏日")
    result = activation.stage_and_prepare(
        env_activation.library, env_activation.staging, env_activation.runtime,
        selected_ids=[summer.id], hotkey_takeover=True,
    )
    assert (result["patch_count"] >= 1)
    staged_text = "\n".join(p.read_text(encoding="utf-8") for p in env_activation.staging.rglob("mod.ini"))
    assert ("key = no_modifiers vk_f23" in staged_text.lower())
    # 无论如何，用户的 Mod 库原件一个字节都不许动
    assert ((summer.path / "mod.ini").read_text(encoding="utf-8").lower().count("vk_f23") == 0)


def test_hotkey_lock_off_keeps_original_keys(env_activation) -> None:
    """开关关掉（或总闸 `HOTKEY_LOCK_ENABLED` 关掉）时**一个键都不许改写** ——
        用户要留后路：不想锁就完全恢复成"手按原键"。
        """
    env_activation.staging.mkdir(parents=True, exist_ok=True)
    mods = core.scan_library(env_activation.library, env_activation.staging)
    summer = next(m for m in mods if m.name == "夏日")
    for takeover, enabled in ((False, True), (True, False)):
    # 原 unittest subTest：失败粒度合并到本用例（pytest 下不再拆）
        with mock.patch.object(core, "HOTKEY_LOCK_ENABLED", enabled):
            result = activation.stage_and_prepare(
                env_activation.library, env_activation.staging, env_activation.runtime,
                selected_ids=[summer.id], hotkey_takeover=takeover,
            )
        assert (result["patch_count"] == 0)
        staged_text = "\n".join(
            p.read_text(encoding="utf-8") for p in env_activation.staging.rglob("mod.ini")
        )
        assert ("vk_f23" not in staged_text.lower())
        assert ("no_modifiers vk_9" in staged_text.lower())


def test_allow_same_character_keeps_all(env_activation) -> None:
    """**强行关闭角色 Mod 互斥**后，同角色的 Mod 全部保留（用户 2026-10-01 要求：
        「mod 库上面加一个拨钮，强行关闭角色 mod 互斥…便于部分同角色但不冲突的 mod」）。"""
    mods = core.scan_library(env_activation.library, env_activation.staging)
    chars = [m for m in mods if m.kind == "character"]
    assert (len(chars) == 2)          # 陈/夏日 + 陈/万圣（同角色）

    # 默认：互斥生效，只留一个
    active_default, report_default = activation.resolve_active_set(mods, [m.id for m in chars])
    assert (len([m for m in active_default if m.kind == "character"]) == 1)
    assert (len(report_default.dropped) == 1)

    # 关闭互斥：两个都留下，且不报 dropped
    active, report = activation.resolve_active_set(
        mods, [m.id for m in chars], allow_same_character=True
    )
    assert (len([m for m in active if m.kind == "character"]) == 2)
    assert (report.dropped == [])


def test_stage_and_prepare_respects_same_character_switch(env_activation) -> None:
    """开关要一路传到 staging：打开后 Mods 目录里真的会出现两个同角色 MC_ 产物。"""
    env_activation.staging.mkdir(parents=True, exist_ok=True)
    mods = core.scan_library(env_activation.library, env_activation.staging)
    ids = [m.id for m in mods if m.kind == "character"]

    activation.stage_and_prepare(env_activation.library, env_activation.staging, env_activation.runtime, selected_ids=ids)
    assert (len([d for d in env_activation.staging.glob("MC_*") if d.is_dir() and d.name != "MC_Controller"]) == 1)

    activation.stage_and_prepare(
        env_activation.library, env_activation.staging, env_activation.runtime,
        selected_ids=ids, allow_same_character=True,
    )
    assert (len([d for d in env_activation.staging.glob("MC_*") if d.is_dir() and d.name != "MC_Controller"]) == 2)


def test_user_ini_follows_builtin_staging_layout(env_activation) -> None:
    """Regression: user_ini_path must track the staging root, not runtime_dir.

        With the built-in runtime the staging root is
        <runtime>/builtin/XXMI/EFMI/Mods, so a runtime_dir-based default wrote
        the action queue to <runtime>/EFMI/d3dx_user.ini and the ReShade add-on
        silently lost every click.  This failed before the fix.
        """
    builtin_staging = env_activation.runtime / "builtin" / "XXMI" / "EFMI" / "Mods"
    builtin_staging.mkdir(parents=True, exist_ok=True)
    mods = core.scan_library(env_activation.library, builtin_staging)
    summer = next(m for m in mods if m.name == "夏日")
    result = activation.stage_and_prepare(
        env_activation.library, builtin_staging, env_activation.runtime, selected_ids=[summer.id]
    )
    user_ini = Path(result["user_ini_path"]).resolve()
    assert (user_ini.parent == builtin_staging.parent.resolve())
    assert (user_ini.name == "d3dx_user.ini")
    advertised = (Path(result["reshade_dir"]) / "user_ini_path.txt").read_text(encoding="utf-8").strip()
    assert (Path(advertised).resolve() == user_ini)
