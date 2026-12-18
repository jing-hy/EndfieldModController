# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 状态与版本号读取（纯判断，不碰 OS）。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...config import AppConfig
from ...effpack import constants as _kd

from . import ports as _ports


def source_file(ports: _ports.Ports, root: Path | None, *relative: str) -> Path | None:
    """在本地 EFF 安装包里按 `plugin/<name>` → `<name>` 顺序找源文件。"""
    if root is None or not ports.files.is_dir(root):
        return None
    if len(relative) >= 1:
        nested = root / _kd.PLUGIN_DIR_NAME
        for part in relative:
            nested = nested / part
        if ports.files.is_file(nested):
            return nested
    direct = root
    for part in relative:
        direct = direct / part
    if ports.files.is_file(direct):
        return direct
    return None


def payload_present(ports: _ports.Ports, root: Path | None) -> bool:
    return source_file(ports, root, _kd.PLUGIN_DLL) is not None


def pack_version(ports: _ports.Ports, root: Path | None) -> str:
    if root is None:
        return ""
    marker = root / _kd.MARKER_NAME
    if ports.files.is_file(marker):
        data = ports.files.read_json(marker)
        if isinstance(data, dict) and data.get("version"):
            return str(data["version"])
    version_file = root / "version.txt"
    if ports.files.is_file(version_file):
        return ports.files.read_text(version_file).strip()
    return ""


def installed_version(ports: _ports.Ports, config: AppConfig) -> str:
    return pack_version(ports, config.eff_path)


def build_status(ports: _ports.Ports, config: AppConfig) -> dict[str, Any]:
    root = config.eff_path
    game = ports.layout.game_dir(config)
    data: dict[str, Any] = {
        "pack_dir": str(root),
        "pack_ready": payload_present(ports, root),
        "pack_version": pack_version(ports, root),
        "upstream": _kd.UPSTREAM_URL,
        "license": _kd.LICENSE_ID,
        "license_note": _kd.LICENSE_NOTE,
        "install_dir": str(game / _kd.PLUGIN_DIR_NAME) if game else "",
        "game_dir": str(game) if game else "",
        "installed": False,
        "enabled": False,
        "parked": False,
        "config_present": False,
        "mods_count": 0,
        "log_tail": [],
    }
    if game is None:
        return data

    plugin_dir = game / _kd.PLUGIN_DIR_NAME
    target = plugin_dir / _kd.PLUGIN_DLL
    parked = plugin_dir / (_kd.PLUGIN_DLL + _kd.PARKED_SUFFIX)
    ini_file = plugin_dir / _kd.CONFIG_INI
    mods_dir = plugin_dir / _kd.MODS_DIR_NAME
    log_file = plugin_dir / _kd.LOG_NAME

    data["installed"] = ports.files.is_file(target)
    data["parked"] = ports.files.is_file(parked)
    data["enabled"] = bool(data["installed"])
    data["config_present"] = ports.files.is_file(ini_file)
    if ports.files.is_dir(mods_dir):
        data["mods_count"] = sum(1 for item in ports.files.list_dir(mods_dir) if ports.files.is_dir(item))
    if ports.files.is_file(log_file):
        lines = ports.files.read_text(log_file).splitlines()
        data["log_tail"] = list(lines[-6:])
    return data
