# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 部署到游戏 plugin/ 目录（只增不删备份 + 内容一致跳过 + 保留用户 eff.ini）。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...config import AppConfig
from ...effpack import constants as _kd
from ...messages import msg

from . import hotkey as _hotkey
from . import models as _models
from . import ports as _ports


def ensure_injection(ports: _ports.Ports, config: AppConfig,
                     log: _ports.Log = None) -> dict[str, Any]:
    game = ports.layout.game_dir(config)
    if game is None:
        return {
            "ok": False, "actions": [], "warnings": [],
            "state": _models.build_status(ports, config),
            "message": msg("common.game_dir_unresolved"),
        }

    root = config.eff_path
    if not _models.payload_present(ports, root):
        message = msg("eff.pack_missing", path=root)
        return {
            "ok": False, "actions": [], "warnings": [message],
            "state": _models.build_status(ports, config),
            "message": message,
        }

    plugin_dir = game / _kd.PLUGIN_DIR_NAME
    mods_dir = plugin_dir / _kd.MODS_DIR_NAME
    actions: list[str] = []
    warnings: list[str] = []

    try:
        ports.files.mkdir(plugin_dir)
        ports.files.mkdir(mods_dir)
    except OSError as exc:
        message = msg("eff.deploy_failed", error=exc)
        return {
            "ok": False, "actions": actions, "warnings": [message],
            "state": _models.build_status(ports, config),
            "message": message,
        }

    # 若此前曾可逆停用，先恢复到活跃位置，再由下方做内容比对与无损更新。
    dll_target = plugin_dir / _kd.PLUGIN_DLL
    parked = plugin_dir / (_kd.PLUGIN_DLL + _kd.PARKED_SUFFIX)
    if not ports.files.is_file(dll_target) and ports.files.is_file(parked):
        try:
            ports.files.replace(parked, dll_target)
            actions.append(f"恢复 EFF 插件：{parked.name} → {_kd.PLUGIN_DLL}")
            ports.observe.log(log, actions[-1])
        except OSError as exc:
            message = msg("eff.enable_failed", error=exc)
            return {
                "ok": False, "actions": actions, "warnings": [message],
                "state": _models.build_status(ports, config),
                "message": message,
            }

    for name in _kd.MANAGED_FILES:
        source = _models.source_file(ports, root, name)
        if source is None:
            if name == _kd.PLUGIN_DLL:
                message = msg("eff.pack_missing", path=root)
                return {
                    "ok": False, "actions": actions, "warnings": [message],
                    "state": _models.build_status(ports, config),
                    "message": message,
                }
            continue
        target = plugin_dir / name
        if ports.files.is_file(target) and ports.files.same_content(source, target):
            continue
        replacing = ports.files.is_file(target)
        try:
            if replacing:
                backup = ports.files.unique_sibling(target.with_name(target.name + ".bak"))
                ports.files.copy(target, backup)
                ports.observe.log(log, f"备份旧 EFF 文件 {name} -> {backup.name}")
            ports.files.copy(source, target)
        except OSError as exc:
            message = msg("eff.deploy_failed", error=exc)
            warnings.append(message)
            ports.observe.log(log, f"WARN {message}")
            return {
                "ok": False, "actions": actions, "warnings": warnings,
                "state": _models.build_status(ports, config),
                "message": message,
            }
        action = f"更新 plugin\\{name}" if replacing else f"部署 plugin\\{name}"
        actions.append(action)
        ports.observe.log(log, action)

    # eff.ini 只在缺失时补一份默认配置，绝不覆盖用户改过的其它参数；
    # 若用户在管理器设置页自定义了 EFF 呼出快捷键，则只同步 [Hotkeys] gui= 这一行。
    ini_target = plugin_dir / _kd.CONFIG_INI
    if not ports.files.is_file(ini_target):
        ini_source = _models.source_file(ports, root, _kd.CONFIG_INI)
        if ini_source is not None:
            try:
                ports.files.copy(ini_source, ini_target)
                action = f"初始化默认配置 plugin\\{_kd.CONFIG_INI}"
                actions.append(action)
                ports.observe.log(log, action)
            except OSError as exc:
                warnings.append(msg("eff.deploy_failed", error=exc))
    desired_hotkey = str(getattr(config, "eff_hotkey", "") or "").strip()
    if desired_hotkey and ports.files.is_file(ini_target):
        try:
            content = ports.files.read_text(ini_target)
            current_hotkey = _hotkey.read_gui_hotkey(content)
            if current_hotkey.upper() != desired_hotkey.upper():
                updated = _hotkey.apply_gui_hotkey(content, desired_hotkey)
                if updated != content:
                    ports.files.write_text(ini_target, updated)
                    action = f"同步 EFF 唤起快捷键 → {desired_hotkey}"
                    actions.append(action)
                    ports.observe.log(log, action)
        except OSError as exc:
            warnings.append(msg("eff.deploy_failed", error=exc))

    state = _models.build_status(ports, config)
    ok = bool(state.get("installed"))
    message = "" if ok else "；".join(warnings)
    return {
        "ok": ok,
        "actions": actions,
        "warnings": warnings,
        "state": state,
        "message": message,
    }
