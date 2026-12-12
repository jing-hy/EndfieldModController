# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇（SecondaryMotion）的**用例层**：要不要做、先等谁、按什么顺序做。

    usecases/sbm/{ports,models,status,version,deploy,data,inject,remove,manager,pack}.py
            ↓ 只依赖
    usecases/sbm/ports.py    （本目录：Protocol 与端口容器）
            ↑ 实现
    adapters/sbm_ports.py    （薄转发到 sbm/ 接口层，零判断）

⚠️ 本包不 import `os` / `subprocess` / `winreg` / `urllib`，也不 import `adapters/`。
"""

__all__: list[str] = []
