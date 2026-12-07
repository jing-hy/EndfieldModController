# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade 用例层的**行为测试**（2026-12-07，v2 重构）。

为什么单独一组：拆包之后"这次要不要注入底座 / 面板能不能用 / ini 该怎么改"这些判断住在
usecases/reshade/ 里，它们的输入是**端口**而不是真实磁盘。所以这里一律注入假端口
（tests/support/fakes.py 的 fake_reshade_ports），不碰本机目录、不读真实 ReShade.ini：

* 判断错了 = 用户看到"键被锁死、面板不存在"或"中文变方块"；
* 这里断的是**判断结果**与**有没有写盘**，不是文案。
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from endfieldmodcontroller.usecases.reshade import ini_rules as rules
from endfieldmodcontroller.usecases.reshade import panel as uc_panel
from endfieldmodcontroller.usecases.reshade import reshade_ini as uc_ini
from support.fakes import fake_reshade_ports


def _config(**overrides):
    base = dict(
        reshade_injection="xxmi_extra",
        reshade_disabled=False,
        minimal_injection=False,
        dlss5_addon_enabled=True,
        firstperson_addon_enabled=True,
        dlss5_path=Path("X:/data/dlss5"),
        user_ini_path=Path("X:/data/d3dx_user.ini"),
        panel_backend="reshade",
        hotkey_takeover=False,
        reshade_panel_font=True,
        dlss5_ini_path=Path("X:/data/dlss5/ReShade.ini"),
        reshade_runtime_path=Path("X:/data/runtime/reshade"),
    )
    base.update(overrides)
    return SimpleNamespace(**base)


# ── ① 底座要不要注入 ────────────────────────────────────────────────────


def test_base_not_wanted_when_lite():
    ports = fake_reshade_ports(environment={"is_lite": lambda: True})
    wanted, reason = uc_panel.reshade_base_wanted(ports, _config())
    assert wanted is False
    assert reason


def test_base_not_wanted_when_master_switch_off():
    """总闸必须压过三个 addon 开关 —— 否则用户点了总闸却发现面板还在。"""
    ports = fake_reshade_ports(environment={"is_lite": lambda: False})
    wanted, _ = uc_panel.reshade_base_wanted(ports, _config(reshade_disabled=True))
    assert wanted is False


def test_base_not_wanted_when_both_entrances_off():
    ports = fake_reshade_ports(environment={"is_lite": lambda: False})
    wanted, reason = uc_panel.reshade_base_wanted(
        ports, _config(dlss5_addon_enabled=False, firstperson_addon_enabled=False))
    assert wanted is False
    assert "ReShade" in reason


def test_base_wanted_when_any_entrance_on():
    ports = fake_reshade_ports(environment={"is_lite": lambda: False})
    wanted, reason = uc_panel.reshade_base_wanted(
        ports, _config(dlss5_addon_enabled=False, firstperson_addon_enabled=True))
    assert wanted is True
    assert reason == ""


# ── ② 面板能不能用 ──────────────────────────────────────────────────────


def test_takeover_refused_without_injection():
    ports = fake_reshade_ports(environment={"is_lite": lambda: False})
    possible, reason = uc_panel.takeover_possible(ports, _config(reshade_injection="none"))
    assert possible is False
    assert reason


def test_takeover_refused_when_base_dll_missing():
    ports = fake_reshade_ports(
        environment={"is_lite": lambda: False},
        files={"is_file": lambda path: False},
    )
    config = _config()
    config.reshade_dll_path = Path("X:/data/runtime/reshade/ReShade64.dll")
    possible, reason = uc_panel.takeover_possible(ports, config)
    assert possible is False
    assert "d3d12.dll" in reason


def test_takeover_refused_when_addon_missing():
    ports = fake_reshade_ports(
        environment={"is_lite": lambda: False},
        files={"is_file": lambda path: True},
        layout={"built_addon_path": lambda: None},
    )
    config = _config()
    config.reshade_dll_path = Path("X:/data/runtime/reshade/ReShade64.dll")
    possible, reason = uc_panel.takeover_possible(ports, config)
    assert possible is False
    assert "addon" in reason


# ── ③ 面板部署：overlay 承载时不写盘 ────────────────────────────────────


def test_deploy_panel_writes_nothing_when_overlay_backend():
    ports = fake_reshade_ports(
        environment={"is_lite": lambda: False},
        files={"is_file": lambda path: True},
        layout={"built_addon_path": lambda: Path("X:/pkg/endfieldmodcontroller.addon64")},
    )
    result = uc_panel.deploy_panel(ports, _config(panel_backend="overlay"), Path("X:/ctl"))
    assert result["deployed"] == []
    assert result["takeover"] is False
    assert result["reason"]
    written = [call for (group, name), calls in ports.calls.items()
               if group == "files" and name in {"copy", "write_text"} for call in calls]
    assert written == [], "overlay 承载时不该往 ReShade 目录写任何文件"


def test_deploy_panel_is_lite_safe():
    ports = fake_reshade_ports(environment={"is_lite": lambda: True})
    result = uc_panel.deploy_panel(ports, _config(), Path("X:/ctl"))
    assert result["deployed"] == []
    assert result["reason"] == "轻量版不含 ReShade"


# ── ④ ini 纯规则 ────────────────────────────────────────────────────────


def test_style_font_respects_user_choice():
    text = "[STYLE]\nFont=Consolas\n"
    new, changed, reason = rules.set_style_font(text, "C:/Windows/Fonts/msyh.ttc")
    assert changed is False
    assert new == text
    assert reason


def test_style_font_fills_empty_value():
    text = "[STYLE]\nFont=\nColor=255\n"
    new, changed, _ = rules.set_style_font(text, "C:/Windows/Fonts/msyh.ttc")
    assert changed is True
    assert "Font=C:/Windows/Fonts/msyh.ttc" in new
    assert "Color=255" in new, "同一段里其余键必须原样保留"


def test_style_font_appends_section_when_absent():
    new, changed, _ = rules.set_style_font("[GENERAL]\nA=1\n", "F")
    assert changed is True
    assert "[STYLE]" in new and "Font=F" in new


def test_camera_firstperson_reads_only_its_section():
    text = "[other]\nCameraFirstPerson=1\n[endfield-enhancer]\nCameraFirstPerson=0\n"
    assert rules.camera_firstperson(text) is False
    text2 = "[endfield-enhancer]\nCameraFirstPerson=1\n"
    assert rules.camera_firstperson(text2) is True
    assert rules.camera_firstperson("") is False


def test_apps_roundtrip_keeps_every_path():
    apps = ["C:/a/Endfield.exe", "D:/b/Other.exe"]
    text = rules.render_apps(apps)
    assert rules.parse_apps(text) == apps


def test_strip_disable_suffix_tolerates_unique_names():
    suffix = ".endfieldmodcontroller.disabled"
    assert rules.strip_disable_suffix("x.dll" + suffix, suffix) == "x.dll"
    assert rules.strip_disable_suffix("x.dll" + suffix + "-1", suffix) == "x.dll"


# ── ⑤ 面板字体：读哪一份、写前备份 ──────────────────────────────────────


def test_ensure_panel_font_reports_missing_ini_without_writing():
    ports = fake_reshade_ports(
        environment={"is_lite": lambda: False},
        files={"is_file": lambda path: False},
    )
    result = uc_ini.ensure_panel_font(ports, _config())
    assert result["changed"] is False
    assert result["reason"]


def test_ensure_panel_font_refuses_when_lite():
    ports = fake_reshade_ports(environment={"is_lite": lambda: True})
    result = uc_ini.ensure_panel_font(ports, _config())
    assert result["changed"] is False
    assert "轻量版" in result["reason"]
