# SPDX-License-Identifier: AGPL-3.0-only
"""用例层（领域）：组件更新与修复备份的"要不要做、做什么、按什么顺序"。

    门面 updates.py（组合根注入）
            ↓
    本包：models（四态）· versions（汇总口径）· check（每题一段）· install（执行）· batch（一键更新）
            ↓ 只依赖
    ports.py（Protocol）
"""
