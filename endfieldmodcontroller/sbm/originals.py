# SPDX-License-Identifier: AGPL-3.0-only
"""系统模块原版取回：本地不留任何官方副本，需要还原时按官方 CDN 取回。

实现在既有 `game_original.download_official_file`（它懂官方 CDN 与校验），
这里只做转一手 —— 用例层拿到的是端口，不认识网络。
"""
from __future__ import annotations

from typing import Any, Callable


def download_official(config: Any, name: str,
                      log: Callable[[str], None] | None = None) -> dict[str, Any]:
    try:
        from .. import game_original

        return game_original.download_official_file(config, name, log=log)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": str(exc)}


__all__ = ["download_official"]
