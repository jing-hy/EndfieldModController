# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃取证的用例层：编排（顺序唯一）+ 判定（纯判断），只经端口与外部打交道。

不 import crash/（除纯数据的 crash.constants）、不 import adapters/，
也不碰 os / subprocess / winreg / urllib（tests/test_arch_layering.py 钉住）。
"""
