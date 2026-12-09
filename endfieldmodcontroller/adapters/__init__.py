# SPDX-License-Identifier: AGPL-3.0-only
"""接口层（适配器）：实现用例层声明的端口，只负责"怎么动手"。

⚠️ 本包**不 import `usecases/`**（红线：接口不反向依赖用例）。Python 的 Protocol 是
结构化的 —— 只要方法齐备就算实现，不需要显式继承，因此这里可以完全不认识那些 Protocol。
"""
