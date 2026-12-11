# SPDX-License-Identifier: AGPL-3.0-only
"""原版基线的**接口层**：怎么动手（常量 / 文件与清单 / 官方接口 / 检测 / 随包快照）。

    usecases/baseline/          顺序与判断（基线是什么、现在对不对、官方怎么说、怎么补）
            ↓ 只依赖
    usecases/baseline/ports.py  端口（Protocol）
            ↑ 实现
    baseline/                   本包：真实现
    adapters/baseline_ports.py  薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `game_original`：
接口层反向依赖用例层 = 分层被踩穿。
"""
