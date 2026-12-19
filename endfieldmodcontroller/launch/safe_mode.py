# SPDX-License-Identifier: AGPL-3.0-only
"""反作弊安全模式与 d3d12 代理切换（原状记忆 + 还原）。"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Any

from .. import reshade_integration
from ..config import AppConfig
from ..messages import msg

from . import errors as _errors
from . import fs as _fs
from . import spawn as _spawn
from . import xxmi_config as _xxmi_config

def enable_anti_cheat_safe_mode(config: AppConfig) -> dict[str, Any]:
    """Move ReShade out of the game directory and inject it through XXMI instead.

    This is intentionally explicit and reversible.  It removes only
    EndfieldModController's integration files, renames the game-directory ReShade
    proxies to ``*.endfieldmodcontroller.disabled``, copies the existing ReShade DLL to
    ``runtime/reshade/ReShade64.dll`` when possible, and switches the launch mode
    to ``xxmi_extra`` so XXMI injects ReShade at process start.
    """
    actions: list[str] = []
    warnings: list[str] = []

    removed = reshade_integration.remove_existing_reshade(config)
    actions.extend(f"removed {item}" for item in removed.get("removed", []))
    actions.extend(f"restored {item}" for item in removed.get("restored", []))

    info = reshade_integration.detect_existing_reshade(config)
    adopted_ok = False
    if info is not None:
        try:
            adopted = reshade_integration.adopt_game_reshade_dll(config, info)
            config.reshade_dll = config.store_path(adopted["target"])
            config.save()
            adopted_ok = True
            actions.append(f"adopted ReShade 6.x from {adopted['source']}")
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"复制游戏目录 ReShade 失败: {exc}")
        if adopted_ok:
            try:
                disabled = reshade_integration.disable_game_reshade_proxies(config, info)
                for entry in disabled.get("disabled", []):
                    actions.append(f"disabled {entry['original']} -> {entry['disabled']}")
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"重命名游戏目录 ReShade 代理失败: {exc}")
        else:
            warnings.append("未能从游戏目录复制 ReShade，已保留 dxgi.dll / d3d12.dll 原样。请手动准备 ReShade 6.8 Addon 后再试。")
    else:
        warnings.append("未检测到游戏目录 ReShade，跳过复制和代理重命名。")

    if not config.reshade_dll_path or not config.reshade_dll_path.is_file():
        try:
            from .. import reshade
            downloaded = reshade.download_reshade(config.reshade_runtime_path)
            config.reshade_dll = config.store_path(downloaded["dll"])
            config.save()
            actions.append(f"downloaded ReShade {downloaded['version']}")
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"下载 ReShade 6.8 Addon 失败: {exc}")

    # 记下"进安全模式之前的注入方式"（U4：还原时恢复它，而不是硬写 external）
    _remember_injection(config)
    config.reshade_injection = "xxmi_extra"
    config.save()
    try:
        extra = _xxmi_config.configure_xxmi_extra_libraries(config)
        actions.append(f"XXMI extra_libraries -> {extra.get('extra_libraries')}")
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"配置 XXMI extra_libraries 失败: {exc}")

    return {
        "ok": not warnings,
        "actions": actions,
        "warnings": warnings,
        "safe_mode": True,
        "reshade_injection": config.reshade_injection,
        "reshade_dll": str(config.reshade_dll_path or ""),
    }


def restore_global_reshade_elevated(config: AppConfig) -> dict[str, Any]:
    program_data = os.environ.get("ProgramData", r"C:\ProgramData")
    apps = Path(program_data) / "ReShade" / "ReShadeApps.ini"
    backup = Path(str(apps) + ".endfieldmodcontroller.bak")
    if not backup.is_file():
        return {"ok": True, "restored": []}
    script = config.runtime_path / "restore_global_reshade.cmd"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(
        "@echo off" + chr(10)
        + "setlocal" + chr(10)
        + "set \"APPS=%ProgramData%\\ReShade\\ReShadeApps.ini\"" + chr(10)
        + "if exist \"%APPS%.endfieldmodcontroller.bak\" copy /Y \"%APPS%.endfieldmodcontroller.bak\" \"%APPS%\" >nul" + chr(10)
        + "endlocal" + chr(10),
        encoding="utf-8",
    )
    _spawn._spawn_elevated(config, str(script), str(script.parent), show_window=0)
    return {"ok": True, "restored": [str(apps)]}


_INJECTION_PREV_KEY = "prev_reshade_injection"


def _remember_injection(config: AppConfig) -> None:
    """把当前的 `reshade_injection` 记进 safe_mode / d3d12 两份 manifest（存在哪份就记哪份）。"""
    current = str(getattr(config, "reshade_injection", "") or "")
    for reader, writer in (
        (reshade_integration._read_safe_mode_manifest, reshade_integration._write_safe_mode_manifest),
        (reshade_integration._read_d3d12_swap_manifest, reshade_integration._write_d3d12_swap_manifest),
    ):
        try:
            data = reader(config)
            if not data:
                continue          # 这份 manifest 还没建（这次不是走那条路）
            data.setdefault(_INJECTION_PREV_KEY, current)
            writer(config, data)
        except Exception:  # noqa: BLE001 —— 记录失败不该挡住安全模式本身
            pass


def _recall_injection(config: AppConfig, *, default: str) -> str:
    """读回"进模式之前的注入方式"；没有记录就返回 `default`（与旧行为一致）。"""
    for reader in (reshade_integration._read_safe_mode_manifest,
                   reshade_integration._read_d3d12_swap_manifest):
        try:
            value = str((reader(config) or {}).get(_INJECTION_PREV_KEY) or "").strip()
        except Exception:  # noqa: BLE001
            value = ""
        if value:
            return value
    return default


def restore_anti_cheat_safe_mode(config: AppConfig) -> dict[str, Any]:
    actions: list[str] = []
    warnings: list[str] = []
    # ⚠️ **必须在 `clear_safe_mode_manifest` 之前读**（它会把 manifest 删掉）
    prev_injection = _recall_injection(config, default="external")
    restored = reshade_integration.restore_game_reshade_proxies(config)
    actions.extend(f"restored {item}" for item in restored.get("restored", []))
    warnings.extend(restored.get("errors", []))
    launcher_exe = config.xxmi_launcher_path
    cfg_path = reshade_integration.xxmi_config_path(launcher_exe) if launcher_exe else None
    bak_path = cfg_path.with_suffix(cfg_path.suffix + ".mc.bak") if cfg_path else None
    if bak_path is not None and bak_path.is_file():
        xxmi = _xxmi_config.restore_xxmi_extra_libraries(config)
        if xxmi.get("ok"):
            actions.append(f"restored {xxmi.get('config_path')}")
        else:
            warnings.append(str(xxmi.get("message")))
    reshade_integration.clear_safe_mode_manifest(config)
    global_restore = restore_global_reshade_elevated(config)
    actions.extend(f"restored global ReShade apps: {item}" for item in global_restore.get("restored", []))
    if not global_restore.get("ok", True):
        warnings.append(str(global_restore.get("message") or "restore global ReShade apps failed"))
    config.reshade_injection = prev_injection
    config.save()
    actions.append(f"注入方式恢复为 {prev_injection}")
    return {"ok": not warnings, "actions": actions, "warnings": warnings}


def enable_d3d12_proxy_mode(config: AppConfig) -> dict[str, Any]:
    """Use the game-directory ReShade as ``d3d12.dll`` and hide ``dxgi.dll``.

    This matches the common Endfield workaround: the game dynamically loads
    ``d3d12.dll`` even in its DX11 mode, while the anti-cheat message specifically
    complains about the ``dxgi`` module name.
    """
    actions: list[str] = []
    warnings: list[str] = []

    if reshade_integration.safe_mode_active(config):
        restored = restore_anti_cheat_safe_mode(config)
        actions.extend(restored.get("actions", []))
        warnings.extend(restored.get("warnings", []))

    info = reshade_integration.detect_existing_reshade(config)
    if info is None:
        raise _errors.LaunchError(msg("launch.no_game_reshade_dxgi"))
    try:
        swapped = reshade_integration.swap_dxgi_to_d3d12(config, info)
        actions.append(f"disabled {swapped.get('disabled_dxgi')}")
        actions.append(f"kept ReShade d3d12 proxy: {swapped.get('d3d12')}")
    except Exception as exc:  # noqa: BLE001
        raise _errors.LaunchError(msg("launch.dxgi_switch_failed", error=exc)) from exc

    # 同上（U4）：切 d3d12 代理模式之前先把原注入方式记下来
    _remember_injection(config)
    config.reshade_injection = "none"
    config.save()

    try:
        integration = reshade_integration.deploy_existing_reshade(config, controller_dir=config.controller_dir)
        actions.extend(f"deployed {entry['path']}" for entry in integration.get("files", []))
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"写入游戏目录 ReShade 集成文件失败: {exc}")

    return {
        "ok": not warnings,
        "actions": actions,
        "warnings": warnings,
        "d3d12_proxy_mode": True,
        "reshade_injection": config.reshade_injection,
    }


def restore_d3d12_proxy_mode(config: AppConfig) -> dict[str, Any]:
    actions: list[str] = []
    warnings: list[str] = []
    # 同 U4：读回"进这个模式之前的注入方式"（在 dxgi 还原把 manifest 用掉之前读）
    prev_injection = _recall_injection(config, default="external")
    restored = reshade_integration.restore_dxgi_from_d3d12(config)
    actions.extend(restored.get("actions", []))
    warnings.extend(restored.get("errors", []))
    removed = reshade_integration.remove_existing_reshade(config)
    actions.extend(f"removed {item}" for item in removed.get("removed", []))
    actions.extend(f"restored {item}" for item in removed.get("restored", []))
    launcher_exe = config.xxmi_launcher_path
    cfg_path = reshade_integration.xxmi_config_path(launcher_exe) if launcher_exe else None
    bak_path = cfg_path.with_suffix(cfg_path.suffix + ".mc.bak") if cfg_path else None
    if bak_path is not None and bak_path.is_file():
        xxmi = _xxmi_config.restore_xxmi_extra_libraries(config)
        if xxmi.get("ok"):
            actions.append(f"restored {xxmi.get('config_path')}")
        else:
            warnings.append(str(xxmi.get("message")))
    global_restore = restore_global_reshade_elevated(config)
    actions.extend(f"restored global ReShade apps: {item}" for item in global_restore.get("restored", []))
    if not global_restore.get("ok", True):
        warnings.append(str(global_restore.get("message") or "restore global ReShade apps failed"))
    config.reshade_injection = prev_injection
    config.save()
    actions.append(f"注入方式恢复为 {prev_injection}")
    return {"ok": not warnings, "actions": actions, "warnings": warnings}


def _set_d3dx_loader_target(d3dx_ini: Path, target: str) -> bool:
    """Keep [Loader] target pointing at the real Endfield executable.

    The injected EFMI d3d11.dll validates this value against the process it was
    loaded into.  Updating it outside the loader hot path avoids the old
    QueryFullProcessImageName stall while still making moved installations work.
    """
    if not d3dx_ini.is_file() or not target:
        return False
    lines = d3dx_ini.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[str] = []
    in_loader = False
    replaced = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_loader = stripped.lower() == "[loader]"
        if in_loader and stripped.lower().startswith("target") and "=" in stripped and not replaced:
            out.append(f"target = {target}")
            replaced = True
            continue
        out.append(line)
    if not replaced:
        try:
            index = next(i for i, line in enumerate(out) if line.strip().lower() == "[loader]")
        except StopIteration:
            return False
        out.insert(index + 1, f"target = {target}")
    _fs._write_ini_atomic(d3dx_ini, chr(10).join(out) + chr(10))
    return True
