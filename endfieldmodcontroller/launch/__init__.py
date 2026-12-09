# SPDX-License-Identifier: AGPL-3.0-only
"""一键启动（launch）子包：一个文件一个模块，依赖方向 entry → feature → primitive。

跨模块调用一律走 `_<模块>.<名字>` 属性访问，这样单测 monkeypatch 某个模块的函数能生效。
"""
