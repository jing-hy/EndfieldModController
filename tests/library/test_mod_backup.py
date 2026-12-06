# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 备份仓（用户 2026-10-01 要求）。

用户原话先是「在根目录下放一个文件夹做 mod 备份，这个文件夹**只增不减**，只要见到新
mod，就**打包 zip** 放进去」，随后改成「**改成不要打包，纯备份**」——所以现在是
**纯复制**：一个 Mod 一个文件夹，原样躺进备份仓。

要点：默认 = 数据根下的 `mod-backup\\`；**只增不减**（没有任何删除/覆盖备份的路径）；
已有备份直接跳过（幂等）；备份目录与库/中转目录重叠时整体拒绝。
"""
from __future__ import annotations
import pytest

import shutil
import tempfile
from pathlib import Path

from endfieldmodcontroller import modbackup
from endfieldmodcontroller.config import AppConfig

MOD_INI = "namespace = Demo\n[Constants]\nglobal persist $cape = 0\n"


class _Env_ModBackupTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-modbackup-")
        self.root = Path(self.tmp.name)
        self.library = self.root / "library"
        self.runtime = self.root / "runtime"
        self.config = AppConfig(
            library_dir=str(self.library),
            runtime_dir=str(self.runtime),
            staging_mods_dir=str(self.runtime / "EFMI" / "Mods"),
        )
        self.config_path = self.root / "config.json"
        self.config.save(self.config_path)
        from endfieldmodcontroller.api import EndfieldModControllerApi

        self.api = EndfieldModControllerApi(self.config_path)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        try:
            shutil.rmtree(self.tmp.name, ignore_errors=True)
        except Exception:  # noqa: BLE001
            pass
        try:
            self.tmp.cleanup()
        except Exception:  # noqa: BLE001 - 清理失败不影响用例结论
            pass

    def _add_mod(self, name: str, extra_bytes: int = 64) -> Path:
        target = self.library / "佩丽卡" / name
        (target / "Textures").mkdir(parents=True, exist_ok=True)
        (target / "mod.ini").write_text(MOD_INI, encoding="utf-8")
        (target / "Textures" / "skin.dds").write_bytes(b"D" * extra_bytes)
        # ⚠️ **改了库就要让缓存失效**（2026-10-07）：预热线程现在会在"界面就绪之前"
        #    先扫一次库（用户要求首屏直接出列表），所以这里若照旧不 invalidate，
        #    备份看到的还是**加 Mod 之前**那份列表。真实路径同样会失效
        #    （导入/收编/确认归属都走 `_invalidate_mods()`，用户手放则点「重新扫描」）。
        self.api._invalidate_mods()
        return target


@pytest.fixture()
def env_mod_backup():
    env = _Env_ModBackupTests()
    yield env
    env._teardown()


def test_new_mod_is_copied_into_backup_dir(env_mod_backup) -> None:
    source = env_mod_backup._add_mod("Alice")
    result = env_mod_backup.api._backup_new_mods()
    assert (result["created"]), result
    target_dir = modbackup.backup_dir(env_mod_backup.config)
    # 路径比较要注意 Windows 8.3 短名（ADMINI~1 vs Administrator）→ 用 samefile
    assert (target_dir.samefile(env_mod_backup.root / "mod-backup")), str(target_dir)
    backup = target_dir / "Alice"
    assert (backup.is_dir()), "备份应该是一个目录（不打包）"
    assert ((backup / "mod.ini").read_text(encoding="utf-8") == (source / "mod.ini").read_text(encoding="utf-8"))
    assert ((backup / "Textures" / "skin.dds").stat().st_size == 64)
    # 不打包 = 备份仓里不该出现 zip
    assert (list(target_dir.glob("*.zip")) == [])
    # 复制中途的临时目录不能留下
    assert ([p.name for p in target_dir.iterdir() if p.name.startswith("_copying_")] == [])


def test_second_run_is_idempotent(env_mod_backup) -> None:
    env_mod_backup._add_mod("Alice")
    first = env_mod_backup.api._backup_new_mods()
    assert (len(first["created"]) == 1)
    env_mod_backup.api._invalidate_mods()
    second = env_mod_backup.api._backup_new_mods()
    assert (second["created"] == [])
    target_dir = modbackup.backup_dir(env_mod_backup.config)
    assert (len([p for p in target_dir.iterdir() if p.is_dir()]) == 1)


def test_switch_defaults_to_on(env_mod_backup) -> None:
    """默认开：连"没有这个字段"的老配置读进来也必须是开着的。"""
    assert (modbackup.enabled(env_mod_backup.config))
    assert (modbackup.status(env_mod_backup.config)["enabled"])


def test_switch_off_stops_backup_entirely(env_mod_backup) -> None:
    """关了就不备份：**一个字节都不复制**，连备份目录都不建。

        用户 2026-10-02 原话：「给 mod 备份做一个开关，默认开，关了就不备份」。
        """
    env_mod_backup._add_mod("Alice")
    state = env_mod_backup.api.set_mod_backup_enabled(False)
    assert (state["ok"] and state["changed"]), state
    assert (not state["enabled"])
    target_dir = modbackup.backup_dir(env_mod_backup.config)
    assert (not target_dir.exists()), "关掉后不该凭空多出一个空备份目录"

    env_mod_backup.api._invalidate_mods()
    result = env_mod_backup.api._backup_new_mods()
    assert (result.get("skipped")), result
    assert (result.get("reason") == "disabled")
    assert (not target_dir.exists()), "关掉后不该创建备份目录"
    assert (not (env_mod_backup.root / "mod-backup").exists())


def test_switch_off_keeps_existing_backups_and_resumes(env_mod_backup) -> None:
    """只增不减优先于开关：关掉不删已有备份；重新打开后照旧补上没备份过的。"""
    env_mod_backup._add_mod("Alice")
    env_mod_backup.api._backup_new_mods()
    target_dir = modbackup.backup_dir(env_mod_backup.config)
    assert ((target_dir / "Alice" / "mod.ini").is_file())

    env_mod_backup.api.set_mod_backup_enabled(False)
    env_mod_backup._add_mod("Bob")
    env_mod_backup.api._invalidate_mods()
    env_mod_backup.api._backup_new_mods()
    assert (not (target_dir / "Bob").exists()), "关着的时候不该备份"
    assert ((target_dir / "Alice" / "mod.ini").is_file()), "关掉开关绝不能删已有备份"

    opened = env_mod_backup.api.set_mod_backup_enabled(True)
    assert (opened["ok"] and opened["changed"]), opened
    env_mod_backup.api._invalidate_mods()
    result = env_mod_backup.api._backup_new_mods()
    assert (len(result["created"]) == 1), result          # Bob 补上
    assert ((target_dir / "Bob").is_dir())
    assert ((target_dir / "Alice" / "mod.ini").is_file())


def test_backup_survives_source_removal_and_is_never_deleted(env_mod_backup) -> None:
    """只增不减：源 Mod 删了、库空跑很多次，备份也必须在。"""
    source = env_mod_backup._add_mod("Alice")
    env_mod_backup.api._backup_new_mods()
    backup = modbackup.backup_dir(env_mod_backup.config) / "Alice"
    assert (backup.is_dir())
    for child in sorted(source.rglob("*"), reverse=True):
        child.unlink() if child.is_file() else child.rmdir()
    source.rmdir()
    env_mod_backup.api._invalidate_mods()
    for _ in range(3):
        env_mod_backup.api._backup_new_mods()
    assert ((backup / "mod.ini").is_file()), "备份被删了（违反只增不减）"
    assert (len([p for p in modbackup.backup_dir(env_mod_backup.config).iterdir() if p.is_dir()]) == 1)


def test_broken_index_does_not_recopy(env_mod_backup) -> None:
    env_mod_backup._add_mod("Alice")
    env_mod_backup.api._backup_new_mods()
    modbackup.index_path(env_mod_backup.config).write_text("{ 这不是 json", encoding="utf-8")
    env_mod_backup.api._invalidate_mods()
    result = env_mod_backup.api._backup_new_mods()
    assert (result["created"] == []), "索引坏掉后重拷了（浪费磁盘、还可能覆盖）"


def test_legacy_zip_counts_as_backed_up(env_mod_backup) -> None:
    """以前打包时代留下的 zip 也算"备份过"，不会再复制一份目录出来。"""
    env_mod_backup._add_mod("Alice")
    target_dir = modbackup.backup_dir(env_mod_backup.config)
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "Alice.zip").write_bytes(b"PK\x03\x04old")
    env_mod_backup.api._invalidate_mods()
    result = env_mod_backup.api._backup_new_mods()
    assert (result["created"] == [])
    assert ((target_dir / "Alice.zip").is_file()), "旧 zip 不该被动"
    assert (not (target_dir / "Alice").is_dir())


def test_backup_dir_inside_library_is_refused(env_mod_backup) -> None:
    config = AppConfig(
        library_dir=str(env_mod_backup.library),
        runtime_dir=str(env_mod_backup.runtime),
        staging_mods_dir=str(env_mod_backup.runtime / "EFMI" / "Mods"),
        mod_backup_dir=str(env_mod_backup.library / "mod-backup"),
    )
    config.save(env_mod_backup.config_path)
    from endfieldmodcontroller.api import EndfieldModControllerApi

    api = EndfieldModControllerApi(env_mod_backup.config_path)
    env_mod_backup._add_mod("Alice")
    result = api._backup_new_mods()
    assert (not result.get("ok"))
    assert (result.get("reason") == "backup_dir_overlaps_library")
    assert (not (env_mod_backup.library / "mod-backup").exists())


def test_status_reports_counts(env_mod_backup) -> None:
    env_mod_backup._add_mod("Alice")
    env_mod_backup._add_mod("Bob")
    env_mod_backup.api._backup_new_mods()
    state = env_mod_backup.api.mod_backup_status()
    assert (state["count"] == 2)
    assert (state["folders"] == 2)
    assert (state["bytes"] > 0)
    assert (not state["overlaps_library"])
    assert (state["pending"] == 0)


def test_bad_mod_does_not_block_others(env_mod_backup) -> None:
    """批量不要 fail-fast：一个 Mod 复制失败，其余照常备份。"""
    env_mod_backup._add_mod("Alice")
    env_mod_backup._add_mod("Bob")
    mods = env_mod_backup.api._mods()
    object.__setattr__(mods[0], "path", env_mod_backup.root / "does-not-exist")
    result = modbackup.backup_all(env_mod_backup.config, mods)
    assert (len(result["created"]) == 1)
    assert (len(result["failed"]) == 1)
    folders = [p.name for p in modbackup.backup_dir(env_mod_backup.config).iterdir() if p.is_dir()]
    assert (len(folders) == 1)


def test_custom_backup_dir_is_used_and_persisted(env_mod_backup) -> None:
    elsewhere = env_mod_backup.root / "other-drive" / "mc-backup"
    source = env_mod_backup._add_mod("Alice")
    result = env_mod_backup.api.set_mod_backup_dir(str(elsewhere))
    assert (result["ok"]), result
    assert (result["changed"]), result
    elsewhere.mkdir(parents=True, exist_ok=True)
    # 注意：api 内部持有**自己加载的那份 config**（与 env_mod_backup.config 不是同一个对象），
    # 判断生效要看 env_mod_backup.api.config。
    assert (modbackup.backup_dir(env_mod_backup.api.config).samefile(elsewhere)), result["dir"]
    # 落盘了：重新加载配置也指向新目录
    reloaded = AppConfig.load(env_mod_backup.config_path)
    assert (modbackup.backup_dir(reloaded).samefile(elsewhere))
    # 备份真的进了新目录，内容与源一致
    env_mod_backup.api._invalidate_mods()
    again = env_mod_backup.api._backup_new_mods()
    assert (again["created"]), again
    assert ((elsewhere / "Alice" / "mod.ini").is_file())
    assert ((elsewhere / "Alice" / "mod.ini").read_text(encoding="utf-8") == (source / "mod.ini").read_text(encoding="utf-8"))


def test_blank_value_restores_default_dir(env_mod_backup) -> None:
    """留空 = 回到默认（数据根下的 mod-backup）。"""
    env_mod_backup.api.set_mod_backup_dir(str(env_mod_backup.root / "custom"))
    result = env_mod_backup.api.set_mod_backup_dir("")
    assert (result["ok"]), result
    assert (result["changed"]), result
    default_dir = env_mod_backup.root / "mod-backup"
    default_dir.mkdir(parents=True, exist_ok=True)
    assert (modbackup.backup_dir(env_mod_backup.api.config).samefile(default_dir)), result["dir"]


def test_unchanged_value_reports_not_changed(env_mod_backup) -> None:
    """填的还是原值 → changed=False（界面据此不提示"会重新备份一次"）。"""
    result = env_mod_backup.api.set_mod_backup_dir("mod-backup")
    assert (result["ok"]), result
    assert (not result["changed"]), result


def test_backup_dir_change_is_refused_when_inside_library(env_mod_backup) -> None:
    """落进 Mod 库/中转目录 → 拒绝并保持原值（否则备份会滚进库里）。"""
    before = modbackup.configured_dir(env_mod_backup.api.config)
    result = env_mod_backup.api.set_mod_backup_dir(str(env_mod_backup.library / "backup"))
    assert (not result["ok"]), result
    assert (result["reason"] == "backup_dir_overlaps_library")
    assert (modbackup.configured_dir(env_mod_backup.api.config) == before), "被拒绝的值不该留在配置里"
    assert (not (env_mod_backup.library / "backup").exists())


def test_choose_dir_without_window_reports_failure(env_mod_backup) -> None:
    """单测环境没有窗口：如实报失败，且绝不偷偷改配置。"""
    before = modbackup.configured_dir(env_mod_backup.api.config)
    result = env_mod_backup.api.choose_mod_backup_dir()
    assert (not result["ok"])
    assert (result.get("message")), result
    assert (modbackup.configured_dir(env_mod_backup.api.config) == before)
