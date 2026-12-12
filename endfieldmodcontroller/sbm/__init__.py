# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇（SecondaryMotion / sbm）的**接口层**：怎么动手（载荷 / 文件 / 布局 / 状态 / 注入 / 压缩包 / 进程）。

    usecases/sbm/      顺序与判断（要不要装、先等谁、按什么顺序注入）
            ↓ 只依赖
    usecases/sbm/ports.py     端口（Protocol）
            ↑ 实现
    sbm/               本包：真实现
    adapters/sbm_ports.py     薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `secondary_motion`：
接口层反向依赖用例层 = 分层被踩穿。
"""

__all__: list[str] = []
