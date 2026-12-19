# SPDX-License-Identifier: AGPL-3.0-only
"""「检查更新」的编排：取上游 → 与已装比 → 给报告（**顺序只写在这里**）。

报告字段是更新页的契约（`current / latest / update_available / note / asset / size /
download_url`），改字段等于改前端，别顺手动。
"""
from __future__ import annotations

from typing import Any, Callable

from ...config import AppConfig
from ...dlss5 import constants as _kd
from ...messages import msg

from . import plan as _plan
from . import ports as _ports

Logger = Callable[[str], None] | None


def check_updates(ports: _ports.Ports, config: AppConfig, log: Logger = None) -> dict[str, Any]:
    """更新页用：查各组件最新版本（联网）。"""
    if ports.environment.is_lite():
        return {"errors": []}
    report: dict[str, Any] = {"errors": []}

    try:
        latest = ports.upstream.reshade_latest_version(log)
        dll = config.dlss5_dll_path
        current = ports.upstream.file_version(dll) if ports.files.is_file(dll) else ""
        report["reshade_base"] = {
            "current": current,
            "latest": latest,
            "update_available": _plan.newer_than(latest, current),
            "note": msg("dlss5.reshade_update_note"),
        }
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"ReShade 检查失败: {exc}")

    for key, repo, pattern in (
        ("dlss5_feed", _kd.FEEDER_REPO, "DLSS5-Feeder"),
        ("immersse", _kd.IMMERSE_REPO, "iMMERSE"),
    ):
        try:
            marker = ports.files.read_marker(config).get(key) or {}
            installed = str(marker.get("version") or "")
            if key == "dlss5_feed":
                release = ports.upstream.latest_release(repo)
                tag = str(release.get("tag_name") or "")
                asset = _plan.pick_asset(release, pattern, ".zip")
                report[key] = {
                    "current": installed,
                    "latest": tag,
                    "update_available": bool(tag and installed and installed != tag),
                    "asset": str((asset or {}).get("name") or ""),
                    "size": int((asset or {}).get("size") or 0),
                    "download_url": str((asset or {}).get("browser_download_url") or ""),
                }
            else:
                sha = ports.upstream.latest_commit(repo, _kd.IMMERSE_BRANCH)[:12]
                report[key] = {
                    "current": installed,
                    "latest": sha,
                    "update_available": bool(sha and installed and sha != installed),
                    "note": msg("dlss5.immersse_commit_note"),
                }
        except Exception as exc:  # noqa: BLE001
            report["errors"].append(f"{key} 检查失败: {exc}")
    return report
