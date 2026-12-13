# SPDX-License-Identifier: AGPL-3.0-only
"""会话端口的实现：把 `usecases/session/ports.py` 的每个方法**薄转发**到既有门面。

设计约束（改这个文件前先读）：

* **零判断**：这里只做转发与形状适配（AST 测试禁止出现 if/for/while/BoolOp）；
  "什么时候失效 / 什么阶段 / 什么顺序"一律在 `usecases/session/`；
* **转发用模块属性**（`launcher._append_log`），不用 `from ... import _append_log` ——
  测试按 `launcher._append_log` 打桩时才能生效；
* **持有 owner 引用**：`log` 需要 `config`，`State` 就是 owner 自己的实例属性。
  组合根（`api/__init__.py`）在实例建好后调一次 `build_session_ports(self)`。
"""
from __future__ import annotations

import time
from typing import Any

from .. import diagnostics, launcher


class SessionPorts:
    """三个端口的容器：只是注入载体，不含任何判断。"""

    __slots__ = ("observe", "state", "clock")

    def __init__(self, owner: Any) -> None:
        self.observe = ObserveAdapter(owner)
        self.state = StateAdapter(owner)
        self.clock = ClockAdapter()


def build_session_ports(owner: Any) -> SessionPorts:
    """组合根用：按"哪个 api 实例"造一组端口（无 IO、无副作用）。"""
    return SessionPorts(owner)


class ObserveAdapter:
    """事件推送与日志。"""

    def __init__(self, owner: Any) -> None:
        self._owner = owner

    def log(self, message: str, *, level: str = "INFO") -> None:
        return launcher._append_log(self._owner.config, message, level=level)

    def event(self, message: str, *, category: str = "ui") -> None:
        return diagnostics.log_event(self._owner.config, message, category=category)


class StateAdapter:
    """界面状态存储：api 实例上 `_<key>` 属性的读写（键见 ports.STATE_KEYS）。"""

    def __init__(self, owner: Any) -> None:
        self._owner = owner

    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self._owner, "_" + key, default)

    def set(self, key: str, value: Any) -> None:
        return setattr(self._owner, "_" + key, value)

    def pop(self, key: str, default: Any = None) -> Any:
        return vars(self._owner).pop("_" + key, default)


class ClockAdapter:
    """时间。"""

    def monotonic(self) -> float:
        return time.monotonic()

    def perf_counter(self) -> float:
        return time.perf_counter()

    def stamp(self, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
        return time.strftime(fmt)
