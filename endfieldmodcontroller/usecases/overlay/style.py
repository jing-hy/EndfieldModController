# SPDX-License-Identifier: AGPL-3.0-only
"""面板的**观感档位**：整窗透明度、圆角、默认尺寸与边距、缩放换算（**纯函数，零 IO**）。

这些数字是"视觉定案"，不是随手可调的参数 —— 每一档后面都跟着真机截图的日子。
判断留在本文件，接口层只拿到算好的 int（像素 / alpha 字节）。
"""
from __future__ import annotations

#: 面板圆角（与 overlay.css 的 border-radius 保持一致；Region 会比它再大 2px 把角外的底色裁掉）。
_PANEL_RADIUS = 20

#: 整窗透明度。WebView2 的合成面进不了 UpdateLayeredWindow 的 DIB，所以"半透明"只能靠
#: LWA_ALPHA 统一压整窗 alpha；210/255 ≈ 0.82 是 2026-12-04 真机截图定下的档位
#: （文字仍清晰、能明显看到后面的画面）。再低文字开始发灰，再高就看不出半透明。
_PANEL_ALPHA = 210 / 255

#: 浅色主题要更实一点（浅底半透明在深色游戏画面上对比度不够，2026-12-04 真机对比截图）。
_PANEL_ALPHA_LIGHT = 235 / 255

# 2026-11-29 用户：「界面感觉有点小气」⇒ 从 360x640 提到 384x700（配合 CSS 的圆角/内距）。
DEFAULT_SIZE = (384, 700)
DEFAULT_MARGIN = (12, 90)

#: alpha 的下限：再低文字开始发灰（2026-12-04 真机对比出来的结论，见 _PANEL_ALPHA）。
MIN_ALPHA_LEVEL = 128


def clamp_alpha(value: float | None) -> float:
    """整窗透明度档位（0.5~1.0）；不给就用深色主题的默认档。"""
    if value is None:
        return _PANEL_ALPHA
    return max(0.5, min(1.0, float(value)))


def clamp_scale(value: float | None) -> float:
    """用户可调的面板缩放（config.panel_scale）钳到可用区间；0/None 当 1.0。"""
    return max(0.5, min(2.5, float(value or 1.0)))


def alpha_level(alpha: float) -> int:
    """透明度 → LWA_ALPHA 要的 0..255 字节（下限 128，见 MIN_ALPHA_LEVEL）。"""
    return max(MIN_ALPHA_LEVEL, min(255, int(round(255 * float(alpha)))))


def scaled_radius(dpi: float, radius: int = _PANEL_RADIUS) -> int:
    """按窗口 DPI 换算圆角像素（+2 让系统把 CSS 圆角外的那圈底色一起裁掉）。"""
    return int(round(int(radius) * float(dpi))) + 2
