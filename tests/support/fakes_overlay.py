# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层 / 面板动作两个子域的假端口（**本域专用，不动 `support/fakes.py`**）。

为什么单独一个文件（2026-12-12 卡 #39 并行重构约定）：`fakes.py` 被多个 lane 同时引用，
往里面加函数会撞车；工厂函数名带域名前缀，冲突面归零。

工厂本身**复用** `fakes.py` 里的那套桩（按 `Ports` 协议逐个造、按注解给默认返回值、
记录调用），不复制一份 —— 两边行为漂移正是最容易出假绿的地方。

用法：

    from support.fakes_overlay import fake_overlay_ports
    ports = fake_overlay_ports(screen={"work_area_of_foreground": lambda: (0, 0, 1920, 1080)})
    service = OverlayService(config, ports, make_panel_api=lambda: api)
"""
from __future__ import annotations

from typing import Any, Callable

from endfieldmodcontroller.usecases.overlay import ports as overlay_ports
from endfieldmodcontroller.usecases.panel import ports as panel_ports

# 私有的桩工厂：这里是唯一一处复用（复制一份 = 两套默认值必然漂移）
from support.fakes import _Recorder, _make_ports


def fake_overlay_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """覆盖层的一整组假端口（6 个端口，见 `usecases/overlay/ports.py`）。

    用法：`fake_overlay_ports(windows={"resolve_hwnd": lambda win, timeout=3.0: 4242})`
    —— "门禁过了才建窗""游戏退出就收起"这类编排可以直接测，既不必真建窗，也不碰 Win32。
    """
    return _make_ports(overlay_ports.Ports, "Overlay", _Recorder(), **overrides_by_group)


def fake_panel_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """面板动作的一整组假端口（4 个端口，见 `usecases/panel/ports.py`）。

    用法：`fake_panel_ports(storage={"read_text": lambda path, errors="strict": "{}"})`
    """
    return _make_ports(panel_ports.Ports, "Panel", _Recorder(), **overrides_by_group)


__all__ = ["fake_overlay_ports", "fake_panel_ports"]
