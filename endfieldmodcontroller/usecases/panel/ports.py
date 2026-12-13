# SPDX-License-Identifier: AGPL-3.0-only
"""面板动作子域的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/panel/apply.py      （点一下该落到第几档、写入哪几个键）
            ↓ 只依赖
    usecases/panel/ports.py      （本文件：Protocol）
            ↑ 实现
    adapters/overlay_ports.py    （薄转发到 core / hot_reload / launcher，零判断）

⚠️ 本文件不 import `adapters/`、不 import 门面：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]


class Storage(Protocol):
    """动作清单与 `d3dx_user.ini` 的读写（**只动手**，怎么解析全在用例层）。"""

    def read_text(self, path: Any) -> str: ...

    def write_user_var(self, path: Any, key: str, value: str) -> None: ...

    def is_file(self, path: Any) -> bool: ...

    def signature(self, path: Any) -> tuple[int, int]:
        """文件的 **(修改时间纳秒, 大小)**；读不到返回 `(0, 0)`（不抛）。

        面板用它判"动作清单被重新生成过"（游戏跑着时热重载/生成控制器会重写它）。
        """
        ...


class Reload(Protocol):
    """让游戏重新读一遍 ini（3DMigoto 的 F10 / config_reload）。"""

    def send_f10(self, config: Any, log: Logger = None) -> dict[str, Any]: ...

    def alt_down(self) -> bool:
        """Alt 此刻是不是按着（按着时发出去的键会被吞，重载要等它松手）。"""
        ...

    def send_controller_keys(self, config: Any, wire_id: int,
                             log: Logger = None) -> dict[str, Any]:
        """按控制器协议发出一个动作号（F13+n 逐位 + F24）。

        外部面板切档的**主通道**：只写 `d3dx_user.ini` + F10 时，Mod 里由命令列表
        算出来的状态不会重算（变量改了、模型不变）。按键才会跑 `controller.ini` 的
        提交处理与注入在 Mod 里的 `MC_Panel<动作号>`。
        """
        ...


class Logs(Protocol):
    """往运行日志里写一行。"""

    def write(self, config: Any, message: str) -> None: ...


class Games(Protocol):
    """游戏现在在不在跑（要不要排队重载看它）。"""

    def state(self) -> dict[str, Any]: ...


class Ports(Protocol):
    """组合根注入给面板用例的一整组端口。"""

    storage: Storage
    reload: Reload
    logs: Logs
    games: Games
