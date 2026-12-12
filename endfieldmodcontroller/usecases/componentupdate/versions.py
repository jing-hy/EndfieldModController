# SPDX-License-Identifier: AGPL-3.0-only
"""组件版本汇总口径（**判断 + 汇总，不碰 IO**）。

`component_versions()` 的返回是依赖页 / 版本表比对 / 检查更新 / 崩溃包共用的**同一份**
契约 —— 改字段等于改前端与诊断包，别顺手动。

Lite 过滤口径也在这里：Lite 不含 ReShade ⇒ 那些键在本版本里**不存在**（不是"该更新"）。
"""
from __future__ import annotations

from typing import Any

from ...config import AppConfig
from ...componentupdate import constants as _kd

from . import ports as _ports


def component_versions(ports: _ports.Ports, config: AppConfig) -> dict[str, Any]:
    """当前各组件的版本 / 存在性，供 UI 显示。"""
    dlss5_dir = config.dlss5_path
    dll = config.dlss5_dll_path
    versions: dict[str, Any] = {
        "reshade": {
            "name": "ReShade 底座 (d3d12.dll)",
            "path": str(dll),
            "version": ports.versions.file_version(dll) if ports.files.is_file(dll) else "",
            "exists": ports.files.is_file(dll),
            "size": dll.stat().st_size if dll.is_file() else 0,
        },
        "dlss5_addon": {
            "name": "RenoDX DLSS5 插件",
            "version": ports.versions.version_from_filename(dlss5_dir, "renodx-dlss5"),
            "exists": any(dlss5_dir.glob("renodx-dlss5*.addon64")),
        },
        "enhancer": {
            "name": "第一人称插件 (Enhancer)",
            "exists": config.dlss5_enhancer_addon_path.is_file(),
            "path": str(config.dlss5_enhancer_addon_path),
        },
        "feed": {
            "name": "DLSS5-Feeder",
            "exists": (dlss5_dir / "dlss5-feed.addon64").is_file(),
        },
        "shaders": {
            "name": "reshade-shaders",
            "exists": (dlss5_dir / "reshade-shaders" / "Shaders").is_dir(),
        },
        "nvngx": {
            "name": "DLSS 运行库 (nvngx)",
            "dlss": (dlss5_dir / "nvngx_dlss.dll").stat().st_size if (dlss5_dir / "nvngx_dlss.dll").is_file() else 0,
            "dlssnr": (dlss5_dir / "nvngx_dlssnr.dll").stat().st_size if (dlss5_dir / "nvngx_dlssnr.dll").is_file() else 0,
            # 本机在用哪个变体 + 本机架构：运行库现在是**按显卡架构自动选**的，
            # 光看字节数说明不了"对不对"—— 这一行才是判据。
            "variant": ports.versions.dlssnr_variant_tag(config),
        },
        "xxmi": ports.versions.xxmi_versions(config),
        "secondary_motion": {
            "name": "乳摇插件 (SecondaryMotion)",
            "version": ports.versions.sbm_local_version(config),
            "path": str(config.secondary_motion_exe or ""),
            "exists": bool(config.secondary_motion_exe),
            "repository": f"https://github.com/{_kd.SBM_REPO}",
        },
        "poser": {
            "name": "Endfield Poser (摆姿 / MMD 播放)",
            "version": ports.versions.poser_local_version(config),
            "path": str(config.poser_path),
            "exists": ((config.poser_path / "plugin" / "poser.dll").is_file()
                       or (config.poser_path / "poser.dll").is_file()),
            "repository": "https://github.com/OedoSoldier/Endfield-Poser",
            "license": "AGPL-3.0",
        },
        "rabbitfx": {
            "name": "EFMI RabbitFX（前置）",
            # ⚠️ 它**不装游戏目录**，落点是 `<Mod 库>/_deps/RabbitFX`（随包展开）。
            # 版本号从 ini 首页那行注释读；读不到就报空 = "不知道版本"，不拿文件大小顶替。
            "version": ports.versions.rabbitfx_local_version(config),
            "path": str(ports.versions.rabbitfx_install_dir(config)),
            "exists": ports.versions.rabbitfx_local_version(config) != "",
            "repository": "https://gamebanana.com/mods/651557",
            "license": "CC BY-NC-ND 4.0",
        },
        "jiggle_efmi": {
            "name": "EndfieldJiggle (触摸形变)",
            "version": ports.versions.jiggle_local_version(config),
            # ⚠️ 2026-10-19：它已经改成 **Mod 库里的普通辅助 Mod**（不再是"铺进 EFMI\Mods"），
            # 所以"在不在"= 本地能读到版本号（库里那份的 sidecar / 载荷 version.txt）。
            "path": str(ports.versions.jiggle_mod_dir(config)),
            "exists": ports.versions.jiggle_local_version(config) != "",
            "repository": f"https://github.com/{_kd.JIGGLE_REPO}",
            "license": "GPL-3.0-only",
        },
    }
    if ports.environment.is_lite():
        # Lite 不含 ReShade 链路 ⇒ 这些组件在本版本里**不存在**，返回里不列
        #（依赖页 / 版本表比对 / 检查更新都读这一份，不列就不会去碰它们）。
        for key in _kd.RESHADE_VERSION_KEYS:
            versions.pop(key, None)
    return versions