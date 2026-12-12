# SPDX-License-Identifier: AGPL-3.0-only
"""触摸形变 Mod（EndfieldJiggle）：**识别 + 归一 + 本地收编**的领域判据（2026-12-12，卡 #40）。

用户拍板：它本质上就是一个 XXMI/EFMI 框架下的 **Mod 目录** —— 本程序不再提供独立下载，
由用户自己到上游下载、拖进库；这里只把"识别与注入"并进通用 Mod 管线。

三条要守住的判据（失败 = 用户看不到/用不上这个 Mod，或我们偷偷联网）：

① **识别** 复用 `classify.is_touch_mod`（认 `EndfieldJiggle.ini` 与目录名特征词）；
② **归一** 缺 sidecar 时补 kind=assist / 子类=其它辅助 / 显示名 / 版本号，**幂等**，
   版本从目录名或 ini 首部注释读（**绝不联网**），用户改过的显示名不被覆盖；
③ **本地收编** 老版本的本地载荷 / 旧版铺在 Mods 顶层的那份 → 无网络搬进库
   （先复制成功再移除来源；撞库护栏就不搬）。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from endfieldmodcontroller import core
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.usecases.library import touch_mod as uc_touch

MOD_INI = """
; EndfieldJiggleEFMI v0.2.2 —— 触摸形变
namespace = EndfieldJiggleEFMI
[Constants]
global persist $strength = 0.4
"""

FILES = {
    "EndfieldJiggle.ini": MOD_INI,
    "Passes.ini": "namespace = EndfieldJiggleEFMI\n",
    "Outfits.ini": "namespace = EndfieldJiggleEFMI\n",
}


def write_mod(target: Path) -> Path:
    target.mkdir(parents=True, exist_ok=True)
    for rel, text in FILES.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return target


@pytest.fixture()
def config(tmp_path: Path) -> AppConfig:
    """一份真实的 config（库与 runtime 都在 tmp_path 里，不碰本机现场）。"""
    (tmp_path / "library").mkdir()
    (tmp_path / "runtime").mkdir()
    return AppConfig(library_dir=str(tmp_path / "library"),
                     runtime_dir=str(tmp_path / "runtime"))


# ─────────────── ① 识别 ───────────────

def test_recognizes_by_ini_and_by_name(config) -> None:
    by_ini = write_mod(Path(config.library_path) / "随便一个名字")
    by_name = Path(config.library_path) / "EndfieldJiggleEFMI"
    by_name.mkdir()
    (by_name / "0.ini").write_text("namespace = X\n", encoding="utf-8")

    assert core.is_touch_mod(by_ini, (by_ini.name,)), "有 EndfieldJiggle.ini 就要认得出"
    assert core.is_touch_mod(by_name, (by_name.name,)), "目录名带 jiggle 也要认得出"
    assert not core.is_touch_mod(None, ("一个普通皮肤",))


def test_finds_it_in_the_library_under_any_folder_name(config) -> None:
    write_mod(Path(config.library_path) / "我改过的名字")
    found = uc_touch.find_in_library(core._ports(), config.library_path)              # noqa: SLF001
    assert found is not None
    assert found.name == "我改过的名字"


# ─────────────── ② 归一（幂等、不联网、不覆盖用户设置）───────────────

def test_normalize_fills_the_four_missing_fields(config) -> None:
    mod = write_mod(Path(config.library_path) / "EndfieldJiggleEFMI-v0.2.2")
    result = core.ensure_touch_mod_in_library(config)
    assert result["ok"] and result["changed"]
    meta = json.loads((mod / "mod.meta.json").read_text(encoding="utf-8"))
    assert meta["kind"] == "assist", "辅助 Mod 页才看得到它"
    assert meta["group"] == "其它辅助"
    assert meta["name"] == "EndfieldJiggle（触摸形变）"
    assert meta["version"] == "0.2.2", "版本号取自目录名（不联网）"


def test_normalize_is_idempotent(config) -> None:
    """★ 幂等：第二次调用一个字节都不写（反向验证：去掉 `_needs_normalize` 的短路就变红）。"""
    mod = write_mod(Path(config.library_path) / "EndfieldJiggleEFMI-v0.2.2")
    core.ensure_touch_mod_in_library(config)
    first = (mod / "mod.meta.json").read_bytes()

    second = core.ensure_touch_mod_in_library(config)
    assert second["ok"]
    assert not second["changed"], "第二次不该再改任何东西"
    assert (mod / "mod.meta.json").read_bytes() == first


def test_normalize_keeps_a_name_the_user_chose(config) -> None:
    """用户自己改过的显示名/分类不许被归一冲掉。"""
    mod = write_mod(Path(config.library_path) / "EndfieldJiggleEFMI")
    (mod / "mod.meta.json").write_text(json.dumps({"name": "我的触摸", "kind": "assist",
                                                  "group": "其它辅助", "version": "0.2.1"},
                                                 ensure_ascii=False), encoding="utf-8")
    core.ensure_touch_mod_in_library(config)
    meta = json.loads((mod / "mod.meta.json").read_text(encoding="utf-8"))
    assert meta["name"] == "我的触摸"
    assert meta["version"] == "0.2.1"


def test_version_falls_back_to_the_ini_header(config) -> None:
    """目录名里没有版本号时读 ini 首部注释（两处都读不到就留空，不猜）。"""
    mod = write_mod(Path(config.library_path) / "EndfieldJiggleEFMI")
    assert uc_touch.read_version(core._ports(), mod) == "0.2.2"                          # noqa: SLF001


def test_normalize_never_touches_the_network(config) -> None:
    """★ 不联网：联网函数全部打成"调用即炸"，归一/收编照样跑通。"""
    write_mod(Path(config.library_path) / "EndfieldJiggleEFMI-v0.2.2")
    try:
        import endfieldmodcontroller.github as github
    except Exception:  # pragma: no cover - 本仓库一定有这个模块
        github = None
    import unittest.mock as mock

    with mock.patch.object(github, "releases_latest",
                           side_effect=AssertionError("归一不该联网")), \
            mock.patch.object(github, "api_get",
                              side_effect=AssertionError("归一不该联网")):
        result = core.ensure_touch_mod_in_library(config)
    assert result["ok"]


# ─────────────── ③ 本地收编（无网络、先复制后移除）───────────────

def test_adopts_the_legacy_payload(config) -> None:
    legacy = Path(config.jiggle_efmi_path) / "_payload" / "EndfieldJiggleEFMI"
    write_mod(legacy)
    result = core.ensure_touch_mod_in_library(config)
    assert result["ok"] and result.get("adopted")
    target = Path(config.library_path) / "EndfieldJiggleEFMI"
    assert (target / "EndfieldJiggle.ini").is_file()
    assert not legacy.exists(), "复制成功之后才移除来源（两份同 namespace 会打架）"


def test_adopts_the_dir_left_in_efmi_mods(config) -> None:
    legacy = Path(config.staging_mods_path) / "EndfieldJiggleEFMI"
    write_mod(legacy)
    result = core.ensure_touch_mod_in_library(config)
    assert result["ok"] and result.get("adopted")
    assert (Path(config.library_path) / "EndfieldJiggleEFMI" / "EndfieldJiggle.ini").is_file()
    assert not legacy.exists()


def test_adopt_never_writes_inside_the_library_guard(config) -> None:
    """撞"库只读"护栏时**不搬**（库里已有的那份原样保留）。"""
    keep = write_mod(Path(config.library_path) / "别人家的皮肤")
    (keep / "mod.meta.json").write_text(json.dumps({"name": "别人家的皮肤"}), encoding="utf-8")
    assert uc_touch.ensure_in_library(core._ports(), config)["ok"]                     # noqa: SLF001
    assert (keep / "mod.meta.json").is_file(), "库里的东西一个字节都不该动"


def test_stale_copy_left_in_efmi_mods_is_cleared(config) -> None:
    """库里已经有了、旧那份**还铺在 EFMI\\Mods 顶层** ⇒ 清掉旧副本（两份同 namespace 会打架）。"""
    library_copy = write_mod(Path(config.library_path) / "EndfieldJiggleEFMI")
    stale = Path(config.staging_mods_path) / "EndfieldJiggleEFMI"
    write_mod(stale)
    result = core.ensure_touch_mod_in_library(config)
    assert result["ok"]
    assert result["changed"], "清掉旧副本要算一次改动（启动日志里能看到）"
    assert library_copy.is_dir(), "库里那份一个字节都不许动"
    assert not stale.exists()


def test_without_anything_it_says_download_upstream(config) -> None:
    """库里没有、也没有旧副本 ⇒ 如实说"可选 Mod，去上游下载"，**不下载、不报错**。"""
    result = core.ensure_touch_mod_in_library(config)
    assert result["ok"]
    assert not result["in_library"]
    assert result.get("skipped")
    assert "上游" in result["message"]
    assert not (Path(config.library_path) / "EndfieldJiggleEFMI").exists()
