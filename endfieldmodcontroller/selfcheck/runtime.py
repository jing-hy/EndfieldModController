# SPDX-License-Identifier: AGPL-3.0-only
r"""运行库版本原语（接口层）：**读本机系统目录里的 VC++ 运行库版本、按数字比较版本**。

为什么在接口层：读版本要碰 `System32` 与 `version.dll`（`componentupdate/pe.py` 是既有的
那份实现），而"够不够、要不要报"是判断，留在 `usecases/selfcheck/`。

⚠️ 读的是 `<SystemRoot>\System32\<dll>` 的**文件版本资源**（不是注册表键）：
运行库的 `Files\` 目录里同一份文件有 SxS 副本，按文件读才是"进程实际加载的那一份"。
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from .constants import VC_RUNTIME_DLLS


def version_tuple(text: str) -> tuple[int, ...]:
    """`"14.42.34438.0"` → `(14, 42, 34438, 0)`（按**数字**逐段，别按字符串比）。"""
    parts = re.findall(r"\d+", str(text or ""))
    return tuple(int(x) for x in parts[:4]) if parts else ()


def vc_runtime_versions() -> dict[str, dict[str, Any]]:
    """System32 里三个 VC 运行库的 `{名字: {path, version, missing}}`。"""
    from ..componentupdate import pe as _pe  # 复用现成的版本读取（ctypes + version.dll），不另写一份

    root = Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32"
    out: dict[str, dict[str, Any]] = {}
    for name in VC_RUNTIME_DLLS:
        path = root / name
        if path.is_file():
            try:
                version = _pe.file_version(path) or ""
            except Exception:  # noqa: BLE001
                version = ""
            out[name] = {"path": str(path), "version": version, "missing": False}
        else:
            out[name] = {"path": str(path), "version": "", "missing": True}
    return out


def now_stamp() -> str:
    r"""本地时间戳（`YYYYmmdd-HHMMSS`），给"备份文件名里带时间"的那些动作使用。"""
    import time

    return time.strftime("%Y%m%d-%H%M%S")
