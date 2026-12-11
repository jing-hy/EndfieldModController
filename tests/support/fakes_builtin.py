# SPDX-License-Identifier: AGPL-3.0-only
"""内置组件域（`usecases/builtin/`）的假端口集。

为什么不并到 `support/fakes.py`：那个文件被多个 lane 同时改，
本域一份单独放，构造逻辑复用它的 `_make_ports`（同一套"按注解给默认值 + 记调用"）。

用法：
    from support.fakes_builtin import fake_builtin_ports
    from endfieldmodcontroller.usecases.builtin import catalog as uc_catalog

    ports = fake_builtin_ports(files={"is_file": lambda path: True})
    root, external = uc_catalog.xxmi_target_root(ports, config)
"""
from __future__ import annotations

from typing import Any, Callable

from endfieldmodcontroller.usecases.builtin import ports as builtin_ports
from support.fakes import _Recorder, _make_ports


def fake_builtin_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """内置组件的一整组假端口（11 个端口，见 `usecases/builtin/ports.py`）。

    覆盖用关键字传：键是端口属性名，值是 {方法名: 实现}。
        `fake_builtin_ports(files={"is_file": lambda p: False})`
    """
    return _make_ports(builtin_ports.Ports, "Builtin", _Recorder(), **overrides_by_group)


__all__ = ["fake_builtin_ports"]
