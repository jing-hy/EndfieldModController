# SPDX-License-Identifier: AGPL-3.0-only
"""取文本 / JSON：把一次请求发出去，**带超时与取消**。

用户点「暂停 / 终止」时原样抛 `fastnet.Cancelled`（**不是"访问不上"**，上层要按"用户停的"
收尾）—— 探测香蕉网最长要等 25 秒，原来探测期间完全不检查暂停/终止，用户的感受是
「探测期间无法暂停」「点了终止也还是探测中」（2026-10-04 实测）。
"""
from __future__ import annotations

from typing import Any, Callable

from ..messages import msg
from .constants import EXTRA_TIMEOUT, Stopped


def loads_tolerant_json(raw: Any) -> Any:
    """宽松解析网络正文（唯一实现是 `fsutil.loads_tolerant`）。

    香蕉网的报文偶尔在前面夹几行 PHP Warning（实测 2026-10-04，见
    `tests/config/test_lenient_json.py` 里那条真实报文）：严格 `json.loads` 必然失败，
    于是"网站明明能打开、程序却说访问不上"。
    """
    from .. import fsutil

    if isinstance(raw, bytes):
        text = raw.decode("utf-8", "replace")
    else:
        text = str(raw)
    return fsutil.loads_tolerant(text)


def fetch_json(url: str, *, timeout: int = EXTRA_TIMEOUT,
               cancel: Callable[[], bool] | None = None) -> Any:
    """取一个 apiv11 端点并解析成对象。

    异常口径（拆包前一致，**一个都不改**）：
    * 用户叫停 → `Stopped`（**不是"访问不上"**，上层要按"用户停的"收尾）；
    * 网络失败 → `OSError`；
    * 正文不是 JSON → `ValueError`。
    """
    from .. import dependencies, fastnet

    try:
        raw = dependencies._http_get(url, timeout=timeout, cancel=cancel)
    except fastnet.Cancelled as exc:
        raise Stopped(str(exc) or msg("download.cancelled_pause")) from exc
    return loads_tolerant_json(raw)
