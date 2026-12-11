# SPDX-License-Identifier: AGPL-3.0-only
"""VC++ 运行库（系统组件）的**动手侧**：本机已装版本、版本摘要、官方下载地址。

⚠️ 这三个都经 `initialize` 门面取用，而且必须**在函数内**导入 ——
`initialize` 的依赖链会回到本域门面（`initialize → adapters.selfcheck_ports →
launcher → integrity → runtime_deps`），模块级导入就是循环导入。
原 `runtime_deps._vc_runtime_state` 里的注释写的就是这条：

    延迟导入：避免 initialize ↔ runtime_deps 互相引

同时这也保住了测试的打桩点：`tests/components/test_vc_runtime.py` 打的是
`initialize._vc_runtime_versions`，函数内取模块属性读到的就是桩。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def versions() -> dict[str, Any]:
    """本机已装的各个 VC++ 运行库版本（缺不缺由调用方判断）。"""
    from .. import initialize  # 延迟导入：避免 initialize ↔ runtime_deps 互相引

    return initialize._vc_runtime_versions()


def summary(found: dict[str, Any]) -> str:
    """把 `versions()` 的结果压成一行给人看的版本摘要。"""
    from .. import initialize

    return initialize.vc_runtime_summary(found)


def url() -> str:
    """微软官方安装器地址（依赖页"去装"那个按钮用）。"""
    from .. import initialize

    return initialize.VC_RUNTIME_URL


def system32_dir() -> Path:
    """系统目录 `System32`（VC++ 运行库装在这里；依赖页那一行要显示它）。"""
    return Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32"
