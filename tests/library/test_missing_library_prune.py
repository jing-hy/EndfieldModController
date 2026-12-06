# SPDX-License-Identifier: AGPL-3.0-only
"""用户手动删掉 Mod 库里的文件之后，启动前不该再误报"崩溃风险"。

用户 2026-10-01 反馈：「如果手动删 mod 库中文件，会导致 mod 库选中 0 个，但是启动提示
崩溃风险」。根因两条：
① `selected_mods` 是上次的勾选快照，库文件被删后里面的 id 再也对不上 → 界面显示
   "选中 0 个"，但 staging 里还留着上一轮生成的 `MC_*`；
② `runtime\\_state\\mod_conflicts.json` 是**上次自检**的结论，没人作废它 —— 启动前的
   风险检查照样把它当"当前风险"。
修法：启动前先按"库里真实存在的 Mod"收敛勾选（只改勾选与控制器自己的 staging，绝不动
Mod 库），风险检查也改成"以这次真的会被加载的那批 Mod 为准"。
"""
from __future__ import annotations
from unittest import mock

import pytest

import json
import tempfile
import unittest.mock
from pathlib import Path

from endfieldmodcontroller.api import EndfieldModControllerApi
from endfieldmodcontroller.config import AppConfig, PROJECT_ROOT

MOD_TEMPLATE = """
namespace = {namespace}
[Constants]
global persist $cape = 0
[KeyCape]
key = no_modifiers vk_9
type = cycle
$cape = 0,1
"""


class _Env_MissingLibraryFileTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-prune-")
        self.root = Path(self.tmp.name)
        self.library = self.root / "library"
        self.runtime = self.root / "runtime"
        self.staging = self.runtime / "builtin" / "XXMI" / "EFMI" / "Mods"
        self.staging.mkdir(parents=True)
        self.config_path = self.root / "config.json"
        # ⚠️ 启动器路径必须打桩成 None（2026-10-06 加）：不打桩时它会**探测到开发机上那份
        #    内置 XXMI**、并被当成"用户自己的外部 XXMI"，于是 `staging_mods_dir` 被改写成
        #    工作区里的 `runtime\builtin\XXMI\EFMI\Mods` —— 测试随后**写/清的是真实工作区**
        #    （产品侧那条误判也一并修了，见 `AppConfig._external_efmi_mods`）。
        self._xxmi_patch = mock.patch.object(
            AppConfig, "xxmi_launcher_path", property(lambda self: None)
        )
        self._xxmi_patch.start()
        self.config = AppConfig(
            data_root=str(self.root),   # 未显式指定的路径一律落 tmp，绝不碰真实工作区
            library_dir=str(self.library),
            runtime_dir=str(self.runtime),
            staging_mods_dir=str(self.staging),
            dependency_manifest=str(PROJECT_ROOT / "dependencies.json"),
        )
        self.config.save(self.config_path)

        # 库里的两个 Mod（用同一个角色名以避免被"同角色互斥"影响：显式打开放行）
        for name, namespace in (("Alice", "DemoAlice"), ("Bob", "DemoBob")):
            path = self.library / "佩丽卡" / name
            path.mkdir(parents=True)
            (path / "mod.ini").write_text(MOD_TEMPLATE.format(namespace=namespace), encoding="utf-8")
        self.config.allow_same_character_mods = True
        self.config.save(self.config_path)

        self.api = EndfieldModControllerApi(self.config_path)
        mods = self.api.scan()["mods"]
        self.ids = sorted(mod["id"] for mod in mods)
        self.api.config.selected_mods = list(self.ids)
        self.api.config.save()

        # 造出"上一轮"的产物：staging 里两个 MC_* + 一份冲突结论
        for name in ("MC_佩丽卡_Alice", "MC_佩丽卡_Bob"):
            (self.staging / name).mkdir()
        state_path = self.runtime / "_state" / "mod_conflicts.json"
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({
            "at": 1,
            "at_text": "2026-10-01 12:00:00",
            "ok": False,
            "detail": "两个 Mod 覆盖同一批资源",
            "conflicts": ["佩丽卡：Alice 与 Bob 覆盖同一批游戏资源"],
            "groups": [{"text": "佩丽卡：Alice 与 Bob", "names": ["MC_佩丽卡_Alice", "MC_佩丽卡_Bob"]}],
            "mods": ["MC_佩丽卡_Alice", "MC_佩丽卡_Bob"],
        }, ensure_ascii=False), encoding="utf-8")

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self._xxmi_patch.stop()
        self.tmp.cleanup()

    def _remove_library_mod(self, name: str) -> None:
        target = self.library / "佩丽卡" / name
        for child in sorted(target.rglob("*"), reverse=True):
            child.unlink() if child.is_file() else child.rmdir()
        target.rmdir()


@pytest.fixture()
def env_missing_library_file():
    env = _Env_MissingLibraryFileTests()
    yield env
    env._teardown()


def test_all_removed_no_more_risk(env_missing_library_file) -> None:
    env_missing_library_file._remove_library_mod("Alice")
    env_missing_library_file._remove_library_mod("Bob")
    risks = env_missing_library_file.api.prelaunch_risks()
    assert (not risks["blocking"]), risks
    assert (risks["conflicts"] == [])
    assert (risks["mods"] == [])
    assert ("mod_conflicts" not in risks["note"] if "note" in risks else "")
    # 勾选也收敛成空，staging 里的旧产物被清掉；Mod 库目录本身还在（只是空的）
    assert (env_missing_library_file.api.config.selected_mods == [])
    leftovers = [p.name for p in env_missing_library_file.staging.iterdir() if p.name.startswith("MC_") and p.name != "MC_Controller"]
    assert (leftovers == [])
    assert ((env_missing_library_file.library / "佩丽卡").is_dir())


def test_partial_removal_keeps_only_existing(env_missing_library_file) -> None:
    env_missing_library_file._remove_library_mod("Bob")
    risks = env_missing_library_file.api.prelaunch_risks()
    remaining = [mod["name"] for mod in env_missing_library_file.api.scan()["mods"]]
    assert (remaining == ["Alice"])
    assert (len(env_missing_library_file.api.config.selected_mods) == 1)
    # 库里没有的那个 Mod 的 staging 产物也必须消失（否则游戏里照样加载它对撞）
    leftovers = sorted(
        p.name for p in env_missing_library_file.staging.iterdir()
        if p.name.startswith("MC_") and p.name not in {"MC_Controller", "MC_Probe.ini"}
    )
    assert (len(leftovers) == 1), leftovers
    assert ("Alice" in leftovers[0])
    assert (not risks["blocking"]), risks


def test_stale_conflict_state_is_ignored(env_missing_library_file) -> None:
    """结论是上一次对着别的 Mod 算的 → 不算当前风险。"""
    state_path = env_missing_library_file.runtime / "_state" / "mod_conflicts.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["mods"] = ["MC_佩丽卡_Alice", "MC_佩丽卡_SomeOtherMod"]
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    risks = env_missing_library_file.api.prelaunch_risks()
    assert (not risks["blocking"]), risks
    assert (risks["conflicts"] == [])


class _Env_ManualModsSafetyTests:
    """**绝不删用户手动放进 Mods 的目录**（数据安全红线，2026-10-01 加固）。"""
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-manual-mods-")
        self.root = Path(self.tmp.name)
        self.library = self.root / "library"
        self.runtime = self.root / "runtime"
        self.staging = self.root / "external-xxmi" / "EFMI" / "Mods"
        self.staging.mkdir(parents=True)
        # 我们生成的产物
        (self.staging / "MC_佩丽卡_Alice").mkdir()
        (self.staging / "MC_佩丽卡_Alice" / "mod.ini").write_text("namespace = A\n", encoding="utf-8")
        # 用户手工放进来的（不是控制器生成的名字）
        manual = self.staging / "ManualSkin"
        manual.mkdir()
        (manual / "mod.ini").write_text("namespace = M\n", encoding="utf-8")
        (manual / "texture.buf").write_bytes(b"x" * 32)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()


@pytest.fixture()
def env_manual_mods_safety():
    env = _Env_ManualModsSafetyTests()
    yield env
    env._teardown()


def test_stage_empty_keeps_manual_dirs(env_manual_mods_safety) -> None:
    from endfieldmodcontroller import activation

    result = activation.stage_and_prepare(
        env_manual_mods_safety.library, env_manual_mods_safety.staging, env_manual_mods_safety.runtime, selected_ids=[]
    )
    assert ((env_manual_mods_safety.staging / "ManualSkin" / "mod.ini").is_file()), "用户手动放进 Mods 的目录被删了"
    assert ((env_manual_mods_safety.staging / "ManualSkin" / "texture.buf").is_file())
    assert (not (env_manual_mods_safety.staging / "MC_佩丽卡_Alice").exists()), "我们自己的产物应该被清掉"
    assert (result.get("kept_manual") == ["ManualSkin"])


def test_stage_and_prepare_keeps_manual_dirs(env_manual_mods_safety) -> None:
    from endfieldmodcontroller import activation

    result = activation.stage_and_prepare(
        env_manual_mods_safety.library, env_manual_mods_safety.staging, env_manual_mods_safety.runtime, selected_ids=["whatever-missing-id"]
    )
    assert ((env_manual_mods_safety.staging / "ManualSkin").is_dir())
    assert ("ManualSkin" in result.get("kept_manual") or [])


def test_library_empty_with_stale_mc_no_longer_reports_conflict(env_manual_mods_safety) -> None:
    """反馈者现场：库里 0 个 Mod、`EFMI\\Mods` 里却有一堆上次的 `MC_*` → 以前会弹冲突。"""
    (env_manual_mods_safety.staging / "MC_小羊_小羊").mkdir()
    (env_manual_mods_safety.staging / "MC_杰哥_杰哥").mkdir()
    config_path = env_manual_mods_safety.root / "config.json"
    config = AppConfig(
        data_root=str(env_manual_mods_safety.root),   # 同上
        library_dir=str(env_manual_mods_safety.library),
        runtime_dir=str(env_manual_mods_safety.runtime),
        staging_mods_dir=str(env_manual_mods_safety.staging),
        dependency_manifest=str(PROJECT_ROOT / "dependencies.json"),
    )
    config.selected_mods = ["2057639959", "220189310"]   # 库里已经没有这些 id 了
    config.save(config_path)
    state_path = env_manual_mods_safety.runtime / "_state" / "mod_conflicts.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({
        "at": 1, "at_text": "2026-10-01 14:14:53", "ok": False,
        "detail": "两个 Mod 覆盖同一批资源", "conflicts": ["冲突"],
        "groups": [{"text": "冲突", "names": ["MC_小羊_小羊", "MC_杰哥_杰哥"]}],
        "mods": ["MC_小羊_小羊", "MC_杰哥_杰哥"],
    }, ensure_ascii=False), encoding="utf-8")

    api = EndfieldModControllerApi(config_path)
    risks = api.prelaunch_risks()

    assert (not risks["blocking"]), risks
    assert (api.config.selected_mods == [])
    leftovers = sorted(p.name for p in env_manual_mods_safety.staging.iterdir() if p.name.startswith("MC_"))
    assert ([n for n in leftovers if n != "MC_Controller"] == [])
    # 手工目录照样留着
    assert ((env_manual_mods_safety.staging / "ManualSkin").is_dir())
