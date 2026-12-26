# SPDX-License-Identifier: AGPL-3.0-only
"""官方接口的**动手侧**：最新版本 / 单文件地址 / HEAD 比大小 / 按址下载。

⚠️ `urllib` **只在这个文件里**（用例层不许认识网络原语），而且**不走系统代理**：
游戏接口本来就是直连，多一层代理只多一个变数（2026-12-04 实测）。
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from ..messages import msg
from . import constants as _constants


def _official_opener() -> Any:
    """不走系统代理的 opener —— 游戏接口本来就是直连，多一层代理只多一个变数。"""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def fetch_latest(version: str, *, timeout: int = _constants.OFFICIAL_TIMEOUT) -> dict[str, Any]:
    """拉官方最新版本信息（**不需要登录**，实测免鉴权）。返回 `{ok, state, message, data}`。

    参数：appcode=6LL0KJuqHBVz33WK & channel=1 & sub_channel=1 & version=<本地版本>。
    本地版本取自已有的 official.json；没有就传空串（服务端按"未知版本"返回当前最新）。
    """
    query = urllib.parse.urlencode({
        "appcode": _constants.OFFICIAL_APPCODE,
        "channel": _constants.OFFICIAL_CHANNEL,
        "sub_channel": _constants.OFFICIAL_SUB_CHANNEL,
        "version": version,
    })
    url = _constants.OFFICIAL_BASE + "/api/game/get_latest?" + query
    try:
        with _official_opener().open(url, timeout=timeout) as resp:
            payload = resp.read()
    except urllib.error.HTTPError as exc:
        # HTTPError 自带文件体：用完必须 close（否则句柄挂到 GC 才释放，报 ResourceWarning）
        try:
            return {"ok": False, "state": "http_error",
                    "message": msg("baseline.api_http_error", code=exc.code,
                                    reason=exc.reason)}
        finally:
            exc.close()
    except Exception as exc:  # noqa: BLE001 —— 断网/DNS 失败都要如实报
        return {"ok": False, "state": "network_error",
                "message": msg("baseline.api_request_error", error=exc)}

    try:
        data = json.loads(payload.decode("utf-8"))
    except ValueError:
        return {"ok": False, "state": "bad_json", "message": msg("baseline.api_bad_json")}
    if not isinstance(data, dict):
        return {"ok": False, "state": "bad_json", "message": msg("baseline.api_not_object")}
    return {"ok": True, "state": "ok", "message": "", "data": data}


def official_file_url(official: dict[str, Any] | None, relpath: str) -> str:
    """单文件下载地址 = file_path + / + 游戏内相对路径（实测免鉴权、免 auth_key）。"""
    base = str((official or {}).get("file_path") or "").rstrip("/")
    rel = str(relpath or "").replace("\\", "/").lstrip("/")
    if not base or not rel:
        return ""
    return base + "/" + urllib.parse.quote(rel, safe="/")


def probe(url: str, *, timeout: int = _constants.OFFICIAL_TIMEOUT) -> dict[str, Any]:
    """用 HEAD 问官方 CDN「这个文件多大」（实测支持 HEAD，返回 Content-Length）。"""
    if not url:
        return {"exists": False, "size": 0, "state": "no_url",
                "message": msg("baseline.no_download_base")}
    try:
        request = urllib.request.Request(url, method="HEAD")
        with _official_opener().open(request, timeout=timeout) as resp:
            size = int(resp.headers.get("content-length") or 0)
            return {"exists": True, "size": size, "state": "ok", "message": ""}
    except urllib.error.HTTPError as exc:
        try:
            if exc.code == 404:
                return {"exists": False, "size": 0, "state": "not_found",
                        "message": msg("baseline.cdn_file_missing")}
            return {"exists": False, "size": 0, "state": "http_error",
                    "message": "HTTP %s" % exc.code}
        finally:
            exc.close()
    except Exception as exc:  # noqa: BLE001
        return {"exists": False, "size": 0, "state": "network_error", "message": str(exc)}


def download_to(url: str, dest: Path, *, timeout: int = 120,
                cancel_check: Callable[[], bool] | None = None,
                on_progress: Callable[[int, int], None] | None = None) -> int:
    """把官方 CDN 上的文件**流式**写进 dest，返回写入的字节数。

    ⚠️ 这里只负责"写进临时文件"：校验与**原子替换**由用例层的 `download_official_file`
    决定（先写临时文件、校验通过再 `replace`，半截文件永远不会落到游戏目录）。
    """
    written = 0
    if cancel_check and cancel_check():
        raise InterruptedError("cancelled")
    with _official_opener().open(url, timeout=timeout) as resp, Path(dest).open("wb") as handle:
        total = 0
        try:
            total = int(resp.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            total = 0
        while True:
            if cancel_check and cancel_check():
                raise InterruptedError("cancelled")
            chunk = resp.read(256 * 1024)
            if cancel_check and cancel_check():
                raise InterruptedError("cancelled")
            if not chunk:
                break
            handle.write(chunk)
            written += len(chunk)
            if on_progress is not None:
                try:
                    on_progress(written, total)
                except Exception:  # noqa: BLE001 —— 进度回调失败绝不能打断下载
                    pass
    return written
