# SPDX-License-Identifier: AGPL-3.0-only
"""外部面板窗口宿主的纯逻辑测试。

窗口真机行为（不抢前台、点击不激活）没法在单测里验，已经由 `_tmp/p0` 的采样实验
定过结论；这里钉的是**能离线算错**的那部分：贴边定位、越界裁剪、热键解析。
"""

from __future__ import annotations

import pytest

from endfieldmodcontroller import overlay_host


def test_compute_bounds_sticks_to_right_edge() -> None:
    bounds = overlay_host.compute_bounds((0, 0, 2560, 1440))
    # 尺寸是 `_DEFAULT_SIZE`（2026-11-29 用户「界面有点小气」⇒ 从 360x640 提到 384x700），
    # 断言跟着常量走，别把具体数字抄一遍。
    assert bounds.width == overlay_host._DEFAULT_SIZE[0]
    assert bounds.height == overlay_host._DEFAULT_SIZE[1]
    assert bounds.x == 2560 - overlay_host._DEFAULT_SIZE[0] - 12
    assert bounds.y == 90


def test_compute_bounds_respects_secondary_monitor_origin() -> None:
    # 第二块屏在右侧：left=2560，右边界 5120
    bounds = overlay_host.compute_bounds((2560, 0, 5120, 1440))
    assert bounds.x == 5120 - overlay_host._DEFAULT_SIZE[0] - 12
    assert bounds.x >= 2560


def test_compute_bounds_clips_on_small_screen() -> None:
    # 屏幕比面板还窄：宽度收敛到工作区宽度，x 不越界
    bounds = overlay_host.compute_bounds((0, 0, 320, 480))
    assert bounds.width <= 320
    assert bounds.height <= 480
    assert 0 <= bounds.x <= 320 - bounds.width


def test_compute_bounds_scales_with_dpi() -> None:
    small = overlay_host.compute_bounds((0, 0, 3840, 2160), scale=1.0)
    large = overlay_host.compute_bounds((0, 0, 3840, 2160), scale=1.5)
    assert large.width > small.width
    assert large.height > small.height
    assert large.x == 3840 - large.width - 12


def test_compute_bounds_scale_is_clamped() -> None:
    # 离谱的缩放值不能把窗口算成负数或大到离谱
    for scale in (0.01, 99.0):
        bounds = overlay_host.compute_bounds((0, 0, 1920, 1080), scale=scale)
        assert bounds.width >= 200
        assert bounds.height >= 200


@pytest.mark.parametrize("text,expected", [
    ("Ctrl+Alt+F9", (overlay_host.MOD_CONTROL | overlay_host.MOD_ALT, 0x78)),
    ("alt+f8", (overlay_host.MOD_ALT, 0x77)),
    ("Shift+Ctrl+Shift+F10", (overlay_host.MOD_CONTROL | overlay_host.MOD_SHIFT, 0x79)),
    ("Ctrl+Alt+M", (overlay_host.MOD_CONTROL | overlay_host.MOD_ALT, ord("M"))),
    ("Ctrl+Alt+7", (overlay_host.MOD_CONTROL | overlay_host.MOD_ALT, ord("7"))),
])
def test_parse_hotkey_accepts_common_forms(text: str, expected: tuple[int, int]) -> None:
    assert overlay_host.parse_hotkey(text) == expected


@pytest.mark.parametrize("text", ["", "   ", "Ctrl+Foo", "F9+F10", "Ctrl+", "+", "不认识"])
def test_parse_hotkey_rejects_garbage(text: str) -> None:
    assert overlay_host.parse_hotkey(text) is None


def test_format_hotkey_round_trips_default() -> None:
    parsed = overlay_host.parse_hotkey(overlay_host.DEFAULT_HOTKEY)
    assert parsed is not None
    assert overlay_host.format_hotkey(*parsed) == overlay_host.DEFAULT_HOTKEY


def test_force_foreground_without_handle_returns_false() -> None:
    # 别抛：热键回调里拿 0 句柄时要能安全降级
    assert overlay_host.force_foreground(0) is False
