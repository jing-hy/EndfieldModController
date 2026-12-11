# SPDX-License-Identifier: AGPL-3.0-only
"""原版基线的**领域层**：基线是什么、现在对不对、官方怎么说、怎么补（判断与顺序）。

    usecases/baseline/   （本包：路径 / 锚点 / 采集 / 官方 / 状态 / 修复 / 候选）
            ↓ 只依赖
    usecases/baseline/ports.py  端口（Protocol，本包声明）
            ↑ 实现
    adapter = adapters/baseline_ports.py（薄转发到 baseline/*，零判断）

⚠️ 本包不 import `os` / `subprocess` / `winreg` / `urllib` / `ctypes` / `webview`，也没有裸 `open()`：
凡是"摸系统"的事都走端口。
"""
