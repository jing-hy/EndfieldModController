# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 唤起快捷键读写与统一面板冲突互斥测试。"""
from __future__ import annotations

from endfieldmodcontroller.usecases.eff import hotkey as eff_hotkey
from endfieldmodcontroller.usecases.overlay import hotkey as overlay_hotkey


SAMPLE_EFF_INI = """\
; EFF global settings
[Hotkeys]
reload=F10
gui=INSERT
toggle_mods=F11

[Graphics]
disable_camera_fade=true
"""


def test_read_and_apply_gui_hotkey_preserves_other_sections() -> None:
    assert eff_hotkey.read_gui_hotkey(SAMPLE_EFF_INI) == "INSERT"
    updated = eff_hotkey.apply_gui_hotkey(SAMPLE_EFF_INI, "Ctrl+F8")
    assert eff_hotkey.read_gui_hotkey(updated) == "Ctrl+F8"
    assert "; EFF global settings" in updated
    assert "reload=F10" in updated
    assert "toggle_mods=F11" in updated
    assert "disable_camera_fade=true" in updated


def test_apply_gui_hotkey_appends_when_missing() -> None:
    no_gui = "[Hotkeys]\nreload=F10\n\n[Graphics]\ndisable_camera_fade=true\n"
    updated = eff_hotkey.apply_gui_hotkey(no_gui, "F7")
    assert eff_hotkey.read_gui_hotkey(updated) == "F7"

    no_section = "[Graphics]\ndisable_camera_fade=true\n"
    updated2 = eff_hotkey.apply_gui_hotkey(no_section, "HOME")
    assert eff_hotkey.read_gui_hotkey(updated2) == "HOME"


def test_overlay_hotkey_supports_insert_and_canonical_match() -> None:
    assert overlay_hotkey.canonical_hotkey("ins") == "INSERT"
    assert overlay_hotkey.canonical_hotkey("Insert") == "INSERT"
    assert overlay_hotkey.canonical_hotkey("alt+ctrl+f9") == "Ctrl+Alt+F9"
    assert overlay_hotkey.canonical_hotkey("Ctrl+F9") == overlay_hotkey.canonical_hotkey("ctrl+f9")
