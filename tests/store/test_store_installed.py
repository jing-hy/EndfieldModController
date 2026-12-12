# SPDX-License-Identifier: AGPL-3.0-only
"""商城「已安装」判据（`usecases/store/installed.py`）的纯函数用例。

口径（2026-12-12 用户要求）：**以库里现在有什么为准**，不再只认"曾经下载过"的来源记录。
  * 有香蕉网编号 ⇒ 按编号（最准）；
  * 没有 ⇒ 按规范化名字（大小写 / 空格 / 连字符 / 标点都不算）兜底。
"""
from __future__ import annotations

from endfieldmodcontroller.usecases.store import installed as uc_installed


def _row(**extra):
    row = {"source_id": "", "id": "m1", "name": "", "names": [], "folder": "C:/lib/m1",
           "installed_at": 0.0, "installed_version": ""}
    row.update(extra)
    return row


def test_name_key_ignores_case_spaces_and_punctuation() -> None:
    assert uc_installed.name_key("Gayfield loading screen") == uc_installed.name_key("gayfield_loading-screen")
    assert uc_installed.name_key("MGE Loading screen for ENDFIELD!") == "mgeloadingscreenforendfield"
    assert uc_installed.name_key("") == ""
    assert uc_installed.name_key(None) == ""


def test_maps_match_by_source_id_first() -> None:
    rows = [_row(source_id="721442", name="下载来的")]
    maps = uc_installed.build_maps(rows)
    hit = uc_installed.find_local(maps, {"id": 721442, "name": "另一个名字"})
    assert hit is rows[0]
    assert maps["count"] == 1


def test_maps_fall_back_to_the_normalized_name() -> None:
    """★ 没有来源 id 的手工 Mod，只要名字对得上就算「已安装」（这就是改口的目的）。"""
    rows = [_row(name="Manual-Mod")]
    maps = uc_installed.build_maps(rows)
    assert uc_installed.find_local(maps, {"id": 1, "name": "manual mod"}) is rows[0]
    assert uc_installed.find_local(maps, {"id": 2, "name": "something else"}) is None


def test_maps_also_use_the_extra_names_of_a_library_row() -> None:
    """库里那份的目录名 / sidecar 标题都可能与商城标题不同，两份都要能匹配上。"""
    rows = [_row(name="作者包名", names=["Gayfield loading screen"])]
    maps = uc_installed.build_maps(rows)
    assert uc_installed.find_local(maps, {"id": 9, "name": "Gayfield Loading Screen"}) is rows[0]


def test_duplicate_names_keep_the_first_row() -> None:
    first, second = _row(name="Same"), _row(name="same")
    maps = uc_installed.build_maps([first, second])
    assert uc_installed.find_local(maps, {"id": 0, "name": "SAME"}) is first
    assert maps["count"] == 2


def test_update_flag_requires_a_known_local_time() -> None:
    """本地时间取不到（0）时**不判有更新** —— 否则整库都会被标红（既有口径，别改坏）。"""
    maps = uc_installed.build_maps([_row(name="A", installed_at=0.0)])
    flags = uc_installed.installed_flags(maps, {"id": 1, "name": "A"}, remote_updated=9e9)
    assert flags == {"installed": True, "installed_version": "",
                     "installed_folder": "C:/lib/m1", "update_available": False}
    newer = uc_installed.installed_flags(
        uc_installed.build_maps([_row(name="A", installed_at=100.0)]),
        {"id": 1, "name": "A"}, remote_updated=200)
    assert newer["update_available"] is True


def test_absent_item_is_not_installed() -> None:
    flags = uc_installed.installed_flags(uc_installed.build_maps([]), {"id": 1, "name": "A"})
    assert flags["installed"] is False and flags["update_available"] is False
    assert uc_installed.installed_flags(None, None)["installed"] is False
