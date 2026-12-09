# SPDX-License-Identifier: AGPL-3.0-only
"""用例层（领域）：只回答"这次要不要做、做什么、按什么顺序"，不做 IO。

依赖方向（整洁架构）：组合根 → 用例 → 端口（本层声明）→ 接口层实现。
所以本包**不 import** `os / subprocess / winreg / urllib`，也**不 import** `adapters/` 与 `launch/`
（`tests/test_arch_layering.py` 用 AST 钉着）。
"""
