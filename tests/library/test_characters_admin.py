# SPDX-License-Identifier: AGPL-3.0-only
"""角色表：1.7 新角色（小刻）与「男女管理员是同一个角色」。

* 2026-11-28 用户：「现在角色是缺的，1.7 的小刻没有」—— 随包表要跟上官网。
* 2026-12-21 用户：「男女管 mod 无法正确扫描，没必要分开，直接视为同一个角色」。
  根因：卡片按「男/女管理员」分开计数，而 Mod 列表按冲突组（合并成「管理员」）过滤 ⇒
  点进去永远是空的。现在只有一个角色「管理员」，旧的男/女写法统一折成它。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from endfieldmodcontroller import character_avatars, character_sync, core
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.mods.characters import fold_legacy_names


def _bundled() -> dict:
    return json.loads(Path(core.CHARACTERS_JSON).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def _reset_override():
    core.set_characters_override(None)
    yield
    core.set_characters_override(None)


def test_bundled_table_has_the_17th_characters() -> None:
    names = [str(item.get("name") or "") for item in _bundled().get("characters") or []]
    assert "小刻" in names, "1.7 的小刻必须随包（否则新用户的 Mod 认不出角色）"
    assert "管理员" in names
    assert "男管理员" not in names and "女管理员" not in names, "男女管理员只留一条「管理员」"


def test_new_character_is_matched() -> None:
    assert core.match_character("小刻") == "小刻"
    # 官网 key / codename 也要能认（作者常用英文命名）
    assert core.match_character("sweetpie") == "小刻"
    assert core.match_character("kay") == "小刻"


@pytest.mark.parametrize("text", [
    "管理员", "女管理员", "男管理员", "男管理", "18+女管理员换装", "endministrator",
    "Endministrator1", "Endministrator2", "Endministrator (F)", "Endministrator (M)",
])
def test_every_administrator_spelling_lands_on_one_character(text: str) -> None:
    detail = core.match_character_detail(text.lower())
    assert detail["character"] == "管理员"
    assert detail["confidence"] == "high"


def test_legacy_names_are_folded_to_the_current_one() -> None:
    assert core.LEGACY_CHARACTER_NAMES == {"男管理员": "管理员", "女管理员": "管理员"}
    # 用户 Mod 元数据里存过旧名 ⇒ 读到时折成现名，不能让同一角色裂成两组
    assert core.infer_kind_and_group(["x"], {"group": "男管理员"}, None) == ("character", "管理员")
    assert core.infer_kind_and_group(["x"], {"character": "女管理员"}, None) == ("character", "管理员")


def test_administrator_avatar_comes_from_an_official_link(tmp_path, monkeypatch) -> None:
    """头像**不随包**：随包表里「管理员」带一条官网直链，缓存里有同名文件就能认出来。"""
    rows = {str(item.get("name") or ""): item for item in _bundled().get("characters") or []}
    avatar = str(rows["管理员"].get("avatar") or "")
    assert avatar, "管理员的官网直链不能缺"

    config = AppConfig()
    monkeypatch.setattr(character_avatars, "avatar_dir", lambda _config: tmp_path)
    name = character_avatars.avatar_name(avatar)
    assert name, "官网直链要能取出安全文件名"
    (tmp_path / name).write_bytes(b"png")
    prepared = character_avatars.ensure_avatars(config, [avatar])
    assert prepared["files"] == {avatar: name}
    assert prepared["pending"] == []


def test_fold_merges_split_rows_and_prefers_the_default_look() -> None:
    rows = [
        {"name": "小刻", "key": "sweetpie", "aliases": ["小刻"]},
        {"name": "男管理员", "codename": "Endministrator", "key": "endministrator2",
         "avatar": "https://x/male.png", "aliases": ["男管理员", "endministrator2"]},
        {"name": "女管理员", "codename": "Endministrator", "key": "endministrator1",
         "avatar": "https://x/female.png", "aliases": ["女管理员", "管理员", "endministrator1"]},
    ]
    folded = fold_legacy_names(rows)
    assert [r["name"] for r in folded] == ["小刻", "管理员"]
    admin = folded[1]
    assert admin["avatar"] == "https://x/female.png"
    assert admin["key"] == "endministrator1"
    assert {"男管理员", "女管理员", "endministrator2"} <= set(admin["aliases"])


def test_fold_leaves_a_table_without_legacy_rows_alone() -> None:
    rows = [{"name": "小刻"}, {"name": "管理员", "aliases": ["管理员"]}]
    assert fold_legacy_names(rows) == rows


def test_merge_aggregates_the_two_official_rows_into_one() -> None:
    official = {
        "total": 3,
        "characters": [
            {"name": "管理员", "codename": "Endministrator", "key": "endministrator2",
             "avatar": "https://x/male.png"},
            {"name": "管理员", "codename": "Endministrator", "key": "endministrator1",
             "avatar": "https://x/female.png"},
            {"name": "小刻", "codename": "Kay", "key": "sweetpie", "avatar": "https://x/kay.png"},
        ],
    }
    merged = character_sync.merge_payload(_bundled(), official)
    rows = merged["payload"]["characters"]
    names = [str(item.get("name") or "") for item in rows]
    assert names.count("管理员") == 1
    assert "男管理员" not in names and "女管理员" not in names
    admin = next(item for item in rows if item["name"] == "管理员")
    assert admin["avatar"] == "https://x/female.png", "头像用默认外观那张"
    assert "男管理员" in admin["aliases"] and "endministrator2" in admin["aliases"]


def test_split_rows_in_an_old_runtime_table_are_folded() -> None:
    """升级前写进数据根的运行时表还是拆开的两条：合并读取时折成一条。"""
    legacy = {"characters": [
        {"name": "女管理员", "codename": "Endministrator", "key": "endministrator1",
         "aliases": ["女管理员", "管理员", "endministrator"]},
        {"name": "男管理员", "codename": "Endministrator", "key": "endministrator2",
         "aliases": ["男管理员", "endministrator2"]},
    ]}
    combined = character_sync.combine_tables(_bundled(), legacy)
    names = [str(item.get("name") or "") for item in combined["characters"]]
    assert names.count("管理员") == 1
    assert "男管理员" not in names and "女管理员" not in names


def test_conflict_group_merges_legacy_names() -> None:
    from endfieldmodcontroller.mods.constants import LEGACY_CHARACTER_NAMES

    assert LEGACY_CHARACTER_NAMES.get("男管理员") == LEGACY_CHARACTER_NAMES.get("女管理员") == "管理员"


def test_site_category_lands_on_the_administrator() -> None:
    """商城分类 → 角色：男女两个分类都落到同一个「管理员」。"""
    for suffix in ("F", "M"):
        meta = {"site_category": f"Skins / Operators / Endministrator ({suffix})",
                "site_category_root": "Skins"}
        assert core.infer_kind_and_group(["-__0130c"], meta, None) == ("character", "管理员")


def test_explicit_english_admin_alias_lands_on_the_administrator() -> None:
    """meta 里显式写了 `Endministrator (F)` / `(M)` 也要折成「管理员」，不能掉进「其他」。"""
    for value in ("Endministrator (F)", "Endministrator (M)", "endministrator1", "endministrator2"):
        meta = {"group": value}
        kind, group = core.infer_kind_and_group(["x"], meta, None)
        assert (kind, group) == ("character", "管理员")
        detail = core.infer_character_detail(["x"], meta, kind)
        assert detail["character"] == "管理员"
        assert detail["confidence"] == "high"
