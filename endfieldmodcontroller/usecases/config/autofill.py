# SPDX-License-Identifier: AGPL-3.0-only
"""把「留空 = 自动」的字段补齐（浅探测 / 深探测两条路）。

为什么要分浅深（2026-10-01 实测定位）：默认的 `deep=True` 会扫遍所有盘符找 XXMI / 乳摇 /
官方启动器 / migoto loader —— 实测这一行让「config 已存在」的加载路径多花 **6.93 秒**，
窗口要等到 9.8 秒才可见；而从零分支（没有 config）反而是快的，正好造成「从零启动慢、
之后快」的错觉。所以**加载路径一律 deep=False**（只查内嵌/相对路径，毫秒级），全盘探测交给
后台预热线程（它走 deep=True，与这里同一套探测）。

另一条硬规则：**Lite 版不回填 ReShade 侧字段**（两版共用同一份 config.json，不替用户写）。

2026-12-08 v2 重构 · 卡「配置与路径」：从 config.py 原样搬出，顺序不变。
"""
from __future__ import annotations

from dataclasses import MISSING, fields
from typing import Any

from ...config_defaults import DATA_ROOT_RELATIVE_FIELDS
from . import staging as _staging


def autofill(ports: Any, config: Any, *, deep: bool = True) -> list[str]:
    """把留空的关键路径按**内嵌组件**补齐（优先相对路径），返回被填的字段名。

    `deep=False` 时**只查内嵌/相对路径**（毫秒级），跳过所有全盘扫描 ——
    启动时用它，界面才不会被「扫遍所有盘符找 XXMI/migoto」拖住
    （2026-10-01 改：加载页要尽早出现）。全盘探测由后台预热线程补做。
    """
    filled: list[str] = []

    # ① XXMI Launcher：优先工作区内嵌那份（写相对路径）
    if not config.xxmi_launcher.strip():
        builtin = config.builtin_runtime_path / "XXMI" / "Resources" / "Bin" / "XXMI Launcher.exe"
        if ports.files.is_file(builtin):
            config.xxmi_launcher = "runtime/builtin/XXMI/Resources/Bin/XXMI Launcher.exe"
            filled.append("xxmi_launcher")
        elif deep:
            guess = ports.detect.xxmi_launcher()
            if guess:
                config.xxmi_launcher = guess
                filled.append("xxmi_launcher")

    # ①b 中转 Mod 目录**永远跟着"本次真正生效的那个 EFMI"走**（方向双向，2026-12-13）。
    #
    #     这里以前是「内置 → 外部」单向跟随，而且只认 `<XXMI>\EFMI\d3d11.dll`：
    #       * 用户把「使用内置」打开后，启动切到内置、中转却还钉在外部 EFMI 的 Mods
    #         ⇒ Mod 铺进去一个都不显示（诊断包 capture-20261209-180815）；
    #       * EFMI 单独装在 XXMI 树外（`importer_folder=D:/EFMI`）时那条判据找不到，
    #         于是又反向错位。
    #     现在判据只有一处（`usecases/config/staging.py`）：中转 = 生效 EFMI 的 `Mods`。
    #     用户显式填的外部路径**直接覆盖**（产品口径：内置/外部只能二选一，不允许混用）。
    aligned = _staging.align_staging(ports, config)
    if aligned.get("changed"):
        filled.append("staging_mods_dir")

    # ② 乳摇工具：优先工作区内嵌那份
    if not config.secondary_motion_dir.strip():
        builtin_sbm = config.runtime_path / "secondary_motion" / "SecondaryMotion" / "SecondaryMotion.Manager.exe"
        if ports.files.is_file(builtin_sbm):
            config.secondary_motion_dir = "runtime/secondary_motion"
            filled.append("secondary_motion_dir")
        elif deep:
            guess = ports.detect.secondary_motion_install()
            if guess:
                config.secondary_motion_dir = guess
                filled.append("secondary_motion_dir")

    # ③ Endfield Poser 安装包：默认落在 runtime/poser（由依赖页/一键启动下载）
    if not config.poser_dir.strip():
        if ports.files.is_file(config.runtime_path / "poser" / "tools" / "deploy.ps1"):
            config.poser_dir = "runtime/poser"
            filled.append("poser_dir")

    # ③-b EFF 安装包：默认落在 runtime/eff（由依赖页/一键启动下载）
    if not config.eff_dir.strip():
        if ports.files.is_file(config.runtime_path / "eff" / "plugin" / "eff.dll"):
            config.eff_dir = "runtime/eff"
            filled.append("eff_dir")

    # ④ DLSS5 底座 DLL：永远指向内嵌 dlss5
    # Lite 跳过：这是 ReShade 侧的回填，两版共用同一份 config.json，不替用户写。
    if not ports.environment.is_lite() and not config.reshade_dll.strip():
        candidate = config.dlss5_path / "d3d12.dll"
        if ports.files.is_file(candidate):
            config.reshade_dll = "runtime/dlss5/d3d12.dll"
            filled.append("reshade_dll")

    # ⑤ 官方启动器 / 3DMigoto loader：自动探测（搜不到就留空，由调用方提示手填）
    if deep and not config.official_launcher.strip():
        guess = ports.detect.official_launcher()
        if guess:
            config.official_launcher = guess
            filled.append("official_launcher")
    if deep and not config.migoto_loader.strip():
        guess = ports.detect.migoto_loader()
        if guess:
            config.migoto_loader = guess
            filled.append("migoto_loader")
    return filled


def normalize_blank_paths(config: Any) -> list[str]:
    """把「留空 = 自动」的路径字段补回默认值，返回被回填的字段名。

    设置页里这些框**可以自己填、也可以留空**（用户 2026-10-02：「全部放开吧」）。
    但「留空」不能真的存成空串：`resolve_path("")` 会解析成**数据根本身**
    （`dlss5_dir` 一空，`dlss5_path` 就变成数据根，DLSS5 直接失效）。所以每次
    加载/保存都按 dataclass 的默认值回填：
      * `library_dir` / `runtime_dir` / `dlss5_dir` / `staging_mods_dir` 这类**有默认值**
        的 → 填回默认（`library` / `runtime` / `runtime/dlss5` …）；
      * `xxmi_launcher` / `reshade_dll` / `secondary_motion_dir` / `poser_dir` 默认就是空
        → 保持空，由 `autofill()` 或各组件自己的探测去补（真正的「自动」）。
    """
    defaults: dict[str, str] = {}
    for item in fields(config):
        if item.name.startswith("_") or item.default is MISSING:
            continue
        if isinstance(item.default, str):
            defaults[item.name] = item.default
    filled: list[str] = []
    for name in DATA_ROOT_RELATIVE_FIELDS:
        if str(getattr(config, name, "") or "").strip():
            continue
        default = defaults.get(name, "")
        if default:
            setattr(config, name, default)
            filled.append(name)
    return filled

