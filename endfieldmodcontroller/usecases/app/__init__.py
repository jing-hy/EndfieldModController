# SPDX-License-Identifier: AGPL-3.0-only
"""外壳与入口的**领域层**：只回答"启动按什么顺序、锁算不算被占、退出先停什么"。

    usecases/app/      本包（顺序 + 判断，不碰 OS）
            ↓ 只依赖
    usecases/app/ports.py   端口（Protocol）
            ↑ 实现
    shell/                  真实现（os / ctypes / subprocess / webview 只在那里）
    adapters/app_ports.py   薄转发，零判断

⚠️ 本包不 import os / subprocess / winreg / urllib / ctypes / webview，也不 import
   `adapters/`、`api/`、门面 `app`：分层被踩穿就是"启动顺序重新散回各处"。
"""
