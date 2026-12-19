# SPDX-License-Identifier: AGPL-3.0-only
"""用例层的异常类型（领域自己的"中止"信号）。

为什么住在这里：编排要能在这些条件下中止启动（缺内置组件、完整性检查不过…），
而异常类型属于"领域说得出的话"，不该让领域 import 接口层的模块。接口层与门面
（`launch/errors.py`、`launcher.LaunchError`）从本模块重导出同一个类。
"""
from __future__ import annotations


class LaunchError(RuntimeError):
    """启动无法继续（要中止并告诉用户原因）。"""

    def __init__(self, message: str = "", *, code: str = "") -> None:
        super().__init__(message)
        self.code = code
