# SPDX-License-Identifier: AGPL-3.0-only
"""依赖页报告、预演结果、VC++ 运行库结论（**判断 + 拼结构，不碰 IO**）。

`builtin_report` 的字段是依赖页的契约（`display / source / install_dir / present /
required / needed / status / version / enabled`），改字段等于改前端，别顺手动。
"""
from __future__ import annotations

from ...builtin import constants as _kd
from ...config import AppConfig
from ...messages import msg

from . import catalog as _catalog
from . import ports as _ports


def vc_runtime_state(ports: _ports.Ports) -> tuple[bool, str]:
    """(缺不缺或过旧, 版本摘要)。**读不到就当"不缺"** —— 别让检查本身变成故障。"""
    try:
        found = ports.vc_runtime.missing_versions()
        missing = any(v.get("missing") or v.get("outdated") for v in found.values())
        return missing, ports.vc_runtime.summary(found)
    except Exception:  # noqa: BLE001
        return False, ""


def vc_runtime_result(ports: _ports.Ports) -> _catalog.BuiltinResult:
    """VC++ 运行库这条**不是组件**：缺了或过旧要走微软安装器，所以只报"要不要装"。"""
    missing, summary = vc_runtime_state(ports)
    if missing:
        found = ports.vc_runtime.missing_versions()
        mine = [n for n, v in found.items() if v.get("missing") or v.get("outdated")]
        need_hint = "运行库" if ports.launcher.is_lite() else "ReShade 与插件"
        return _catalog.BuiltinResult(
            key=_kd.VC_RUNTIME_KEY, status="needs_install",
            message=f"缺少或过旧 {'、'.join(mine)} —— {need_hint}需要它，建议安装（微软官方）",
            version=summary, path=ports.vc_runtime.url(),
        )
    return _catalog.BuiltinResult(key=_kd.VC_RUNTIME_KEY, status="present",
                                  message="present", version=summary)


def builtin_report(ports: _ports.Ports, config: AppConfig) -> dict[str, dict]:
    # ★ 报的是**用户指向的那份**（`xxmi_target_root`）：他指定了外部 XXMI 时，
    #   依赖页必须显示那一份的路径与版本 —— 否则又会变成"更新完了还是旧版"
    #   （反馈者现场：内置副本 v2.4.7 已装好，而他用的 `D:\\XXMI` 还是 2.4.1）。
    xxmi_root, external = _catalog.xxmi_target_root(ports, config)
    vc_missing, vc_summary = vc_runtime_state(ports)
    efmi_root = _catalog.efmi_target_root(ports, config, xxmi_root, external=external)
    xxmi_exe = ports.targets.find_xxmi_exe(xxmi_root)
    xxmi_marker = ports.files.read_marker(xxmi_root)
    efmi_marker = ports.files.read_marker(efmi_root)
    libs_root = xxmi_root / "Resources" / "Packages" / "XXMI"
    libs_present = ports.files.is_file(libs_root / "d3d11.dll")
    efmi_present = ports.files.is_file(efmi_root / "Core" / "EFMI" / "main.ini")
    eff_present = (ports.files.is_file(config.eff_path / "plugin" / "eff.dll")
                   or ports.files.is_file(config.eff_path / "eff.dll"))
    poser_present = (ports.files.is_file(config.poser_path / "plugin" / "poser.dll")
                     or ports.files.is_file(config.poser_path / "poser.dll"))
    builtin_required = bool(config.use_builtin_runtime)
    return {
        # VC++ 运行库（2026-10-05 加）：**系统组件**，装法与我们自己的包不同
        # （跑微软官方安装器），所以带 `system_component=True` 让前端认出来。
        _kd.VC_RUNTIME_KEY: {
            "display": "VC++ 运行库（系统组件）",
            "source": "system",
            "system_component": True,
            "install_dir": str(ports.vc_runtime.system32_dir()),
            "present": not vc_missing,
            "required": False,
            "needed": True,
            "status": "已安装" if not vc_missing else "缺失",
            "version": vc_summary,
            "enabled": True,
        },
        "XXMI": {
            "display": _catalog.BY_KEY["XXMI"].display,
            "source": "builtin",
            "install_dir": str(xxmi_root),
            "present": xxmi_exe is not None,
            "required": builtin_required,
            "needed": builtin_required,
            "status": "已安装" if xxmi_exe is not None else ("缺失" if builtin_required else "无需"),
            "version": xxmi_marker.get("version", ""),
            "enabled": builtin_required,
            # 你指定了外部那份时，把"更新会打到哪里"写在行上（2026-10-16）
            "external": external,
            "note": (msg("builtin.xxmi_external_update_note", root=xxmi_root)
                     if external else ""),
        },
        "XXMI-Libs": {
            "display": _catalog.BY_KEY["XXMI-Libs"].display,
            "source": "builtin",
            "install_dir": str(libs_root),
            "present": libs_present,
            "required": builtin_required,
            "needed": builtin_required,
            "status": "已安装" if libs_present else ("缺失" if builtin_required else "无需"),
            "version": ports.files.read_marker(libs_root).get("version", ""),
            "enabled": builtin_required,
        },
        "EFMI": {
            "display": _catalog.BY_KEY["EFMI"].display,
            "source": "builtin",
            "install_dir": str(efmi_root),
            "present": efmi_present,
            "required": builtin_required,
            "needed": builtin_required,
            "status": "已安装" if efmi_present else ("缺失" if builtin_required else "无需"),
            "version": efmi_marker.get("version", ""),
            "enabled": builtin_required,
        },
        "EFF": {
            "display": _catalog.BY_KEY["EFF"].display,
            "source": "builtin",
            "install_dir": str(config.eff_path),
            "present": eff_present,
            "required": bool(getattr(config, "eff_injection", True)),
            "needed": bool(getattr(config, "eff_injection", True)),
            "status": ("已安装" if eff_present
                       else ("缺失" if getattr(config, "eff_injection", True) else "无需")),
            "version": ports.files.read_marker(config.eff_path).get("version", ""),
            "enabled": bool(getattr(config, "eff_injection", True)),
            "note": msg("component.eff_note"),
        },
        "Poser": {
            "display": _catalog.BY_KEY["Poser"].display,
            "source": "builtin",
            "install_dir": str(config.poser_path),
            "present": poser_present,
            # Poser 是可选的第四方插件（AGPL-3.0，不随包分发）：缺失只影响它自己，
            # 所以 required=False —— 但开关开着时 needed=True，一键启动会去补。
            "required": False,
            "needed": bool(config.poser_injection),
            "status": ("已安装" if poser_present
                       else ("缺失" if config.poser_injection else "无需")),
            "version": ports.files.read_marker(config.poser_path).get("version", ""),
            "enabled": bool(config.poser_injection),
        },
    }


def dry_run_results(ports: _ports.Ports, config: AppConfig) -> list[_catalog.BuiltinResult]:
    """预演：只读报告，**不动任何文件**（依赖页「检查并补齐」先看一眼要用）。"""
    report = builtin_report(ports, config)
    results: list[_catalog.BuiltinResult] = []
    for key, item in report.items():
        results.append(_catalog.BuiltinResult(
            key=key,
            status="up_to_date" if item.get("present") else "missing",
            message="present" if item.get("present") else "not installed",
            version=str(item.get("version") or ""),
            path=str(item.get("install_dir") or ""),
        ))
    return results