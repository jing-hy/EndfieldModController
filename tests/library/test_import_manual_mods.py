# SPDX-License-Identifier: AGPL-3.0-only
"""手动放进 Mods 的 Mod 同步进库的测试。

对应需求原话：「手动放进去的和库里的进行比对，如果库里已有，就在 UI 中显示那个开启，
库里没有就把它放到库里，然后显示开启」。
"""
from __future__ import annotations
import pytest

import tempfile
from pathlib import Path

from endfieldmodcontroller import activation
from endfieldmodcontroller.config import AppConfig


def _write_mod(root: Path, rel: str, namespace: str) -> Path:
    path = root / rel
    path.mkdir(parents=True, exist_ok=True)
    (path / "mod.ini").write_text(
        f"namespace = {namespace}\n[Constants]\nglobal persist $on = 0\n",
        encoding="utf-8",
    )
    return path


class _Env_ImportManualModsTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-import-")
        self.root = Path(self.tmp.name)
        self.library = self.root / "library"
        self.runtime = self.root / "runtime"
        self.staging = self.runtime / "EFMI" / "Mods"
        self.library.mkdir(parents=True, exist_ok=True)
        self.staging.mkdir(parents=True, exist_ok=True)

        self.cfg = AppConfig()
        self.cfg.library_dir = str(self.library)
        self.cfg.runtime_dir = str(self.runtime)
        self.cfg.staging_mods_dir = str(self.staging)
        # 给一个可写的配置路径：AppConfig.save() 在没有 load 过时会主动拒绝保存
        # （防止误写真实配置），而 import_manual_mods 需要把"已勾选"写回配置。
        self.cfg.save(self.root / "config.json")

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()


@pytest.fixture()
def env_import_manual_mods():
    env = _Env_ImportManualModsTests()
    yield env
    env._teardown()


def test_find_manual_mods_skips_controller_artifacts(env_import_manual_mods) -> None:
    """控制器自己的产物不能被当成"用户手动放的 Mod"。"""
    for name in ("MC_Controller", "MC_Probe.ini", "EndfieldModControllerManaged",
                 "_endfieldmodcontroller_managed", "DISABLED", "MC_埃特拉_埃特拉变肥美"):
        (env_import_manual_mods.staging / name).mkdir(exist_ok=True)
    (env_import_manual_mods.staging / "手动放的Mod").mkdir()
    found = [p.name for p in activation.find_manual_mods(env_import_manual_mods.staging)]
    assert (found == ["手动放的Mod"])


def test_import_not_in_library(env_import_manual_mods) -> None:
    """库里没有 → 复制进库 + 标记选中 + 从 Mods 移除。"""
    _write_mod(env_import_manual_mods.staging, "手动放的Mod", "ManualOne")
    result = activation.import_manual_mods(env_import_manual_mods.cfg, None)

    assert ("手动放的Mod" in result["imported"])
    assert ((env_import_manual_mods.library / "手动放的Mod" / "mod.ini").is_file())
    assert (not (env_import_manual_mods.staging / "手动放的Mod").exists())   # 已移走，避免同角色成对
    assert (result["selected_added"] == ["手动放的Mod"])
    assert (env_import_manual_mods.cfg.selected_mods)
    assert (result["ok"])


def test_import_already_in_library(env_import_manual_mods) -> None:
    """库里已有（同名）→ 不重复复制，只标记选中。"""
    _write_mod(env_import_manual_mods.library, "已有Mod", "Existing")
    _write_mod(env_import_manual_mods.staging, "已有Mod", "Existing")
    result = activation.import_manual_mods(env_import_manual_mods.cfg, None)

    assert (result["imported"] == [])
    assert (result["matched"] == ["已有Mod"])
    assert (result["selected_added"] == ["已有Mod"])
    assert (not (env_import_manual_mods.staging / "已有Mod").exists())


def test_import_renamed_mod_matched_by_namespace(env_import_manual_mods) -> None:
    """目录名不同但 namespace 相同 → 认作同一个 Mod，不重复入库。"""
    _write_mod(env_import_manual_mods.library, "原名", "SameNamespace")
    _write_mod(env_import_manual_mods.staging, "改过名的", "SameNamespace")
    result = activation.import_manual_mods(env_import_manual_mods.cfg, None)

    assert (result["imported"] == [])
    assert (result["matched"] == ["原名"])
    assert (len(list(env_import_manual_mods.library.iterdir())) == 1)   # 没有多出一份


def test_idempotent(env_import_manual_mods) -> None:
    """重复调用不应重复入库或重复勾选。"""
    _write_mod(env_import_manual_mods.staging, "一次性", "Once")
    activation.import_manual_mods(env_import_manual_mods.cfg, None)
    second = activation.import_manual_mods(env_import_manual_mods.cfg, None)
    assert (second["found"] == 0)
    assert (second["selected_added"] == [])


def test_no_manual_mods_is_noop(env_import_manual_mods) -> None:
    result = activation.import_manual_mods(env_import_manual_mods.cfg, None)
    assert (result["found"] == 0)
    assert (result["actions"] == [])
