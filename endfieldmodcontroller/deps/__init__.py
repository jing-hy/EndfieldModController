# SPDX-License-Identifier: AGPL-3.0-only
"""依赖清单与下载的**接口层**：怎么动手（清单 JSON、HTTP、下载缓存、解压器、解包、落位、上游挑文件）。

    usecases/deps/        顺序与判断（要不要更新、是否已最新、装到哪、批量重试、报告）
            ↓ 只依赖
    usecases/deps/ports.py     端口（Protocol）
            ↑ 实现
    deps/                 本包：真实现
    adapters/deps_ports.py     薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `dependencies`：
接口层反向依赖用例层 = 分层被踩穿。
"""
