# SPDX-License-Identifier: AGPL-3.0-only
"""落盘下载：把参数原样递给下载引擎（**不在这里实现下载**）。

`dependencies._http_get` → `fastnet.download` 那条链里已经有分块并发、镜像线路、
断点续传与 sha256 校验 —— 这里只负责"照传"：档位、取消判据、卡死阈值一律不改写。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ..messages import msg
from .constants import MOD_DOWNLOAD_DEAD_MBPS, Stopped


def transfer(url: str, target: Any, *, progress: Callable[[int, int], None] | None = None,
             timeout: int = 600, log: Callable[[str], None] | None = None,
             policy: str = "", dead_mbps: float = MOD_DOWNLOAD_DEAD_MBPS,
             cancel: Callable[[], bool] | None = None) -> None:
    """把 `url` 落到 `target`；**用户叫停抛 `Stopped`**（其余失败原样抛 `OSError`）。

    ⚠️ **档位必须原样透传**（2026-12-03 修）：`policy="always"` 在
    `fastnet._parallel_gate` 里是**直接放行**（跳过香蕉网的禁分块门禁），32 路 Range
    拿回 0 字节 ⇒ 181 MB 的包一个字节都没下到。选档位是用例层的事，这里只照传。
    """
    from .. import dependencies, fastnet

    try:
        dependencies._http_get(
            url, Path(target), timeout=timeout, chunk_callback=progress, log=log,
            policy=policy, dead_mbps=dead_mbps, cancel=cancel)
    except fastnet.Cancelled as exc:
        raise Stopped(str(exc) or msg("download.cancelled_pause")) from exc


def policy() -> str:
    """用户「下载加速」档位（never / auto / always）；取不到就按 auto。"""
    from .. import fastnet

    try:
        return fastnet.get_policy()
    except Exception:  # noqa: BLE001 —— 读设置失败不该让下载整体失败
        return "auto"
