# SPDX-License-Identifier: AGPL-3.0-only
"""统一面板的数据层 —— **兼容门面**（旧入口，名字一个不改）。

## 为什么需要这一层

游戏内面板过去是 ReShade addon：它和 EFMI **在同一个进程里**，所以点按钮时可以
直接 IAT hook EFMI 的 `GetAsyncKeyState`（见 `reshade_addon/src/vkey_inject.h`），
把 Mod 自己的原键"伪造"出来。外部窗口没有这个条件：

* 合成输入（`SendInput` / `keybd_event` / `PostMessage`）在终末地会被输入过滤吞掉
  —— 2026-10-01 的三批对照探针全部 0 触发，这是 `vkey_inject.h` 头注释里记着的事；
* 跨命名空间**赋值语句**会被 3DMigoto 静默丢弃（`core.generate_controller_files` 里 2026-10-02 的实测）。

只剩一条官方通道：**`d3dx_user.ini` 的持久变量 + F10（config_reload）**。
3DMigoto 在重载时会把持久变量读回去，于是"改值 + 重载"等价于"按一次那个键"。

## 分层（2026-12-12 v2 重构 · 卡 #39）

真正的实现住在 `usecases/panel/`（`views` / `state` / `apply` / `throttle`），
读写文件一律走 `usecases/panel/ports.py` 的 `Storage` 端口（`adapters/overlay_ports.py`）。
本文件只做**同名转发**：`tests/launch/test_panel_model.py` 与其它调用方按旧名取用，
名字漂移会变成运行时 AttributeError。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from .adapters.overlay_ports import build_panel_ports as _build_panel_ports
from .usecases.panel import apply as _apply
from .usecases.panel import state as _state
from .usecases.panel import views as _views
from .usecases.panel.throttle import (  # noqa: F401
    MIN_ACTION_INTERVAL_SECONDS,
    ActionThrottle,
)
from .usecases.panel.views import (  # noqa: F401
    MANIFEST_NAME,
    ActionView,
    PanelDataError,
    build_views,
    group_views,
)

# 纯判断：同一个函数对象（组件的对外承诺与调用方共享同一份语义）
current_index = _state.current_index
_unsupported_reason = _views._unsupported_reason


def load_views(controller_dir: Path) -> tuple[dict[str, Any], list[ActionView]]:
    """读 `actions.json` 并返回 `(清单原文, 视图列表)`。"""
    return _views.load_views(_build_panel_ports().storage, Path(controller_dir))


def read_current(user_ini_path: Path, keys: Iterable[str]) -> dict[str, str]:
    """一次读完 d3dx_user.ini，取出这批判目标变量的当前值。"""
    return _state.read_current(_build_panel_ports().storage, Path(user_ini_path), keys)


def apply_action(view: ActionView, user_ini_path: Path) -> dict[str, Any]:
    """把这个动作切到下一档，写进 d3dx_user.ini。"""
    return _apply.apply_action(_build_panel_ports().storage, view, Path(user_ini_path))


def record_missing(view: ActionView, user_ini_path: Path,
                   current: dict[str, str] | None = None) -> int:
    """把「当前档位」写进 d3dx_user.ini —— 只补**没记录过**的键，返回写入的键数。"""
    return _state.record_missing(
        _build_panel_ports().storage, view, Path(user_ini_path), current,
    )


__all__ = [
    "MANIFEST_NAME", "MIN_ACTION_INTERVAL_SECONDS", "ActionThrottle", "ActionView",
    "PanelDataError", "_unsupported_reason", "apply_action", "build_views", "current_index",
    "group_views", "load_views", "read_current", "record_missing",
]
