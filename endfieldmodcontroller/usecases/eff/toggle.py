# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 可逆启停（重命名 plugin/eff.dll，保留 eff.ini 与 plugin/mods/）。"""
from __future__ import annotations

from typing import Any

from ...config import AppConfig
from ...effpack import constants as _kd
from ...messages import msg

from . import deploy as _deploy
from . import models as _models
from . import ports as _ports


def set_enabled(ports: _ports.Ports, config: AppConfig, enabled: bool,
                log: _ports.Log = None) -> dict[str, Any]:
    game = ports.layout.game_dir(config)
    if game is None:
        return {"ok": False, "changed": False, "message": msg("common.game_dir_unresolved")}

    plugin_dir = game / _kd.PLUGIN_DIR_NAME
    target = plugin_dir / _kd.PLUGIN_DLL
    parked = plugin_dir / (_kd.PLUGIN_DLL + _kd.PARKED_SUFFIX)

    if enabled:
        if ports.files.is_file(target):
            return {"ok": True, "changed": False, "message": msg("eff.already_enabled"),
                    "path": str(target)}
        if not ports.files.is_file(parked):
            if _models.payload_present(ports, config.eff_path):
                ensured = _deploy.ensure_injection(ports, config, log=log)
                if ensured.get("ok"):
                    return {"ok": True, "changed": True, "message": msg("eff.enabled"), "path": str(target)}
                return {"ok": False, "changed": False,
                        "message": str(ensured.get("message") or msg("eff.not_installed_cannot_enable"))}
            return {"ok": False, "changed": False,
                    "message": msg("eff.not_installed_cannot_enable")}
        try:
            ports.files.replace(parked, target)
        except OSError as exc:
            return {"ok": False, "changed": False,
                    "message": msg("eff.enable_failed", error=exc)}
        ports.observe.log(log, f"已启用 EFF：{parked.name} → {_kd.PLUGIN_DLL}")
        return {"ok": True, "changed": True, "message": msg("eff.enabled"), "path": str(target)}

    if ports.files.is_file(parked):
        return {"ok": True, "changed": False, "message": msg("eff.already_disabled"),
                "path": str(parked)}
    if not ports.files.is_file(target):
        return {"ok": True, "changed": False, "message": msg("eff.not_installed_no_disable")}
    try:
        ports.files.replace(target, parked)
    except OSError as exc:
        return {"ok": False, "changed": False,
                "message": msg("eff.disable_failed", error=exc)}
    ports.observe.log(log, f"已停用 EFF：{_kd.PLUGIN_DLL} → {parked.name}（保留 eff.ini 与 mods）")
    return {"ok": True, "changed": True, "message": msg("eff.disabled"), "path": str(parked)}
