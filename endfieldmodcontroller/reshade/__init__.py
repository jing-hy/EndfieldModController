# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade 部署与探测的**接口层**：怎么动手（文件 / 布局 / 下载 / 常量）。

    usecases/reshade/          顺序与判断（能不能用、装哪个、怎么还回去）
            ↓ 只依赖
    usecases/reshade/ports.py  端口（Protocol）
            ↑ 实现
    reshade/                   本包：真实现
    adapters/reshade_ports.py  薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `reshade_integration`：
接口层反向依赖用例层 = 分层被踩穿。

`download` 是"从官方安装器里取出 ReShade64.dll"那份原语（原 `reshade.py`）：
它和其余接口层模块一样只是"怎么动手"，判断"要不要下载"在用例层与调用方。
"""
from __future__ import annotations

from .download import (  # noqa: F401 —— 兼容旧入口 `from endfieldmodcontroller import reshade`
    DEFAULT_VERSION,
    USER_AGENT,
    ReShadeError,
    _RUNTIME_MEMBERS,
    _download_setup,
    _find_7z,
    _read_setup_members,
    download_reshade,
    setup_url,
)

__all__ = [
    "DEFAULT_VERSION", "ReShadeError", "USER_AGENT", "_RUNTIME_MEMBERS",
    "_download_setup", "_find_7z", "_read_setup_members", "download_reshade",
    "setup_url",
]
