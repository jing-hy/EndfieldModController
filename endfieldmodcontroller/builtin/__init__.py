# SPDX-License-Identifier: AGPL-3.0-only
"""内置组件（XXMI / XXMI-Libs / EFMI / Poser / Streamline）的**接口层**：
怎么动手（文件与 marker / 压缩包 / 上游查询 / 离线包 / 进程探测 / 目标根推导 / 日志）。

    usecases/builtin/        顺序与判断（要不要装、装哪个、按什么顺序装、装完报什么）
            ↓ 只依赖
    usecases/builtin/ports.py     端口（Protocol）
            ↑ 实现
    builtin/                 本包：真实现
    adapters/builtin_ports.py     薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `runtime_deps`：
接口层反向依赖用例层 = 分层被踩穿。
"""

