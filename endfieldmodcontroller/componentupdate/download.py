# SPDX-License-Identifier: AGPL-3.0-only
"""下载与下载缓存（接口层：怎么动手）。

**只搬家不改实现**：`download_file` / `_cache_dir` / `_cache_target` 三份代码
逐字来自拆包前的 `updates.py`，语义一个字都没动（2026-12-12 卡 #42）。
主控合并后统一收敛，本卡不碰实现。

走 `fastnet`：慢/抖时临时并发、直连不通时临时换镜像线路。失败仍然抛
`urllib.error.URLError`，保持既有调用方的 `except` 兼容。
"""
from __future__ import annotations

import urllib.error
from pathlib import Path
from typing import Callable


def download_file(
    url: str,
    dest: Path,
    log: Callable[[str], None] | None = None,
    timeout: int = 300,
    *,
    expected_sha256: str = "",
) -> Path:
    """下载一个文件（走 fastnet：慢/抖时临时并发、直连不通时临时换镜像线路）。

    失败仍然抛 urllib.error.URLError，保持既有调用方的 except 兼容。
    """
    from .. import fastnet

    # 命中缓存就跳过：同一 URL 下过一次就不再重下（用户网慢，重复下几百 MB 很痛）
    target, meta = _cache_target(dest)
    if target is not None and meta is not None and target.is_file() and meta.is_file():
        try:
            if meta.read_text(encoding="utf-8").strip() == url and target.stat().st_size > 0:
                if log:
                    log(f"命中下载缓存，跳过下载：{target.name}"
                        f"（{target.stat().st_size / 1048576:.1f} MB）")
                return target
        except OSError:
            pass

    final = target if target is not None else dest
    final.parent.mkdir(parents=True, exist_ok=True)
    report = fastnet.download(
        url, final, log=log, timeout=min(timeout, 60), expected_sha256=expected_sha256,
    )
    if not report.ok:
        raise urllib.error.URLError(report.message)
    if meta is not None:
        try:
            meta.write_text(url, encoding="utf-8")
        except OSError:
            pass
    return final


def _cache_dir() -> Path:
    """组件安装包的下载缓存目录（`<runtime>/_downloads`）。

    ⚠️ 实现收敛到 `fsutil.downloads_cache_dir()`（2026-10-04）：原先与
    `dependencies._cache_dir` 逐字节相同。
    """
    from .. import fsutil

    return fsutil.downloads_cache_dir()


def _cache_target(dest: Path) -> tuple[Path | None, Path | None]:
    """把「临时下载目标」换成稳定缓存路径。

    返回 (目标文件, 记录来源 URL 的元数据文件)。**只有 URL 与上次完全一致才复用** ——
    这样"文件名不带版本"的包（如 `iMMERSE-main.zip`）在版本变化时 URL 也变了，
    会正常重新下载，不会误用旧包。
    """
    if not dest.name:
        return None, None
    target = _cache_dir() / dest.name
    return target, target.with_name(target.name + ".url")
