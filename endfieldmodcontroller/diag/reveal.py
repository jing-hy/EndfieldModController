# SPDX-License-Identifier: AGPL-3.0-only
"""打开方式（接口层）：资源管理器定位 / 进入目录 / 兜底打开，以及老前端的路径截断。"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

_OPEN_PATH_TAIL = re.compile(r"\s+(?:info|sha256|mtime|bytes)\s*=")


def normalize_open_target(target: str) -> str:
    r"""把「路径 + 日志字段尾巴」截成纯路径。

    2026-11-28 用户现场：弹窗里的一整行被当成路径传进来 ——
    `D:\…\runtime\launch.log info=365719 bytes mtime=2026-11-28T22:00:18 sha256=57c0…`
    于是 `Path(...).exists()` 必然为假，用户看到「文件明明在、却说路径不存在」。
    老前端（未升级的产物）仍会这么传，所以后端也收一道：只在遇到**已知日志字段名 + =**
    时截断，正常路径里不会出现 ` info=` 这种东西。
    """
    text = str(target or "")
    match = _OPEN_PATH_TAIL.search(text)
    return (text[: match.start()] if match else text).strip()


def creation_flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0)


def reveal_target(target: Path, creationflags: int) -> tuple[bool, str]:
    """在资源管理器里**定位**一个文件 / **进入**一个目录。返回 `(成功, 说明)`。

    ⚠️⚠️ **这里踩过一个真实反馈**（2026-11-16）：「打开文件夹不会跳转到指定文件，
    大部分情况会跳转」，截图里资源管理器停在「文档」。原因全在这几行里：
    ① 旧写法是 `Popen(["explorer", "/select,", str(target)])` —— `/select,` 与路径被拆成
       两个参数。explorer 对"分开的参数"解析不稳定：路径带空格 / 含逗号 / 窗口已存在时，
       它会**忽略定位参数、退回默认的「文档」或「快速访问」**，用户看到的就是"没跳过去"。
       正确写法是**一个参数**：`explorer "/select,<路径>"`。
    ② 目录也走 `/select,` ⇒ 那是"打开父目录并高亮它"，不是**进入**它。用户点
       「打开文件夹」的本意是进去看内容，结果停在上一级 = 又一个"没跳转"。
    ③ 路径里含逗号时 `/select,` 会被提前切断（后面全丢掉）⇒ 只能退回打开父目录
       并在说明里讲清楚，别静默失败。
    """
    text = str(target)
    if target.is_dir():
        os.startfile(text)  # type: ignore[attr-defined]  # 进入这个目录
        return True, ""
    if "," in text:
        os.startfile(str(target.parent))  # type: ignore[attr-defined]
        return True, "这个路径里有逗号，资源管理器没法直接选中它，已打开它所在的文件夹"
    if not sys.platform.startswith("win"):
        return False, f"当前平台不支持资源管理器定位：{text}"
    subprocess.Popen(["explorer", f"/select,{text}"],
                     creationflags=creationflags)  # noqa: S603,S607
    return True, ""
