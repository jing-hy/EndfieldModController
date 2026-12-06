# SPDX-License-Identifier: AGPL-3.0-only
"""启动链路的异常类型（重导出）。

类型定义在 `usecases/errors.py`：编排是抛"启动中止"的那一层，异常类型属于用例层；
这里重导出同一个类，保持 `launcher.LaunchError` / `launch.errors.LaunchError` 的老路径可用。
"""
from __future__ import annotations

from ..usecases.errors import LaunchError  # noqa: F401
