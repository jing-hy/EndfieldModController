# SPDX-License-Identifier: AGPL-3.0-only
"""EFF（Endfield Framework）门面与组合根。"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .adapters.eff_ports import build_ports as _build_ports
from .config import AppConfig
from .effpack import constants as _kd
from .effpack.constants import (  # noqa: F401
    ASSET_PATTERN,
    CONFIG_INI,
    LICENSE_FILES,
    LICENSE_ID,
    LICENSE_NOTE,
    LOG_LOCK_NAME,
    LOG_NAME,
    MANAGED_FILES,
    MARKER_NAME,
    MODS_DIR_NAME,
    PARKED_SUFFIX,
    PLUGIN_DIR_NAME,
    PLUGIN_DLL,
    PROTOCOL_JSON,
    REPO,
    UPSTREAM_URL,
)
from .effpack import layout as _layout
from .usecases.eff import deploy as _deploy
from .usecases.eff import models as _models
from .usecases.eff import pack as _pack
from .usecases.eff import toggle as _toggle

Log = Callable[[str], None] | None


def game_dir(config: AppConfig) -> Path | None:
    return _layout.game_dir(config)


def pack_root(config: AppConfig) -> Path | None:
    return _layout.pack_root(config)


def mods_dir(config: AppConfig) -> Path | None:
    return _layout.eff_mods_dir(config)


def installed_version(config: AppConfig) -> str:
    return _models.installed_version(_build_ports(), config)


def status(config: AppConfig) -> dict[str, Any]:
    return _models.build_status(_build_ports(), config)


def ensure_pack(config: AppConfig, log: Log = None, *, force: bool = False) -> dict[str, Any]:
    return _pack.ensure_pack(_build_ports(), config, log=log, force=force)


def import_pack(config: AppConfig, archive: Path, log: Log = None) -> dict[str, Any]:
    return _pack.import_pack(_build_ports(), config, archive, log=log)


def ensure_injection(config: AppConfig, log: Log = None) -> dict[str, Any]:
    return _deploy.ensure_injection(_build_ports(), config, log=log)


def set_enabled(config: AppConfig, enabled: bool, log: Log = None) -> dict[str, Any]:
    return _toggle.set_enabled(_build_ports(), config, enabled, log=log)


__all__ = list(_kd.__all__) + [
    "Log",
    "ensure_injection",
    "ensure_pack",
    "game_dir",
    "import_pack",
    "installed_version",
    "mods_dir",
    "pack_root",
    "set_enabled",
    "status",
]
