# SPDX-License-Identifier: AGPL-3.0-only
"""「下载更新包」的编排：取地址 -> 交给下载器 -> **独立复核一次** -> 报结果。

独立复核不依赖下游（2026-10-01 修）：Release 带 digest 就必须对上；没带 digest
时至少要求它是真正的 PE 可执行文件 —— 原先算了 actual 却只往界面显示，
等于"没有哈希就完全没校验"。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...messages import msg

from . import check as _check
from . import ports as _ports

MIN_PAYLOAD_BYTES = 1024 * 1024


def _log(log: _ports.Logger, message: str) -> None:
    if log:
        log(message)


def download_update(
    ports: _ports.Ports,
    config: Any,
    *,
    url: str = "",
    digest: str = "",
    log: _ports.Logger = None,
    timeout: int = 900,
    progress: _ports.Progress = None,
) -> dict[str, Any]:
    """下载新版本到 runtime/_update/，校验后返回路径（形状是前端契约）。"""
    if not url:
        report = _check.check_update(ports, config, log=log, use_cache=False)
        url = str(report.get("download_url") or "")
        digest = digest or str(report.get("digest") or "")
    if not url:
        return {"ok": False, "message": msg("common.no_download_url")}

    target_dir = Path(ports.files.update_dir(config))
    ports.files.mkdir(target_dir)
    name = ports.files.url_basename(url)
    target = target_dir / name
    _log(log, f"开始下载更新包 {name}")
    report = ports.download.fetch(url, target, digest=digest, log=log,
                                  timeout=timeout, progress=progress)
    if not getattr(report, "ok", False):
        return {"ok": False,
                "message": msg("appupdate.download_failed", error=getattr(report, "message", ""))}
    if getattr(report, "line", "") and report.line != "直连":
        _log(log, f"（本次经镜像线路 {report.line} 下载，已用 Release 提供的 sha256 校验通过）")

    actual = ports.payload.sha256(target)
    size = int(ports.files.stat_size(target))
    if size < MIN_PAYLOAD_BYTES:
        _unlink_quietly(ports, target)
        return {"ok": False, "message": msg("appupdate.payload_too_small", size=size),
                "path": str(target)}
    expected = str(digest or "").replace("sha256:", "").strip().lower()
    if expected and str(actual).lower() != expected:
        _unlink_quietly(ports, target)
        return {
            "ok": False,
            "message": msg("appupdate.payload_hash_mismatch",
                           expected=expected[:12], actual=str(actual)[:12]),
            "path": str(target),
        }
    if not expected and not ports.payload.looks_like_exe(target):
        _unlink_quietly(ports, target)
        return {"ok": False, "message": msg("appupdate.payload_not_exe"),
                "path": str(target)}
    _log(log, f"下载完成：{target}（{size // 1048576} MB，"
              f"{getattr(report, 'seconds', 0.0):.1f}s / {getattr(report, 'mbps', 0.0):.2f} MB/s"
              + (f"，并发 {report.threads}" if getattr(report, "boosted", False) else "") + "）")
    return {
        "ok": True, "path": str(target), "size": size, "sha256": actual, "name": name,
        "line": getattr(report, "line", ""), "mbps": round(float(getattr(report, "mbps", 0.0)), 2),
        "boosted": bool(getattr(report, "boosted", False)),
    }


def _unlink_quietly(ports: _ports.Ports, target: Any) -> None:
    try:
        ports.files.unlink(target)
    except OSError:
        pass