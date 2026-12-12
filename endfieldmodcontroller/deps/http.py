# SPDX-License-Identifier: AGPL-3.0-only
"""HTTP 原语：**一律走 fastnet**（唯一会在直连不通时自动换镜像线路的通道）。

这两个函数是全项目的公共原语 —— 被 `builtin/`、`dlss5/`、`reshade/`、`moddl`、
`rabbitfx`、`store/` 与 `api/mixins/*` 按名字取用。**只搬家，不改实现**：
主控合并后会与 #42 的下载链路收敛成一份。
"""
from __future__ import annotations

import hashlib
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from ..messages import msg
from . import constants as _constants


def http_get(
    url: str,
    dest: Path | None = None,
    *,
    timeout: int = _constants.DEFAULT_TIMEOUT,
    chunk_callback: Callable[[int, int], None] | None = None,
    expected_sha256: str = "",
    log: Callable[[str], None] | None = None,
    policy: str = "",
    dead_mbps: float | None = None,
    cancel: Callable[[], bool] | None = None,
    tolerate_error_status: bool = False,
) -> bytes | Path:
    # **一律走 fastnet**：它是唯一会在直连不通时自动换镜像线路的通道。
    # 这里以前是裸 urllib，于是 XXMI Libraries 的 `Manifest.json`（走本函数下载）
    # 在直连被掐的网络下直接超时，害得「自动安装/更新」三个组件全部失败、只报
    # `<urlopen error [WinError 10060]>`（2026-09-27 实测定位）。
    #
    # 2026-10-01：新增 expected_sha256 —— Release 的 asset 自带 `digest`，
    # 而经**第三方镜像线路**下载的内容必须校验（镜像不在我们的信任边界内）。
    from .. import fastnet

    if dest is None:
        # ⚠️ **`cancel` 必须一路传下去**（2026-10-04 修）：这个"内存下载"分支原来把
        # `cancel` **静默丢了** —— 而「探测香蕉网信息」（`gamebanana_profile` 读 JSON）
        # 正是走这里，于是用户点「暂停 / 终止」在探测期间完全无效（他的原话：
        # 「探测期间无法暂停」「点了终止也还是探测中」）。`fastnet.fetch` 现已支持中途叫停。
        _final, body = fastnet.fetch(url, timeout=timeout, cancel=cancel,
                                     tolerate_error_status=tolerate_error_status)
        if expected_sha256:
            actual = hashlib.sha256(body).hexdigest()
            expected = fastnet.norm_sha256(expected_sha256)
            if actual != expected:
                raise urllib.error.URLError(msg(
                    "download.sha256_mismatch_memory",
                    expected=expected[:12], actual=actual[:12]))
        return body

    dest = Path(dest)
    report = fastnet.download(
        url, dest, timeout=min(timeout, 60), progress=chunk_callback,
        expected_sha256=expected_sha256, log=log, policy=policy, dead_mbps=dead_mbps,
        cancel=cancel,
    )
    if not report.ok:
        raise urllib.error.URLError(report.message)
    return dest


def http_get_legacy(
    url: str,
    dest: Path | None = None,
    *,
    timeout: int = _constants.DEFAULT_TIMEOUT,
    chunk_callback: Callable[[int, int], None] | None = None,
) -> bytes | Path:
    """（保留作对照，不再使用）裸 urllib 版本。"""
    req = urllib.request.Request(url, headers={"User-Agent": _constants.USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if dest is None:
            return resp.read()
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            expected = int(resp.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            expected = 0
        received = 0
        with open(dest, "wb") as fh:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                fh.write(chunk)
                received += len(chunk)
                if chunk_callback:
                    chunk_callback(received, expected)
        return dest


def fetch_json(url: str) -> dict[str, Any]:
    """所有 GitHub（以及 GameBanana）的 JSON 查询都走这里。

    走 :mod:`github` 的好处：带上 `GH_TOKEN`/`GITHUB_TOKEN`（额度 60 → 5000 次/小时）、
    30 分钟磁盘缓存（同一地址不重复消耗额度）、以及把 403 限流翻成人话
    （否则用户只看到一个光秃秃的 403，不知道要等多久）。
    """
    from .. import github

    return github.api_get(url)
