# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层窗口的专属 js_api —— **门面**（js_api 方法名一个不改，前端在调）。

为什么不把 `EndfieldModControllerApi` 整个挂到覆盖层窗口上：

* 它有一百多个方法（下载、卸载、铺装、清理…），覆盖层是"游戏上的一层浮窗"，
  不该具备整机管理权限 —— 一旦前端被注入脚本，攻击面完全不同；
* 覆盖层要的只有：**给我动作清单**、**切一档**、**重载**、**状态**。

分层（2026-12-12 v2 重构 · 卡 #39）：
* 判断与编排 —— `usecases/panel/`（`views` 清单与分组、`state` 当前档位与补记、
  `apply` 下一档与写入、`throttle` 点击节流、`reload` 合并 F10、`api` 本文件的对象）；
* 端口与组合根 —— `usecases/panel/ports.py` + `adapters/overlay_ports.py`，这里注入。

`hot_reload` / `launcher` / `panel_model` 三个**模块属性**保留下来：测试按
`overlay_api.hot_reload.send_f10` 打桩、其它调用方按旧名取用，删掉会变成 AttributeError。
"""
from __future__ import annotations

from typing import Any

from . import hot_reload  # noqa: F401  —— 打桩点：overlay_api.hot_reload.send_f10
from . import launcher  # noqa: F401  —— 旧模块属性（日志）
from . import panel_model  # noqa: F401  —— 旧模块属性（数据层）
from .adapters.overlay_ports import build_panel_ports as _build_panel_ports
from .usecases.panel import api as _uc_api
from .usecases.panel import reload as _reload

#: **只用于合并连点**的窗口，不是"每次点击都要等的延迟"（说明见 usecases/panel/reload.py）。
RELOAD_DEBOUNCE_SECONDS = _reload.RELOAD_DEBOUNCE_SECONDS
ReloadScheduler = _reload.ReloadScheduler


class OverlayApi(_uc_api.OverlayApi):
    """门面注入版 js_api：**组合根**在这里给面板用例装端口。"""

    def __init__(self, api: Any, *, ports: Any = None, **kwargs: Any) -> None:
        super().__init__(
            api, ports=ports if ports is not None else _build_panel_ports(api=api), **kwargs,
        )


__all__ = ["RELOAD_DEBOUNCE_SECONDS", "OverlayApi", "ReloadScheduler", "hot_reload",
           "launcher", "panel_model"]
