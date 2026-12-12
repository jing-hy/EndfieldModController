# SPDX-License-Identifier: AGPL-3.0-only
"""香蕉网（GameBanana）的**取数原语**：只把接口的原始正文拿回来，解析全在用例层。

为什么走 **apiv11 而不是抓网页**：那个页面是前端渲染的，HTML 里没有直接的下载地址；
而 `apiv11/Mod/<id>/ProfilePage` 一次就给全 —— 真实文件名、每个文件的下载直链、
封面图、所属游戏（可以顺手校验"这是不是终末地的 Mod"）、作者、版本、点赞数。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from . import http as _http
from .constants import EXTRA_TIMEOUT, GAMEBANANA_API, GAMEBANANA_UPDATES_API


def profile_payload(mod_id: int, *, timeout: int = EXTRA_TIMEOUT,
                    cancel: Callable[[], bool] | None = None) -> Any:
    """取 `ProfilePage` 原始对象；用户叫停返回 `None`（那不是"访问不上"）。"""
    return _http.fetch_json(GAMEBANANA_API.format(mod_id=int(mod_id)),
                            timeout=timeout, cancel=cancel)


def updates_payload(mod_id: int, *, timeout: int = EXTRA_TIMEOUT,
                    cancel: Callable[[], bool] | None = None) -> Any:
    """取 `Updates` 原始对象；用户叫停返回 `None`。"""
    return _http.fetch_json(GAMEBANANA_UPDATES_API.format(mod_id=int(mod_id)),
                            timeout=timeout, cancel=cancel)


def download_cover(url: str, dest_dir: Any, *, name: str = "", timeout: int = EXTRA_TIMEOUT,
                   cancel: Callable[[], bool] | None = None) -> Path | None:
    """把封面图下到临时目录；失败/叫停一律返回 `None`（**图只是锦上添花**）。

    *name* 由用例层算好（"cover_ + 从 URL 推出来的文件名"是判断，不是动作）。
    """
    if not url:
        return None

    from . import naming

    target = naming.unique_path(Path(dest_dir), name or "cover.jpg")
    # 封面也是一次网络请求（最长 25 秒），**含用户叫停**：一律返回 None，不报错
    return target if _transfer(url, target, timeout=timeout, cancel=cancel) else None


def _transfer(url: str, target: Path, *, timeout: int, cancel: Any) -> bool:
    """下载一次封面；成功返回 True（叫停与网络错误都算 False —— 图只是锦上添花）。"""
    from .. import dependencies, fastnet

    try:
        dependencies._http_get(url, target, timeout=timeout, cancel=cancel)
    except fastnet.Cancelled:
        return False
    except Exception:  # noqa: BLE001 —— 含网络错误：封面可选，不报错
        return False
    return True
