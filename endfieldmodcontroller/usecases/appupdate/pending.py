# SPDX-License-Identifier: AGPL-3.0-only
"""待安装判据：**"已下载但还没安装"的那一份到底是哪一份、还该不该提示**。

三条实测出来的坑，全在这里：

* **过时包**（2026-09-30）：`_update` 里躺着更早下载的 0.6.0，却被当成 0.6.1 装上
  -> 重启后还是旧版、又提示、又装。判据 = 与 `check_update` 存的同一份缓存里的
  `asset_size` / `digest` 对比；
* **装过却没生效**（2026-10-06）：发布的 exe 自身带 beta 标识 -> 装完版本号没变 ->
  永远提示。判据 = 这份载荷与"上次实际安装的那一份"完全相同（size + mtime）；
  发布方一旦重打附件，判据自动失效 => 仍能正常更新（自愈保留）；
* **已是最新**：latest 不比当前新，这个包没必要再装。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...version import __version__
from ...version import parse_version

from ...messages import msg

from . import choose as _choose
from . import models as _models
from . import ports as _ports


def update_candidates(ports: _ports.Ports, config: Any) -> list[Any]:
    """`_update` 里**属于本形态**的 exe/zip 载荷（按修改时间倒序）。

    两版附件都叫 `EndfieldModController*` => 必须按形态过滤，否则
    "Lite 装完整版的包"（或反过来）会被当成正常更新执行。
    """
    items = [path for path in ports.files.list_payloads(config)
             if _choose.payload_matches_edition(ports, Path(path).name)]
    return sorted(items, key=lambda path: ports.files.mtime(path), reverse=True)


def pending_payload_path(ports: _ports.Ports, config: Any) -> Any:
    """`_update` 里"属于本形态、已下载但还没安装"的那一份载荷（没有返回 None）。

    Lite 的产物名带 `lite`（不叫 `EndfieldModController.exe`）=> 必须按形态挑；
    完整版仍用原来的固定名，行为保持不变。
    """
    if ports.observe.is_lite():
        candidates = update_candidates(ports, config)
        return candidates[0] if candidates else None
    candidate = Path(ports.files.update_dir(config)) / "EndfieldModController.exe"
    return candidate if ports.files.is_file(candidate) else None


def payload_identity(ports: _ports.Ports, payload: Any) -> _models.PayloadIdentity | None:
    """载荷的轻量身份（size + mtime，微秒级）—— 判"是不是同一份"够用且不读大文件。"""
    try:
        return _models.PayloadIdentity(int(ports.files.stat_size(payload)),
                                       int(ports.files.mtime(payload)))
    except OSError:
        return None


def payload_stale_reason(ports: _ports.Ports, config: Any, payload: Any, *,
                         check_hash: bool = False) -> str:
    """这份"已下载的更新包"已经过时了吗？是就返回原因，否则返回空串。

    `check_hash=False` 时只比大小（微秒级，可放在 get_state() 这种频繁路径上）；
    真要安装前再 `check_hash=True` 严格核一遍内容。
    """
    cached = ports.files.read_cache(config)
    latest = str(cached.get("latest") or "")
    expected_size = int(cached.get("asset_size") or 0)
    expected_sha = str(cached.get("digest") or "").replace("sha256:", "").strip().lower()
    try:
        actual_size = int(ports.files.stat_size(payload))
    except OSError as exc:
        return msg("appupdate.payload_unreadable", error=exc)
    if expected_size and actual_size != expected_size:
        return msg("appupdate.payload_size_stale", actual_size=actual_size,
                   latest=latest, expected_size=expected_size)
    if check_hash and expected_sha:
        if str(ports.payload.sha256(payload)).lower() != expected_sha:
            return msg("appupdate.payload_digest_stale", latest=latest)
    return ""


def pending_version(ports: _ports.Ports, config: Any) -> str:
    """缓存里记的 latest（"正在把程序替换成哪一版"的唯一依据）。"""
    return str(ports.files.read_cache(config).get("latest") or "")


def pending_payload(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    """有没有"已下载但还没安装"的更新包（前端据此在启动后问用户要不要现在装）。"""
    payload = pending_payload_path(ports, config)
    if payload is None:
        return {"pending": False}
    latest = pending_version(ports, config)
    if latest and parse_version(latest) <= parse_version(__version__):
        # 已经是最新（或本地更高）=> 这个包没必要再装
        return {"pending": False, "stale": True, "latest": latest}
    # 还必须确认这个包**就是 latest 那一份**（只比"latest 更新"是不够的）。
    reason = payload_stale_reason(ports, config, payload)
    if reason:
        return {"pending": False, "stale": True, "latest": latest, "reason": reason}
    # "装过却没生效"就不再提示（否则用户点多少次都没用，永远修不好）。
    applied = ports.files.read_applied(config)
    identity = payload_identity(ports, payload)
    if applied and identity is not None and (
            applied.get("size"), applied.get("mtime")) == identity.as_tuple():
        return {"pending": False, "ineffective": True, "latest": latest,
                "reason": msg("appupdate.ineffective_beta")}
    return {"pending": True, "latest": latest, "path": str(payload),
            "size": int(ports.files.stat_size(payload))}