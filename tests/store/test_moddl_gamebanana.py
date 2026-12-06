# SPDX-License-Identifier: AGPL-3.0-only
"""GameBanana 多文件页面：**必须按更新时间挑主包，并把配套小文件也带上**。

2026-10-03 用户实测：「uimod 好像没生效」。
查下来是我们下载挑错了文件：API 的 `_aFiles` **不是按时间排的**，
那个 Mod 的顺序是 1.3.1(86MB) / _core_2(275B) / _core_ffd68(292B) / 1.8.2(957MB)，
而旧实现 `next((entry for entry in files if not archived), files[0])` 取的是
**列表第一个** ⇒ 下到了 1.3.1 旧版；同时作者单独发的 `_Core.ini`
（`_core_2.zip`，275 B）**从来没被下载过** —— 主包缺它根本不工作。
"""
from __future__ import annotations
import pytest

from pathlib import Path

from endfieldmodcontroller import moddl


def _f(name: str, size: int, added: int, aux: bool = False, archived: bool = False) -> dict:
    return {"file": name, "size": size, "url": f"https://example.invalid/{name}",
            "added": added, "aux": aux, "archived": archived, "version": ""}


class _Env_SplitModFilesTests:
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_split_mod_files():
    env = _Env_SplitModFilesTests()
    yield env
    env._teardown()


def test_picks_newest_not_first(env_split_mod_files) -> None:
    """⭐ 核心回归：不能取列表第一个，要取**更新时间最新**的。"""
    files = [
        _f("characterchange_131.zip", 86_833_333, 1_788_768_520),
        _f("_core_2.zip", 275, 1_788_779_065, aux=True),
        _f("_core_ffd68.zip", 292, 1_788_798_846, aux=True),
        _f("changescreens_182.zip", 957_109_937, 1_789_146_861),
    ]
    main, aux = moddl.split_mod_files(files)
    assert main is not None
    assert (main["file"] == "changescreens_182.zip"), "应当选更新时间最新的主包，而不是列表里的第一个"
    assert ({f["file"] for f in aux} == {"_core_2.zip", "_core_ffd68.zip"})


def test_aux_not_chosen_as_main(env_split_mod_files) -> None:
    """配套小文件不能被当成主包（哪怕它时间更新）。"""
    files = [
        _f("main_mod.zip", 50_000_000, 100),
        _f("_core_later.zip", 300, 999, aux=True),
    ]
    main, aux = moddl.split_mod_files(files)
    assert main is not None
    assert (main["file"] == "main_mod.zip")
    assert ([f["file"] for f in aux] == ["_core_later.zip"])


def test_archived_ignored_unless_only_option(env_split_mod_files) -> None:
    files = [_f("old.zip", 10, 1, archived=True), _f("new.zip", 20, 2)]
    main, _aux = moddl.split_mod_files(files)
    assert main is not None
    assert (main["file"] == "new.zip")
    only_archived = [_f("only.zip", 10, 1, archived=True)]
    main2, _ = moddl.split_mod_files(only_archived)
    assert main2 is not None
    assert (main2["file"] == "only.zip"), "全是归档时也要能挑出一个"


def test_single_file_has_no_aux(env_split_mod_files) -> None:
    main, aux = moddl.split_mod_files([_f("solo.zip", 1_000_000, 5)])
    assert main is not None
    assert (main["file"] == "solo.zip")
    assert (aux == [])


def test_empty_returns_none(env_split_mod_files) -> None:
    assert (moddl.split_mod_files([]) == (None, []))


class _Env_LatestUpdateResourceListTests:
    """⭐ 2026-10-04 用户要求的新口径：**先看"最新版需要下什么资源"，再去下载**。"""
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass

    @staticmethod
    def _f(file_id: int, name: str, size: int, added: int, aux: bool = False) -> dict:
        entry = _f(name, size, added, aux=aux)
        entry["id"] = file_id
        return entry


@pytest.fixture()
def env_latest_update_resource_list():
    env = _Env_LatestUpdateResourceListTests()
    yield env
    env._teardown()


def test_required_ids_decide_the_download_set(env_latest_update_resource_list) -> None:
    files = [
        env_latest_update_resource_list._f(1809776, "characterchange_131.zip", 86_833_333, 1_788_768_520),
        env_latest_update_resource_list._f(1809855, "_core_2.zip", 275, 1_788_779_065, aux=True),
        env_latest_update_resource_list._f(1810097, "_core_ffd68.zip", 292, 1_788_798_846, aux=True),
        env_latest_update_resource_list._f(1813631, "changescreens_182.zip", 957_109_937, 1_789_146_861),
    ]
    main, aux = moddl.split_mod_files(files, [1813631, 1809855])
    assert main is not None
    assert (main["file"] == "changescreens_182.zip")
    assert ([f["file"] for f in aux] == ["_core_2.zip"])
    # 同页面**别的模块**的大包（CharacterChange 86 MB）不会被顺手拖下来
    assert ("characterchange_131.zip" not in [main["file"]] + [f["file"] for f in aux])


def test_update_id_not_in_files_is_ignored(env_latest_update_resource_list) -> None:
    """清单里有、但页面上已经没有的文件（作者删了）不能把整次挑选搞崩。"""
    files = [env_latest_update_resource_list._f(1, "main.zip", 1000, 10), env_latest_update_resource_list._f(2, "patch.zip", 5, 20, aux=True)]
    main, aux = moddl.split_mod_files(files, [1, 999])
    assert main is not None
    assert (main["file"] == "main.zip")
    assert (aux == [])


def test_falls_back_when_no_update_record(env_latest_update_resource_list) -> None:
    """没有更新记录（老 Mod）时，退回"按时间挑最新主包 + 带上配套小文件"。"""
    files = [
        env_latest_update_resource_list._f(1, "characterchange_131.zip", 86_833_333, 100),
        env_latest_update_resource_list._f(2, "_core_2.zip", 275, 200, aux=True),
        env_latest_update_resource_list._f(3, "changescreens_182.zip", 957_109_937, 300),
    ]
    main, aux = moddl.split_mod_files(files, [])
    assert main is not None
    assert (main["file"] == "changescreens_182.zip")
    assert ([f["file"] for f in aux] == ["_core_2.zip"])


def test_updates_parsing_sorts_and_flattens_html(env_latest_update_resource_list) -> None:
    """`gamebanana_updates()`：最新在前、字符串 id 也认、说明压成纯文本。"""
    import json

    from endfieldmodcontroller import dependencies

    payload = {
        "_aMetadata": {"_nRecordCount": 2},
        "_aRecords": [
            {"_idRow": 1, "_sVersion": "1.0", "_sName": "old", "_tsDateAdded": 100,
             "_sText": "", "_aFileRowIds": [], "_aFiles": []},
            {"_idRow": 2, "_sVersion": "1.1", "_sName": "new", "_tsDateAdded": 200,
             "_sText": "<p>请把 <code>_Core.ini</code> 换成新附件<br>谢谢</p>",
             "_aFileRowIds": [7, "8"], "_aFiles": [{"_sFile": "x.zip"}]},
        ],
    }
    original = dependencies._http_get
    dependencies._http_get = lambda *a, **k: json.dumps(payload).encode("utf-8")  # type: ignore[assignment]
    try:
        records = moddl.gamebanana_updates(123)
    finally:
        dependencies._http_get = original  # type: ignore[assignment]

    assert ([r["version"] for r in records] == ["1.1", "1.0"]), "最新要在最前面"
    assert (records[0]["file_ids"] == [7, 8]), "字符串 id 也要认"
    assert (records[0]["files"] == ["x.zip"])
    assert ("<" not in records[0]["text"])
    assert ("_Core.ini" in records[0]["text"])


class _Env_SiteCategoryTests:
    """⭐ 2026-10-04：把香蕉网的**网站分类**（皮肤 / UI / 其它）接进管理器。"""
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass

    @staticmethod
    def _profile(cat_id: int, cat_name: str, sup: dict | None = None) -> dict:
        return {
            "_aCategory": {"_idRow": cat_id, "_sName": cat_name},
            "_aSuperCategory": sup if sup is not None else {},
        }


@pytest.fixture()
def env_site_category():
    env = _Env_SiteCategoryTests()
    yield env
    env._teardown()


def test_operator_skin_keeps_full_path(env_site_category) -> None:
    """Skins → Operators → 角色（mod 721442 的真实形态）：根是 Skins，角色名要留住。"""
    got = moddl.gamebanana_category(
        env_site_category._profile(47395, "Arcane", {"_idRow": 42770, "_sName": "Operators"}))
    assert (got["root"] == "Skins"), "super 是中间层 Operators 而不是 Skins，仍须判成皮肤"
    assert (got["path"] == "Skins / Operators / Arcane")
    assert (got["name"] == "Arcane")


def test_weapon_skin_root_is_in_super(env_site_category) -> None:
    """Skins → Weapons（mod 714696 的形态）：这一类的根**在 super 里**，与角色类相反。"""
    got = moddl.gamebanana_category(
        env_site_category._profile(42772, "Weapons", {"_idRow": 35464, "_sName": "Skins"}))
    assert (got["root"] == "Skins")
    assert (got["path"] == "Skins / Weapons")


def test_ui_and_other_misc_have_empty_super(env_site_category) -> None:
    """UI / Other-Misc 的 `_aSuperCategory` 是**空的** —— 根就在 `_aCategory` 里。"""
    ui = moddl.gamebanana_category(env_site_category._profile(42706, "UI"))
    assert ((ui["root"], ui["path"]) == ("UI", "UI"))
    other = moddl.gamebanana_category(env_site_category._profile(42780, "Other/Misc"))
    assert ((other["root"], other["path"]) == ("Other/Misc", "Other/Misc"))


def test_unknown_category_is_not_guessed(env_site_category) -> None:
    """没见过的分类 id ⇒ 如实留空，**不猜**（宁可不显示，也不能显示错）。"""
    got = moddl.gamebanana_category(env_site_category._profile(999999, "Weird Stuff"))
    assert (got["root"] == "")
    assert (got["path"] == "Weird Stuff")


def test_missing_fields_do_not_crash(env_site_category) -> None:
    for data in ({}, {"_aCategory": None, "_aSuperCategory": None}, {"_aCategory": "x"}):
        got = moddl.gamebanana_category(data)
        assert ((got["root"], got["path"]) == ("", "")), f"输入 {data!r}"


def test_download_info_records_the_category(env_site_category) -> None:
    """入库时那份**给人看的** `download-info.json` 要有一行"网站分类"。"""
    import json
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        written = moddl.write_download_info(
            Path(tmp), title="X", site="GameBanana",
            site_category="Skins / Operators / Arcane")
        assert (written is not None)
        assert written is not None
        data = json.loads(written.read_text(encoding="utf-8"))
        assert (data["网站分类"] == "Skins / Operators / Arcane")


def test_download_info_omits_category_when_unknown(env_site_category) -> None:
    """不是香蕉网来源（没分类）时**不要**写一个空的"网站分类"键。"""
    import json
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        written = moddl.write_download_info(Path(tmp), title="X")
        assert written is not None
        data = json.loads(written.read_text(encoding="utf-8"))
        assert ("网站分类" not in data)
