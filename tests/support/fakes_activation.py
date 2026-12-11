# SPDX-License-Identifier: AGPL-3.0-only
"""激活与中转的假端口（fake_activation_ports）—— 让领域层的测试不碰真实磁盘。

为什么单独一个文件（而不是往 support/fakes.py 里加）：那个文件是多条 lane 共用的
**唯一生成器**，改它等于改所有域的测试。这里只登记本域的工厂函数与端口清单，
通用机器（按 Protocol 造桩、记调用、按注解给默认值）仍然只有 support/fakes.py 一份。

用法：

    from support.fakes_activation import fake_activation_ports
    from endfieldmodcontroller.usecases.activation import cleanup as uc_cleanup

    ports = fake_activation_ports(safety={"is_library_safe": lambda lib, tgt: True})
    uc_cleanup.cleanup_staging(ports, staging_root, library_root)

* 覆盖用关键字传：键是**端口属性名**，值是 {方法名: 实现}；
* 桩都记调用（ports.calls），断言"叫了什么"比断言"真实现被 monkeypatch"更稳。
"""
from __future__ import annotations

from typing import Any, Callable

from endfieldmodcontroller.usecases.activation import ports as activation_ports
from support.fakes import _Recorder, _make_ports


def fake_activation_ports(**overrides_by_group: dict[str, Callable[..., Any]]) -> Any:
    """激活域的一整组假端口（8 个端口，见 usecases/activation/ports.py）。

    用法：fake_activation_ports(safety={"library_conflict": lambda lib, tgt: "重叠"})
    —— "库与 staging 重叠就必须一个文件都不动""两份指纹都对上才跳过"这类判据可以直接测，
    既不必真准备一个 Mod 库，也不会删到本机文件。
    """
    return _make_ports(activation_ports.Ports, "Activation", _Recorder(), **overrides_by_group)


__all__ = ["fake_activation_ports"]
