# SPDX-License-Identifier: AGPL-3.0-only
"""组件更新与修复备份的**接口层**：怎么动手（PE 版本 / 下载 / 安装器解包 / 上游通道 / 文件与本地版本）。

    usecases/componentupdate/      顺序与判断（汇总什么口径、检查哪几段、按什么顺序更新、一键更新的四态）
            ↓ 只依赖
    usecases/componentupdate/ports.py   端口（Protocol）
            ↑ 实现
    componentupdate/               本包：真实现
    adapters/componentupdate_ports.py   薄转发到本包，零判断
    updates.py                     门面：re-export + 组合根注入（≤200 行）

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `updates`：
接口层反向依赖用例层 = 分层被踩穿。
"""
from __future__ import annotations
