# SPDX-License-Identifier: AGPL-3.0-only
"""下载目录与续传产物的清理入口。

* 落地目录 = `<数据根>/runtime/downloads/`（**临时文件夹**，不直接写 Mod 库）；
* 清理一律问 `fastnet.discard_partial`（唯一真源，别在这儿再抄一份文件名清单）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable


def downloads_dir(config: Any) -> Path:
    """下载落地目录（临时文件夹）：`<数据根>/runtime/downloads`。"""
    return Path(config.runtime_path) / "downloads"


def discard_partial(target: Any, *, log: Callable[[str], None] | None = None) -> list[str]:
    """清掉某个目标的**全部**续传产物（工作文件 + sidecar + 可能已落位的一半）。

    ⚠️ 2026-10-04 审计发现**数据损坏**级坑：只删工作文件时，sidecar 里记着"这些块已下好"
    ⇒ 下次重试**跳过它们**，而工作文件是新建的空文件 ⇒ 空洞文件报成功、坏包静默进库
    （rar/7z 只查文件头）。所以清单一律问 fastnet，不在别处再抄一份。
    代价：清掉后下次从头下 —— 用户要的是"别留垃圾"。
    """
    from .. import fastnet

    removed: list[str] = []
    for path in fastnet.discard_partial(Path(target)):
        removed.append(path.name)
        if log:
            log(f"已清理失败的半成品：{path.name}")
    return removed
