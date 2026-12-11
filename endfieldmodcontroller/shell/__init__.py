# SPDX-License-Identifier: AGPL-3.0-only
"""外壳的**接口层**：只回答"怎么动手"—— 路径 / 单实例锁 / 临时目录 / 窗口 / 桌面搬迁。

    usecases/app/          顺序与判断（启动先做什么、锁算不算被占、退出先停什么）
            ↓ 只依赖
    usecases/app/ports.py  端口（Protocol）
            ↑ 实现
    shell/                 本包：os / ctypes / subprocess / webview 只出现在这里
    adapters/app_ports.py  薄转发到本包与门面，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `app`：
接口层反向依赖用例层 = 分层被踩穿（`tests/architecture/test_app_module_layout.py` 钉着）。
"""
