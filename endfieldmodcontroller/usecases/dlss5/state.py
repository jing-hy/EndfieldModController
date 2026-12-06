# SPDX-License-Identifier: AGPL-3.0-only
"""组件状态：逐项在位情况、依赖页报告、可下载文件名（**判断，不碰 IO**）。

依赖页/自检/一键更新读的是同一份判据 —— 这里改口径，三处一起变，这是有意的。
"""
from __future__ import annotations

from typing import Any

from ...config import AppConfig

from . import catalog as _catalog
from . import ports as _ports


def component_state(ports: _ports.Ports, config: AppConfig,
                    component: _catalog.Component) -> dict[str, Any]:
    missing = [rel for rel in component.required
               if not ports.files.is_file(_catalog.required_path(config, rel))]
    marker = ports.files.read_marker(config).get(component.key) or {}
    optional = component.key.startswith("dlssnr_")
    return {
        "display": component.display,
        "source": component.upstream,
        "install_dir": str(config.dlss5_path),
        "present": not missing,
        "required": component.key in {"reshade_base", "dlss5_feed", "immersse"},
        # ⚠️ **可选的运行库变体不算"必须补"**：它缺失是正常状态（随包那份已经覆盖本机
        # 架构），所以 `needed` 固定 False —— 自检与「一键更新全部」都不会去下这 ~110 MB。
        "needed": False if optional else bool(missing),
        "status": ("未安装（可选）" if optional and missing
                   else ("已安装" if not missing else f"缺失 {len(missing)} 个文件")),
        "version": str(marker.get("version") or ""),
        "enabled": True,
        "optional": optional,
        "missing": missing,
        "note": component.note,
    }


def component_report(ports: _ports.Ports, config: AppConfig) -> dict[str, dict[str, Any]]:
    """依赖页用：每个在线组件的在位状态（含**按本机显卡**决定的可选运行库变体）。"""
    # Lite 不含 ReShade：三个在线组件全是 ReShade / DLSS5 侧的，依赖页不该列它们。
    if ports.environment.is_lite():
        return {}
    report = {component.key: component_state(ports, config, component)
              for component in _catalog.COMPONENTS}
    optional = _catalog.dlssnr_variant_component(ports)
    if optional is not None:
        report[optional.key] = component_state(ports, config, optional)
    return report


def downloadable_file_names(ports: _ports.Ports) -> set[str]:
    """**有公开上游、能联网下载补齐**的那些文件名（小写 basename）。

    用途：判断"某个缺失文件是不是能靠下载补上"。用户 2026-10-04 实测「自动修复
    还是有一个修不好」，日志里是：
        `repair: WARN 初始化: dlss5:d3d12.dll: 缺失且找不到素材来源: d3d12.dll`
        `repair: WARN 初始化: dlss5:dlss5-feed.addon64: 缺失且找不到素材来源: dlss5-feed.addon64`
    而这两个文件**上游都有**（ReShade 官网 / DLSS5-Feeder 仓库）——
    只是"自动修复"这条路只找本地随包素材、不联网。用户的要求是：
    「**要是缺下载，应该跳转到依赖进行下载**」⇒ 需要先能**识别**出"这是缺下载"，
    再引导到依赖页（那边有完整的下载链路 + 进度 + 线路切换）。
    """
    # Lite 不含 ReShade：这些文件名不归本版本管（判据也别把用户引到依赖页去下它们）。
    if ports.environment.is_lite():
        return set()
    names: set[str] = set()
    for component in _catalog.COMPONENTS:
        for relative in component.required:
            names.add(relative.replace("\\", "/").rsplit("/", 1)[-1].lower())
    return names
