# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 本地包导入与内置补齐编排。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...config import AppConfig
from ...effpack import constants as _kd
from ...messages import msg

from . import ports as _ports


def ensure_pack(ports: _ports.Ports, config: AppConfig, log: _ports.Log = None, *,
                force: bool = False) -> dict[str, Any]:
    try:
        result = ports.pack.ensure_builtin(config, force=force)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": msg("eff.pack_download_failed", error=exc)}
    status = str(result.get("status") or "")
    if status in {"installed", "up_to_date", "present"}:
        ports.observe.log(
            log, f"EFF 安装包: {status} {result.get('version', '')}（{result.get('path', '')}）")
        return {
            "ok": True,
            "status": status,
            "version": str(result.get("version") or ""),
            "path": str(result.get("path") or ""),
        }
    return {
        "ok": False,
        "message": str(result.get("message") or msg("eff.pack_not_ready", status=status)),
    }


def import_pack(ports: _ports.Ports, config: AppConfig, archive: Path,
                log: _ports.Log = None) -> dict[str, Any]:
    archive = Path(archive)
    if not ports.files.is_file(archive):
        return {"ok": False, "message": msg("common.archive_missing", path=archive)}
    try:
        names = ports.files.list_zip_names(archive)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": msg("eff.archive_unreadable", error=exc)}
    suffix = f"{_kd.PLUGIN_DIR_NAME}/{_kd.PLUGIN_DLL}"
    if not any(name.endswith(suffix) or name.endswith(_kd.PLUGIN_DLL) for name in names):
        return {"ok": False, "message": msg("eff.archive_not_eff")}

    root = config.eff_path
    backup = config.runtime_path / f"eff_backup_{ports.files.timestamp()}"
    try:
        if ports.files.has_any_entry(root):
            ports.files.copytree(root, backup)
        ports.files.extract_archive(archive, root)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": msg("common.update_failed", error=exc)}

    has_backup = ports.files.is_dir(backup)
    ports.observe.log(
        log, f"EFF 安装包已更新到 {root}" + (f"（旧版备份 {backup.name}）" if has_backup else ""))
    return {
        "ok": True,
        "pack_dir": str(root),
        "backup": str(backup) if has_backup else "",
        "archive": str(archive),
    }
