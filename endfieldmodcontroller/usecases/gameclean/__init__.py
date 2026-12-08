# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录净化的用例层：编排（顺序唯一）+ 判定（纯判断），只经端口与外部打交道。

不 import `gameclean/`（除纯数据的 `gameclean.constants`）、不 import `adapters/`，
也不碰 `os / subprocess / winreg / urllib`（`tests/architecture/test_arch_layering.py`
与 `tests/architecture/test_gameclean_module_layout.py` 钉住）。
"""
