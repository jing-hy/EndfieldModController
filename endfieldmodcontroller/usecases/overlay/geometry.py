# SPDX-License-Identifier: AGPL-3.0-only
"""面板落在哪儿：贴右侧、越界裁剪、拖动钳制（**纯几何，零 IO**）。

高 DPI 下调用方传的是**物理像素**工作区，这里只负责缩放与贴边，不做 DPI 换算
（换算在 `screen.dpi_scale`，由 `host` 乘进 scale）。
"""
from __future__ import annotations

from dataclasses import dataclass

from .style import DEFAULT_MARGIN, DEFAULT_SIZE

#: 拖动时窗口至少要留在屏幕内的像素（`x` 允许露 80px、`y` 允许露 60px 的标题区）。
_DRAG_KEEP_X = 80
_DRAG_KEEP_Y = 60


@dataclass(frozen=True)
class Bounds:
    x: int
    y: int
    width: int
    height: int

    def to_tuple(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.width, self.height)


def compute_bounds(
    work_area: tuple[int, int, int, int],
    size: tuple[int, int] = DEFAULT_SIZE,
    margin: tuple[int, int] = DEFAULT_MARGIN,
    scale: float = 1.0,
) -> Bounds:
    """把面板贴在显示器工作区右侧。

    `work_area` 是 `(left, top, right, bottom)`（Win32 语义，右下角是开区间）。
    高 DPI 下调用方传的是**物理像素**工作区，这里只负责缩放与贴边，不做 DPI 换算。
    """
    left, top, right, bottom = work_area
    safe_scale = max(0.5, min(2.5, float(scale or 1.0)))
    width = max(200, min(int(round(size[0] * safe_scale)), max(200, right - left)))
    height = max(200, min(int(round(size[1] * safe_scale)), max(200, bottom - top)))
    margin_x, margin_y = margin
    x = right - width - int(margin_x)
    y = top + int(margin_y)
    # 越界裁剪：贴边时不把窗口推出工作区（多显示器/任务栏在上方时 y 可能为负）
    x = max(left, min(x, right - width))
    y = max(top, min(y, bottom - height))
    return Bounds(x=x, y=y, width=width, height=height)


def clamp_drag(
    virtual: tuple[int, int, int, int],
    size: tuple[int, int],
    start_win: tuple[int, int],
    start_cursor: tuple[int, int],
    cursor: tuple[int, int],
) -> tuple[int, int]:
    """拖动中的窗口左上角：起点 + 光标位移，再**钳制在虚拟屏幕范围内**。

    坐标一旦算飞，窗口会跑到屏幕外，用户看到的就是"一拖就没了"（2026-11-29 实测反馈）。
    """
    left, top, right, bottom = virtual
    width, height = size
    x = int(start_win[0]) + (int(cursor[0]) - int(start_cursor[0]))
    y = int(start_win[1]) + (int(cursor[1]) - int(start_cursor[1]))
    x = max(left - width + _DRAG_KEEP_X, min(x, right - _DRAG_KEEP_X))
    y = max(top, min(y, bottom - _DRAG_KEEP_Y))
    return x, y
