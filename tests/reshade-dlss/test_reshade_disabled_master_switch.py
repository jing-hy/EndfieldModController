# SPDX-License-Identifier: AGPL-3.0-only
"""总闸：「禁用所有 ReShade 注入」（2026-10-09 用户要求）。

用户原话：「在注入开关最上边做一个和其他不一样一点、明显一点的，写禁用所有 reshade 注入，
详情写明阻止所有 reshade 注入，会导致…（所有需要 reshade 的）不可用，但能大幅提升账号
安全性（风险不为零）……这个开了之后就……阻止所有 reshade 注入，要加一层保险，就算之前有
reshade 注入，也能清理出终末地」。随后明确：「**不是 dlss4 互斥，是禁用，直接不能点开开关
那种**」。

本文件守住八件事：

① `reshade_base_wanted()` **最优先**判总闸 ⇒ 开着就一个底座都不注入
   （压过 `minimal_injection` 与三个 addon 开关）；
② 总闸开着时，**四个**依赖 ReShade 的开关直接拒、且不写配置（"点不开"那种）
   —— 第四个是「Mod 快捷键锁定」（2026-10-13 用户：「**mod 快捷键锁定在 reshade 注入
   防护开的时候一起锁**」；面板就在 ReShade 里，没注入就没面板，锁了原键等于拿走入口）；
③ 开总闸把那四个开关**实际关掉**（留着"开着"会让人以为还在生效），
   包括 `minimal_injection` 本来就没开时也要单独补一次锁键；
④ **保险**：开总闸会把游戏目录里已有的 ReShade 痕迹搬出去（有备份、可还原）；
⑤ `auto_clean_before_launch` 在总闸开着时**无视**「启动前清除第三方注入」那个设置；
⑥ 前端：总闸排在 **第一个**、依赖它的开关点不开（已迁到 frontend/tests/launch-reshade-lock.test.js）；
⑦ **默认值**（2026-10-13 用户定：「默认状态是开关 reshade 防护开，reshade 管的关，
   其他都开」）⇒ `reshade_disabled=True`、`minimal_injection=False`、其余开关仍为 True；
⑧ **开锁键不得绕过总闸**：总闸开着时 `set_hotkey_takeover(True)` 既要被拒，也不能把
   `minimal_injection` 带开（用户实测报的 bug：「开锁快捷键，就算开了防 reshade 注入，
   统一面板的开关也会开」）。

全部离线：不联网、不碰真实游戏目录（`detect_game_dir` 一律指向 tmp_path）。
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from endfieldmodcontroller import api as api_mod
from endfieldmodcontroller import game_clean, reshade_integration
from endfieldmodcontroller.config import AppConfig

DEPENDENT = ("minimal_injection", "dlss5_addon_enabled",
             "firstperson_addon_enabled")

#: 「关掉时」在 `set_reshade_disabled` 返回里出现的标签（与依赖开关一一对应）。
#  2026-11-29：`hotkey_takeover` 已移出 —— 锁键与 ReShade 无关，总闸不再碰它。
DEPENDENT_LABELS = {"统一管理器", "DLSS5 神经渲染", "第一人称视角"}

#: 假的 ReShade 载荷（内容里有 `ReShade` 字样 ⇒ 判据会认它是第三方注入物）。
RESHADE_PAYLOAD = b"MZ" + b"\x00" * 64 + b"ReShade\x00crosire"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    """假数据根 + 假游戏目录 + 一个**绕过 __init__** 的 api 实例（不碰真实环境）。"""
    game = tmp_path / "game"
    game.mkdir(parents=True, exist_ok=True)
    (game / "Endfield.exe").write_bytes(b"MZ")
    # 游戏目录里的 ReShade 痕迹（净化该搬走的东西）
    (game / "d3d12.dll").write_bytes(RESHADE_PAYLOAD)
    (game / "ReShade.ini").write_text("[ReShade]\n", encoding="utf-8")

    monkeypatch.setattr(AppConfig, "runtime_path", property(lambda self: tmp_path / "runtime"))
    monkeypatch.setattr(AppConfig, "dlss5_path", property(lambda self: tmp_path / "runtime" / "dlss5"))
    monkeypatch.setattr(AppConfig, "game_exe_path", property(lambda self: game / "Endfield.exe"))
    monkeypatch.setattr(AppConfig, "save", lambda self: None, raising=False)
    monkeypatch.setattr(reshade_integration, "detect_game_dir",
                        lambda config, game_dir=None, **kw: Path(game_dir) if game_dir else game)
    (tmp_path / "runtime" / "logs").mkdir(parents=True, exist_ok=True)

    inst = api_mod.EndfieldModControllerApi.__new__(api_mod.EndfieldModControllerApi)
    inst.config = AppConfig(runtime_dir=str(tmp_path / "runtime"),
                            library_dir=str(tmp_path / "library"),
                            dlss5_dir=str(tmp_path / "runtime" / "dlss5"),
                            builtin_runtime_dir=str(tmp_path / "runtime" / "builtin"))
    return SimpleNamespace(inst=inst, game=game, tmp=tmp_path, config=inst.config)


# ---------------------------------------------------------------------------
# ⓪ 默认值（2026-10-13 用户定）
# ---------------------------------------------------------------------------
def test_defaults_are_safe_and_consistent():
    """★ 默认：**防护开、ReShade 管的关、其他都开**。

    用户原话：「默认状态是开关 reshade 防护开，reshade 管的关，其他都开」。
    """
    config = AppConfig()

    assert config.reshade_disabled is True, "「禁用所有 ReShade 注入」默认要开着"
    assert config.minimal_injection is False, "统一管理器（ReShade 管的）默认要关着"
    # ⚠️ 2026-10-19：jiggle_efmi_injection 已删除 —— 触摸形变 Mod 改成库里的普通
    # 辅助 Mod（开关是辅助 Mod 页的勾选），不再是一个注入开关。
    for key in ("dlss5_injection", "dlss5_addon_enabled", "firstperson_addon_enabled",
                "efmi_injection", "secondary_motion_injection", "poser_injection",
                "hotkey_takeover"):
        assert getattr(config, key) is True, f"{key} 应保持默认开"


# ---------------------------------------------------------------------------
# ① 总闸压过一切
# ---------------------------------------------------------------------------
def test_master_switch_beats_every_other_switch():
    """★ 总闸开着 ⇒ 一个底座都不注入，哪怕其它开关全开。"""
    config = AppConfig(reshade_disabled=True, minimal_injection=True,
                       dlss5_addon_enabled=True, firstperson_addon_enabled=True)

    wanted, reason = reshade_integration.reshade_base_wanted(config)

    assert wanted is False
    assert "禁用所有 ReShade 注入" in reason


def test_without_master_switch_nothing_changes():
    """关着时行为与以前**完全一致**（不能把正常用户也挡了）。

    ⚠️ 这里必须**显式**传 `reshade_disabled=False`：默认值自 2026-10-13 起是 True
    （安全默认），不写就会变成"总闸开着"，把这些断言全部误判成失败。
    """
    assert reshade_integration.reshade_base_wanted(
        AppConfig(minimal_injection=True, reshade_disabled=False))[0] is True
    assert reshade_integration.reshade_base_wanted(
        AppConfig(minimal_injection=False, dlss5_addon_enabled=True,
                  reshade_disabled=False))[0] is True
    assert reshade_integration.reshade_base_wanted(
        AppConfig(minimal_injection=False, dlss5_addon_enabled=False,
                  firstperson_addon_enabled=False, reshade_disabled=False))[0] is False


# ---------------------------------------------------------------------------
# ② "点不开"：后端直接拒
# ---------------------------------------------------------------------------
def test_dependent_switches_are_rejected_while_master_is_on(env):
    env.config.reshade_disabled = True

    for call_it in (lambda: env.inst.set_minimal_injection(True),
                    lambda: env.inst.set_component_addon("dlss5", True),
                    lambda: env.inst.set_component_addon("firstperson", True)):
        result = call_it()
        assert result["ok"] is False, result
        assert result.get("rejected") == "reshade_disabled", result
        assert "禁用所有 ReShade 注入" in result["message"]


def test_hotkey_lock_is_not_blocked_by_the_master_switch(env):
    """2026-11-29：锁键与 ReShade 解绑 —— 总闸开着也不该拒它（它不往游戏目录写东西）。"""
    env.config.reshade_disabled = True
    env.config.hotkey_takeover = False

    result = env.inst.set_hotkey_takeover(True)

    assert result.get("rejected") != "reshade_disabled"
    assert env.config.hotkey_takeover is True


def test_rejected_switch_does_not_write_config(env):
    """被拒时**不写配置** —— 前端正是据此把开关弹回去的。"""
    env.config.reshade_disabled = True
    env.config.dlss5_addon_enabled = False

    env.inst.set_component_addon("dlss5", True)

    assert env.config.dlss5_addon_enabled is False


def test_locking_hotkeys_never_touches_the_reshade_panel(env):
    """锁键不再和「统一管理器」联动（2026-11-29 解绑）。

    旧实现开锁键会无条件把 `minimal_injection` 置 True（用户当年报过"就算开了防 ReShade
    注入，面板开关也会被带开"）；解绑后锁键既不带开面板，也不被总闸拒。
    """
    env.config.reshade_disabled = True
    env.config.hotkey_takeover = False
    env.config.minimal_injection = False

    result = env.inst.set_hotkey_takeover(True)

    assert env.config.hotkey_takeover is True
    assert env.config.minimal_injection is False, "锁键不该再把统一管理器带开"
    assert result.get("rejected") != "reshade_disabled"


def test_locking_hotkeys_keeps_minimal_injection_untouched(env):
    """总闸关着时也一样：开锁键只改锁键，不动「统一管理器」。"""
    env.config.reshade_disabled = False
    env.config.minimal_injection = False
    env.config.hotkey_takeover = False

    result = env.inst.set_hotkey_takeover(True)

    assert result["ok"] is True
    assert env.config.hotkey_takeover is True
    assert env.config.minimal_injection is False


# ---------------------------------------------------------------------------
# ③ 开总闸 ⇒ 把那四个实际关掉
# ---------------------------------------------------------------------------
def test_enabling_master_switch_closes_the_dependents(env):
    for key in DEPENDENT:
        setattr(env.config, key, True)

    result = env.inst.set_reshade_disabled(True)

    assert result["ok"] is True
    assert env.config.reshade_disabled is True
    for key in DEPENDENT:
        assert getattr(env.config, key) is False, f"{key} 应该被关掉"
    assert set(result["closed"]) == DEPENDENT_LABELS


def test_master_switch_leaves_hotkey_lock_alone(env):
    """2026-11-29：总闸不再顺手关锁键（锁键与 ReShade 无关）。"""
    env.config.minimal_injection = False
    env.config.dlss5_addon_enabled = False
    env.config.firstperson_addon_enabled = False
    env.config.hotkey_takeover = True

    result = env.inst.set_reshade_disabled(True)

    assert env.config.hotkey_takeover is True, "总闸不该碰锁键"
    assert "Mod 快捷键锁定" not in (result.get("closed") or [])


def test_disabling_master_switch_does_not_turn_anything_back_on(env):
    """关总闸只落盘 —— 要不要开那些功能由用户自己决定。"""
    for key in DEPENDENT:
        setattr(env.config, key, False)
    env.config.reshade_disabled = True

    result = env.inst.set_reshade_disabled(False)

    assert result["ok"] is True
    assert env.config.reshade_disabled is False
    for key in DEPENDENT:
        assert getattr(env.config, key) is False, f"{key} 不该被自动打开"


# ---------------------------------------------------------------------------
# ④ 保险：把已有 ReShade 注入清理出终末地
# ---------------------------------------------------------------------------
def test_enabling_master_switch_cleans_reshade_out_of_the_game_dir(env):
    """★「就算之前有 reshade 注入，也能清理出终末地」—— 而且必须可还原。"""
    result = env.inst.set_reshade_disabled(True)

    assert result["ok"] is True
    assert not (env.game / "ReShade.ini").exists(), "ReShade 痕迹必须被搬出游戏目录"
    # ⚠️ `d3d12.dll` 是**系统模块名**，但**原版游戏目录本来就没有它**（游戏从 System32 加载）。
    #    2026-12-02 起，没有可信基线时净化**不补任何文件**（System32 版不是游戏原版），
    #    所以这里断言"被搬走"，而不是"被换成了另一份"。基线机制见 `game_original`。
    assert not (env.game / "d3d12.dll").exists(), "注入物被搬走后不补 System32 版"
    assert result["backup_dir"], "搬走必须留下可还原的备份"
    assert (Path(result["backup_dir"]) / "files" / "d3d12.dll").read_bytes() == RESHADE_PAYLOAD
    assert any(item["category"] in ("reshade", "loader_proxy") for item in result["moved"])


# ---------------------------------------------------------------------------
# ⑤ 启动前净化：总闸开着时那道设置关不掉保险
# ---------------------------------------------------------------------------
def test_auto_clean_is_forced_while_master_is_on(env, monkeypatch):
    monkeypatch.setattr(game_clean, "_game_running", lambda: False)
    env.config.clear_game_injections_on_launch = False      # 用户把那个设置关了
    env.config.reshade_disabled = True                      # 但总闸开着

    report = game_clean.auto_clean_before_launch(env.config)

    assert report.get("skipped") != "switch_off", "总闸开着时不许因为那个设置而跳过清理"
    assert not (env.game / "ReShade.ini").exists(), "总闸开着时这道保险必须真的动手"


def test_auto_clean_respects_the_setting_when_master_is_off(env, monkeypatch):
    monkeypatch.setattr(game_clean, "_game_running", lambda: False)
    env.config.clear_game_injections_on_launch = False
    env.config.reshade_disabled = False

    report = game_clean.auto_clean_before_launch(env.config)

    assert report.get("skipped") == "switch_off"
    assert (env.game / "d3d12.dll").is_file(), "总闸没开时照旧尊重用户设置"


# ---------------------------------------------------------------------------
# ⑥ 前端（已迁到行为测试）
# ---------------------------------------------------------------------------
# 原先这四条是扫 LaunchPage.vue 源码找字符：
#   * test_frontend_master_switch_is_the_first_one（总闸必须在 SWITCHES 第一个）
#   * test_frontend_locks_the_dependents_while_master_is_on（依赖开关必须挂锁、锁键不许灰）
#   * test_frontend_copy_names_every_affected_feature（详情文案必须逐字写出功能与代价）
#   * test_frontend_panel_and_lock_sit_together_and_ship_in_both_editions（面板与锁键相邻、两版都有）
# 现在改由真挂载页面、点开关看效果的行为测试守：
#   frontend/tests/launch-reshade-lock.test.js
#     - 总闸开着 ⇒ 只有依赖它的两个开关 disabled，其余照常可点；
#     - 被锁的开关点了**不发任何后端调用**；
#     - 第一个开关点下去就是 set_reshade_disabled（= 总闸排第一，用户看到的顺序）；
#     - lite 下没有 ReShade 那一组，但面板 / 锁键照样能改。
# ⚠️ 逐字文案断言按现行测试规范**删除**（改措辞就红、且证明不了任何行为）；
#    "文案写明了哪些功能受影响"落到上面"哪些开关被灰掉"这个可观测事实上。


# ---------------------------------------------------------------------------
# ⑦ 配置一致性收敛（老配置升级上来时把"两个都开"纠正掉）
# ---------------------------------------------------------------------------
def test_consistency_sweep_closes_dependents_left_over_from_an_old_config(env):
    """★ 用户 2026-10-13：「现在还是聚合面板和禁用 reshade 都开，**只要禁用 reshade 开了，
    那几个都被关**」。

    老版本里总闸默认关、统一管理器默认开 ⇒ 升级后配置里两个都为真；配置自己不会纠正
    （`set_reshade_disabled` 只在"点它的那一刻"收敛），所以要有一道幂等的收敛。
    """
    env.config.reshade_disabled = True
    for key in DEPENDENT:
        setattr(env.config, key, True)

    changed = env.inst._enforce_master_switch_consistency()          # noqa: SLF001

    assert set(changed) == set(DEPENDENT), f"这四个都要被收敛: {changed}"
    for key in DEPENDENT:
        assert getattr(env.config, key) is False, f"{key} 必须落成关"


def test_consistency_sweep_is_idempotent_and_harmless(env):
    """一致时**什么都不做**（也不写盘），总闸关着时更不许动别人的开关。"""
    env.config.reshade_disabled = True
    for key in DEPENDENT:
        setattr(env.config, key, False)
    assert env.inst._enforce_master_switch_consistency() == []        # noqa: SLF001

    env.config.reshade_disabled = False
    env.config.minimal_injection = True           # 总闸关着 ⇒ 用户爱开就开着
    assert env.inst._enforce_master_switch_consistency() == []        # noqa: SLF001
    assert env.config.minimal_injection is True


def test_get_state_runs_the_consistency_sweep(tmp_path):
    """收敛要**挂在 `get_state()` 上** —— 界面一刷新就纠正老配置，不必等用户点开关。

    这里**真调** `get_state()`（真实构造的 api + 临时数据根），而不是扫源码找那行调用：
    老配置里"总闸开着、依赖开关也开着"，刷新一次状态后依赖开关必须已经落成关。
    `env` 那个夹具用 `__new__` 绕过构造（没有 `_ui_ready` 这些运行期成员），所以另起一个。
    """
    for name in ("runtime", "library"):
        (tmp_path / name).mkdir(parents=True, exist_ok=True)
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps({"data_root": "", "runtime_dir": "runtime", "library_dir": "library"}),
        encoding="utf-8",
    )
    api = api_mod.EndfieldModControllerApi(str(config_file))
    api.config.reshade_disabled = True
    for key in DEPENDENT:
        setattr(api.config, key, True)

    state = api.get_state()

    for key in DEPENDENT:
        assert getattr(api.config, key) is False, f"{key} 没被收敛 ⇒ 刷新完还是「总闸开 + 功能也开」"
        assert state["config"][key] is False, f"{key} 收敛后没出现在 get_state 的 config 里"
