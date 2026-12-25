# SPDX-License-Identifier: AGPL-3.0-only
"""商城页区分「女管理员 / 男管理员」的契约测试。"""
from __future__ import annotations

from endfieldmodcontroller import modstore
from endfieldmodcontroller.usecases.store import names as uc_names
from endfieldmodcontroller.usecases.store import records as uc_records
from support.fakes import fake_store_ports


def _alias_ports():
    return fake_store_ports(aliases={
        "character_pairs": lambda: [
            ("Endministrator", "管理员"),
            ("Perlica", "佩丽卡"),
        ]
    })


def test_store_distinguishes_female_and_male_endministrator_names():
    ports = _alias_ports()
    assert uc_names.chinese_character(ports, "Endministrator (F)") == "女管理员"
    assert uc_names.chinese_character(ports, "Endministrator (M)") == "男管理员"
    assert uc_names.chinese_character(ports, "Endministrator") == "管理员"


def test_store_category_counts_keep_genders_separate():
    items = [
        {"id": 1, "root_category": "Skins", "character": "Endministrator (F)", "nsfw": False},
        {"id": 2, "root_category": "Skins", "character": "Endministrator (F)", "nsfw": False},
        {"id": 3, "root_category": "Skins", "character": "Endministrator (M)", "nsfw": False},
    ]
    counted = uc_records.category_counts(items, nsfw="blur")
    assert counted["characters"]["Endministrator (F)"] == 2
    assert counted["characters"]["Endministrator (M)"] == 1
    assert counted["total"] == 3


def test_store_facade_maps_endministrator_genders():
    assert modstore.chinese_character("Endministrator (F)") == "女管理员"
    assert modstore.chinese_character("Endministrator (M)") == "男管理员"
