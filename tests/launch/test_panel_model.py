# SPDX-License-Identifier: AGPL-3.0-only
"""统一面板数据层（panel_model）的回归测试。

钉住的是"外部面板凭什么能改档位"这条链上的每个判定，全部是踩过或容易踩的点：

  ① **不能切的动作必须明说原因**：command 型（按下即复位）如果被当成开关写进
     d3dx_user.ini，用户点了没反应还以为是 bug；
  ② **读不到当前值时要落到第一档**，不能写出一个不存在的值；
  ③ **只改目标行**：d3dx_user.ini 是 3DMigoto 自己的持久库，写坏一行会连带别的 Mod 复位；
  ④ 连点要能被节流挡住（读全文-改一行-整份替换会反复和游戏抢写）。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from endfieldmodcontroller import panel_model

BS = chr(92)
COAT_KEY = "$" + BS + "mods" + BS + "peilika" + BS + "coat" + BS + "0.ini" + BS + "coat"


def _action(**kwargs):
    base = {
        "id": "a1",
        "label": "外套",
        "kind": "cycle",
        "char_group": "佩丽卡",
        "mod_name": "佩丽卡-外套",
        "values": ["0", "1"],
        "targets": [COAT_KEY],
        "option_values": [["0", "1"]],
        "wire_id": 1,
    }
    base.update(kwargs)
    return base


def _manifest(*actions):
    return {"controller_namespace": "controller", "actions": list(actions)}


def test_build_views_keeps_switchable_cycle_actions() -> None:
    views = panel_model.build_views(_manifest(_action()))
    assert len(views) == 1
    view = views[0]
    assert view.switchable is True
    assert view.label == "外套"
    assert view.char_group == "佩丽卡"
    assert view.option_values == (("0", "1"),)


def test_build_views_keeps_no_action_mod_visible_but_unsupported() -> None:
    """没有开关的纯外观 Mod 也要在面板里留一行（显示为不可切换），不能凭空消失。"""
    views = panel_model.build_views({"actions": [{
        "id": "no-actions-kay", "wire_id": 1,
        "label": "无需面板开关（外观直接生效）", "kind": "info",
        "mod_name": "kay", "char_group": "小刻",
        "values": [], "targets": [], "option_values": [],
    }]})
    assert len(views) == 1
    assert views[0].switchable is False
    assert "外观" in views[0].unsupported_reason


def test_build_views_marks_eff_mod_unsupported() -> None:
    views = panel_model.build_views({"actions": [{
        "id": "eff-kay", "wire_id": 1,
        "label": "需要 EFF 框架（EFMI 不加载）", "kind": "eff",
        "mod_name": "kay", "char_group": "小刻",
        "values": [], "targets": [], "option_values": [],
    }]})
    assert views[0].switchable is False
    assert "EFF" in views[0].unsupported_reason


def test_build_views_marks_command_action_unsupported() -> None:


    views = panel_model.build_views(_manifest(_action(kind="command", targets=[], option_values=[])))
    assert views[0].switchable is False
    assert "复位" in views[0].unsupported_reason


def test_build_views_rejects_misaligned_multi_target() -> None:
    views = panel_model.build_views(_manifest(_action(
        targets=[COAT_KEY, COAT_KEY + "-b"], option_values=[["0", "1"]],
    )))
    assert views[0].switchable is False
    assert "对不齐" in views[0].unsupported_reason


def test_current_index_is_minus_one_when_unset() -> None:
    view = panel_model.build_views(_manifest(_action()))[0]
    assert panel_model.current_index(view, {}) == -1


def test_current_index_matches_value() -> None:
    view = panel_model.build_views(_manifest(_action()))[0]
    assert panel_model.current_index(view, {view.targets[0]: "1"}) == 1


def test_read_current_reads_file(tmp_path: Path) -> None:
    user_ini = tmp_path / "d3dx_user.ini"
    other = "$" + BS + "mods" + BS + "other" + BS + "x"
    user_ini.write_text(
        "[Constants]" + chr(10) + COAT_KEY + " = 1" + chr(10) + other + " = 7" + chr(10),
        encoding="utf-8",
    )
    current = panel_model.read_current(user_ini, [COAT_KEY, other])
    assert current[COAT_KEY] == "1"
    assert current[other] == "7"


def test_read_current_ignores_missing_keys(tmp_path: Path) -> None:
    user_ini = tmp_path / "d3dx_user.ini"
    user_ini.write_text("[Constants]" + chr(10), encoding="utf-8")
    assert panel_model.read_current(user_ini, [COAT_KEY]) == {}


def test_apply_action_cycles_value_and_keeps_other_lines(tmp_path: Path) -> None:
    user_ini = tmp_path / "d3dx_user.ini"
    view = panel_model.build_views(_manifest(_action()))[0]
    other = "$" + BS + "mods" + BS + "other" + BS + "keep"
    user_ini.write_text(
        "[Constants]" + chr(10) + COAT_KEY + " = 0" + chr(10) + other + " = 42" + chr(10),
        encoding="utf-8",
    )

    result = panel_model.apply_action(view, user_ini)

    assert result["ok"] is True
    assert result["to"] == "1"
    assert result["needs_reload"] is True
    text = user_ini.read_text(encoding="utf-8")
    assert COAT_KEY + " = 1" in text
    assert other + " = 42" in text          # 别的 Mod 一行都不能丢


def test_apply_action_wraps_back_to_first_option(tmp_path: Path) -> None:
    user_ini = tmp_path / "d3dx_user.ini"
    view = panel_model.build_views(_manifest(_action(
        values=["0", "1", "2"], option_values=[["0", "1", "2"]],
    )))[0]
    user_ini.write_text("[Constants]" + chr(10) + COAT_KEY + " = 2" + chr(10), encoding="utf-8")
    result = panel_model.apply_action(view, user_ini)
    assert result["to"] == "0"


def test_apply_action_merged_action_writes_all_targets(tmp_path: Path) -> None:
    user_ini = tmp_path / "d3dx_user.ini"
    keys = ["$" + BS + "ns" + BS + "hat", "$" + BS + "ns" + BS + "boots"]
    view = panel_model.build_views(_manifest(_action(
        values=["A", "B"], targets=keys, option_values=[["0", "1"], ["9", "8"]],
    )))[0]
    user_ini.write_text(
        "[Constants]" + chr(10) + keys[0] + " = 0" + chr(10) + keys[1] + " = 9" + chr(10),
        encoding="utf-8",
    )

    result = panel_model.apply_action(view, user_ini)

    assert result["ok"] is True
    text = user_ini.read_text(encoding="utf-8")
    assert keys[0] + " = 1" in text
    assert keys[1] + " = 8" in text


def test_apply_action_unsupported_does_not_touch_file(tmp_path: Path) -> None:
    user_ini = tmp_path / "d3dx_user.ini"
    user_ini.write_text("[Constants]" + chr(10) + COAT_KEY + " = 0" + chr(10), encoding="utf-8")
    view = panel_model.build_views(_manifest(
        _action(kind="command", targets=[], option_values=[])))[0]
    before = user_ini.read_text(encoding="utf-8")

    result = panel_model.apply_action(view, user_ini)

    assert result["ok"] is False
    assert result["error"]
    assert user_ini.read_text(encoding="utf-8") == before


def test_group_views_buckets_by_character_then_mod() -> None:
    views = panel_model.build_views(_manifest(
        _action(wire_id=1),
        _action(wire_id=2, id="a2", targets=[COAT_KEY + "-inner"], option_values=[["0", "1"]]),
        _action(wire_id=3, id="a3", char_group="陈千语", mod_name="陈千语-裙"),
    ))
    groups = panel_model.group_views(views)
    assert [g["char_group"] for g in groups] == ["佩丽卡", "陈千语"]
    assert [m["mod_name"] for m in groups[0]["mods"]] == ["佩丽卡-外套"]
    assert groups[0]["total"] == 2


def test_throttle_blocks_rapid_repeat() -> None:
    clock = {"now": 100.0}
    throttle = panel_model.ActionThrottle(interval=0.4, now=lambda: clock["now"])
    assert throttle.allow("a1") is True
    clock["now"] += 0.1
    assert throttle.allow("a1") is False
    clock["now"] += 0.4
    assert throttle.allow("a1") is True


def test_load_views_missing_manifest_raises(tmp_path: Path) -> None:
    with pytest.raises(panel_model.PanelDataError) as excinfo:
        panel_model.load_views(tmp_path)
    assert "动作清单" in str(excinfo.value)


def test_load_views_reads_manifest(tmp_path: Path) -> None:
    (tmp_path / "actions.json").write_text(
        json.dumps(_manifest(_action()), ensure_ascii=False), encoding="utf-8",
    )
    manifest, views = panel_model.load_views(tmp_path)
    assert manifest["controller_namespace"] == "controller"
    assert len(views) == 1

def test_apply_action_unset_starts_from_first_option(tmp_path: Path) -> None:
    """变量从未记录过时，点一下要落到第二档（否则用户看到"点了没反应"）。"""
    user_ini = tmp_path / "d3dx_user.ini"
    view = panel_model.build_views(_manifest(_action()))[0]
    result = panel_model.apply_action(view, user_ini)
    assert result["ok"] is True
    assert result["to"] == "1"
    assert user_ini.read_text(encoding="utf-8").count(view.targets[0] + " = 1") == 1

def test_record_missing_writes_initial_value_once(tmp_path: Path) -> None:
    """★ 2026-12-06 用户要求：「同一面板开始的时候不要未记录，每次开面板的时候就记录一次」。

    没记录过的动作补一条（值 = 第一档，即 mod ini 的初值，行为不变）；已有记录不覆盖。
    """
    user_ini = tmp_path / "d3dx_user.ini"
    user_ini.write_text("[Constants]" + "\n", encoding="utf-8")
    view = panel_model.build_views(_manifest(_action()))[0]

    assert panel_model.record_missing(view, user_ini) == 1
    text = user_ini.read_text(encoding="utf-8")
    assert view.targets[0] in text, text
    # 第二次：已经有记录了 ⇒ 一个都不写（幂等，不反复改文件）
    assert panel_model.record_missing(view, user_ini) == 0
