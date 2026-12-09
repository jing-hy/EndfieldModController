# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 组件的**接口层**：怎么动手（文件 / 压缩包 / 上游查询 / 取源 / 运行库落位）。

    usecases/dlss5/      顺序与判断（要不要装、装哪个、按什么顺序装）
            ↓ 只依赖
    usecases/dlss5/ports.py   端口（Protocol）
            ↑ 实现
    dlss5/               本包：真实现
    adapters/dlss5_ports.py   薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `dlss5_fetcher`：
接口层反向依赖用例层 = 分层被踩穿。
"""
