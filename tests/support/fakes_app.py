# SPDX-License-Identifier: AGPL-3.0-only
"""外壳/入口域的假端口（**本域专属**，与 `support/fakes.py` 互不影响）。

为什么不并进 `fakes.py`：那个文件是所有域共用的，卡 #38 与其它 lane 并行改同一棵树，
往里加东西必冲突。本文件只服务 `usecases/app/`：

    from support.fakes_app import fake_app_ports
    from endfieldmodcontroller.usecases.app import startup

    ports = fake_app_ports(desktop={"relocate_if_needed": lambda: None})
    startup.run(ports, [])

* 桩的默认返回值按注解推导（`list` → `[]`、`dict` → `{}`、`bool` → `False`…）；
* 覆盖用关键字传：键是**端口属性名**，值是 {方法名: 实现}；
* 每个桩都记调用，**并且保留全局顺序**（`ports.order`）—— 启动/退出顺序是本域的核心契约，
  只在"谁先谁后"上断言，比逐条比对整串调用稳。
"""
from __future__ import annotations

import typing
from typing import Any, Callable

from endfieldmodcontroller.usecases.app import ports as app_ports


def _default_for(annotation: Any) -> Any:
    """按返回注解给一个"形状正确"的默认值。"""
    origin = typing.get_origin(annotation)
    if origin is list:
        return []
    if origin is dict:
        return {}
    if origin is set:
        return set()
    if origin is tuple:
        return ()
    if annotation is bool:
        return False
    if annotation in (int, float):
        return 0
    if annotation is str:
        return ""
    return None


def _protocol_methods(protocol: type) -> dict[str, Any]:
    """协议里的公开方法 → 返回注解（`from __future__ import annotations` 所以要解析字符串）。"""
    found: dict[str, Any] = {}
    for name, value in vars(protocol).items():
        if name.startswith("_") or not callable(value):
            continue
        try:
            found[name] = typing.get_type_hints(value).get("return")
        except Exception:  # noqa: BLE001 —— 解析不了就当没有注解
            found[name] = None
    return found


class _Recorder:
    """记调用：`calls[(端口, 方法)]` 看"叫了什么"，`order` 看"谁先谁后"。"""

    def __init__(self) -> None:
        self.calls: dict[tuple[str, str], list[tuple[tuple, dict]]] = {}
        self.order: list[str] = []

    def note(self, group: str, method: str, args: tuple, kwargs: dict) -> None:
        self.calls.setdefault((group, method), []).append((args, kwargs))
        self.order.append(f"{group}.{method}")

    def index(self, label: str) -> int:
        """某个"端口.方法"第一次被调用的位置（没调用过就报错，免得断言静默通过）。"""
        return self.order.index(label)

    def called(self, label: str) -> bool:
        return label in self.order


def _make_port(protocol: type, overrides: dict[str, Callable[..., Any]], group: str,
               recorder: _Recorder) -> Any:
    methods = _protocol_methods(protocol)
    unknown = set(overrides) - set(methods)
    if unknown:
        raise AssertionError(f"{protocol.__name__} 没有这些方法：{sorted(unknown)}")
    attributes: dict[str, Any] = {}
    for name, annotation in methods.items():
        override = overrides.get(name)

        def stub(*args: Any, __name=name, __override=override, __default=_default_for(annotation),
                 **kwargs: Any) -> Any:
            recorder.note(group, __name, args, kwargs)
            if __override is not None:
                return __override(*args, **kwargs)
            return __default

        attributes[name] = staticmethod(stub)   # 不绑定 self：端口方法已经没有 self
    return type("Fake" + protocol.__name__, (), attributes)()


def fake_app_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """外壳/入口的一整组假端口（14 个端口，见 `usecases/app/ports.py`）。

    用法：`fake_app_ports(desktop={"relocate_if_needed": lambda: None})`
    —— "切换顺序 / 是否接管锁 / 关窗先停谁"这些判断可以直接测，不必真开窗口、真删目录。
    """
    hints = typing.get_type_hints(app_ports.Ports)
    unknown = set(overrides_by_group) - set(hints)
    if unknown:
        raise AssertionError(f"Ports 没有这些端口：{sorted(unknown)}")
    recorder = _Recorder()
    attributes = {prop: _make_port(protocol, overrides_by_group.get(prop, {}), prop, recorder)
                  for prop, protocol in hints.items()}
    ports = type("FakeAppPorts", (), attributes)()
    ports.calls = recorder.calls
    ports.order = recorder.order
    ports.recorder = recorder
    return ports


__all__ = ["fake_app_ports"]
