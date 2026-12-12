# SPDX-License-Identifier: AGPL-3.0-only
"""apiv11 的请求层：节流、取 JSON、把"站点拒绝"与"连不上"分开。

只做"怎么把一次请求发出去"：端点参数怎么拼由用例层决定，这里只负责编码与超时。
`_get` 的 `tolerate_error_status=True` 是**故意的**：香蕉网在 400 时会带一段 JSON 正文
（实测 `{"_sErrorCode": "INPUT_ERRORS", "_aErrorData": {...}}`），带上它我们才能把"参数写错了"
与"网线断了"分开 —— 前者重试一万次也没用。
"""
from __future__ import annotations

import threading
import time
import urllib.parse
from typing import Any, Callable

from ..messages import msg
from .constants import BASE_URL, REQUEST_INTERVAL, REQUEST_TIMEOUT
from .errors import StoreBadRequest, StoreUnreachable

Cancel = Callable[[], bool] | None

_throttle_lock = threading.Lock()
_last_request_at = 0.0


def user_agent() -> str:
    """自报身份的 UA（站点在 Cloudflare 后面，伪装浏览器既没必要也不礼貌）。"""
    try:
        from ..version import USER_AGENT

        return f"{USER_AGENT} (+https://github.com/jing-hy/EndfieldModController)"
    except Exception:  # noqa: BLE001 —— 版本模块出问题时不该让商城整体不可用
        return "EndfieldModController (+https://github.com/jing-hy/EndfieldModController)"


def _throttle() -> None:
    """串行 + 最小间隔：站点没有公开配额，唯一的办法是自己慢一点。"""
    global _last_request_at

    with _throttle_lock:
        now = time.monotonic()
        wait = REQUEST_INTERVAL - (now - _last_request_at)
        if wait > 0:
            time.sleep(wait)
        _last_request_at = time.monotonic()


def build_url(path: str, params: dict[str, Any]) -> str:
    """拼端点 URL。

    ⚠️ `_aFilters[Generic_Game]` 的方括号**不做 URL 编码**：实测编码与不编码都能用，
    但保持原样更贴近站点自己的文档/示例，也便于对着日志肉眼核对。
    """
    query = "&".join(
        f"{key}={urllib.parse.quote(str(value), safe='[],')}"
        for key, value in params.items() if value not in (None, "")
    )
    return f"{BASE_URL}{path}" + (f"?{query}" if query else "")


def _get(url: str, *, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> Any:
    """取一个 apiv11 端点并解析 JSON（列表端点给 `{_aMetadata,_aRecords}`，分类端点给**裸数组**）。"""
    from .. import fastnet, fsutil

    _throttle()
    try:
        _final, body = fastnet.fetch(
            url,
            headers={"Accept": "application/json", "User-Agent": user_agent()},
            timeout=timeout,
            cancel=cancel,
            tolerate_error_status=True,
        )
    except fastnet.Cancelled:
        raise
    except Exception as exc:  # noqa: BLE001 —— 网络层各种异常统一成"访问不上"
        raise StoreUnreachable(str(exc)) from exc

    try:
        data = fsutil.loads_tolerant(body.decode("utf-8", "replace"))
    except ValueError as exc:
        raise StoreUnreachable(msg("store.invalid_response", error=exc)) from exc

    if isinstance(data, dict) and data.get("_sErrorCode"):
        raise StoreBadRequest(f"{data.get('_sErrorCode')}（{url}）")
    return data


