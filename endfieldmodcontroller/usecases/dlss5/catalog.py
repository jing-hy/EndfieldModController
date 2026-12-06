# SPDX-License-Identifier: AGPL-3.0-only
"""组件清单与路径计算（**清单与判断，不碰 IO**）。

三个在线组件的清单是依赖页、自检、一键更新**共用的同一份**（拆包前就是），
所以它住在这里，接口层与门面都只是 re-export。
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from ...config import AppConfig
from ...dlss5 import constants as _kd

from . import ports as _ports


@dataclass
class Component:
    key: str
    display: str
    upstream: str
    required: tuple[str, ...]      # 相对 dlss5_dir
    note: str = ""


COMPONENTS: tuple[Component, ...] = (
    Component(
        "reshade_base", "ReShade 底座 (d3d12.dll)", _kd.RESHADE_HOMEPAGE,
        ("d3d12.dll",),
        "官方 Addon 版安装器内嵌 ZIP，直接取 ReShade64.dll 改名成 d3d12.dll；旧版自动备份。",
    ),
    Component(
        "dlss5_feed", "DLSS5-Feeder (dlss5-feed.addon64 + DLSS5_Feed.fx)",
        f"https://github.com/{_kd.FEEDER_REPO}",
        ("dlss5-feed.addon64", "reshade-shaders/Shaders/DLSS5_Feed.fx"),
        "DLSS5 的输入插件。缺了它面板会显示 NGX Hook: 创建0 / 成功NR帧: 0。",
    ),
    Component(
        "immersse", "iMMERSE shader (MartysMods_LAUNCHPAD.fx 等)",
        f"https://github.com/{_kd.IMMERSE_REPO}",
        ("reshade-shaders/Shaders/iMMERSE/MartysMods_LAUNCHPAD.fx",),
        "preset 要求 MartysMods_Launchpad 启用且排在 DLSS5_Feed 上方，否则 DLSS5 不工作。",
    ),
)

BY_KEY: dict[str, Component] = {component.key: component for component in COMPONENTS}


def required_path(config: AppConfig, rel: str) -> Path:
    """组件文件的绝对路径。

    `assets/...` 开头的是**按显卡架构下载的运行库候选**（落在数据根的 assets 下，
    由 `runtime_assets` 的选择逻辑消费）；其余都相对 `runtime\\dlss5`。
    """
    if rel.replace("\\", "/").startswith("assets/"):
        return config.resolve_path(rel)
    return config.dlss5_path / rel


def variant_key(variant: str) -> str:
    return f"dlssnr_{variant}"


def variant_target(ports: _ports.Ports, config: AppConfig, variant: str) -> Path:
    """变体落点：`assets\\nvngx\\nvngx_dlssnr.<variant>.dll`（裸 dll，当下载候选）。"""
    root = ports.runtime.group_root(config, "nvngx") or ports.runtime.resolve_path(
        config, "assets/nvngx")
    return Path(root) / f"nvngx_dlssnr.{variant}.dll"


def dlssnr_variant_component(ports: _ports.Ports) -> Component | None:
    """按**本机显卡架构**给出"可选优化运行库"组件；这台机器用不上就返回 None。

    只对**下载能得到更贴合版本**的机器显示：
      * 40 系（sm_89）→ `rtx40`（随包给的是 `sf`，能用但非最优）；
      * 50/30/20 系 → None（随包那份就是该架构的首选，没有更好的可下）。
    """
    try:
        sm = ports.runtime.best_sm()
    except Exception:  # noqa: BLE001
        return None
    if sm != 89:
        return None
    return Component(
        variant_key("rtx40"),
        "DLSS NR 运行库 · RTX 40 优化版（可选）",
        f"https://github.com/{_kd.RHI_REPO}",
        ("assets/nvngx/nvngx_dlssnr.rtx40.dll",),
        "把神经渲染内核重定向到 Ada(sm_89) 的那一版，比随包的通用版更贴合 40 系；"
        "不装也能正常用（随包版含 sm_89）,装了一键启动会自动切到它。",
    )


def component_or_none(key: str) -> Component | None:
    return BY_KEY.get(key)
