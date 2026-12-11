# SPDX-License-Identifier: AGPL-3.0-only
"""激活与中转的**接口层**：怎么动手（目录复制与删除 / 原子写 / 探针 / ini 原语）。

    usecases/activation/        顺序与判断（要不要清、清哪些、复制谁、跳不跳）
            ↓ 只依赖
    usecases/activation/ports.py   端口（Protocol）
            ↑ 实现
    staging/                    本包：真实现
    adapters/activation_ports.py   薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `activation`：
接口层反向依赖用例层 = 分层被踩穿。
"""
