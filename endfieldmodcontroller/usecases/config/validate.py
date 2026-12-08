# SPDX-License-Identifier: AGPL-3.0-only
"""配置校验：路径填了却找不到、把 staging 指进 Mod 库 —— 这两类必须拦在启动前。

为什么单列（2026-12-08 v2 重构 · 卡「配置与路径」）：校验是「启动前最后一道判断」，与
加载顺序、迁移规则混在一起时，最容易被顺手加一条进去而没人知道它拦的是什么。现在这里的
每条都对应一次真实事故，注释写清了「为什么是它」。
"""
from __future__ import annotations

from typing import Any

from .paths import (
    efmi_dll_path,
    migoto_loader_path,
    official_launcher_path,
    reshade_dll_path,
    xxmi_launcher_path,
)


def validate(ports: Any, config: Any) -> list[str]:
    """返回拦住启动的问题清单（空 = 通过）。

    判据只有四条路径 + 一条硬规则（staging 不许与库重叠）。注意 Lite 版：
    **Lite 根本不含 ReShade**（`edition.is_lite()` ⇒ 一个底座都不注入），可配置里
    `reshade_dll` 往往还留着默认值 ⇒ 这条校验必然失败、直接把启动拦掉。这不是「文件缺了
    要补」，是「这一版不要它」⇒ 跳过。

    ⚠️ **绝不允许 staging 与 Mod 库重叠**（用户 2026-10-01 硬规则：「任何情况都不要动
    用户的 mod 库」）。清理 staging 是无条件 rmtree，一旦两者相同/互相嵌套，就是把用户的
    Mod 全删掉 —— 一条外部反馈正是这么丢的库。
    """
    problems: list[str] = []
    if config.xxmi_launcher and not ports.files.is_file(xxmi_launcher_path(ports, config)):
        problems.append(f"XXMI Launcher not found: {config.xxmi_launcher}")
    if config.game_exe and not ports.files.is_file(config.game_exe_path):
        problems.append(f"Game executable not found: {config.game_exe}")
    if config.migoto_loader and not ports.files.is_file(migoto_loader_path(config)):
        problems.append(f"3DMigoto loader not found: {config.migoto_loader}")
    if config.official_launcher and not ports.files.is_file(official_launcher_path(config)):
        problems.append(f"Official launcher not found: {config.official_launcher}")
    # ★★ 2026-11-28（Lite 版实测：`launch failed: ReShade DLL not found: runtime/dlss5/d3d12.dll`）：
    #   **Lite 版根本不含 ReShade**，可配置里 `reshade_dll` 往往还留着默认值 ⇒ 这条校验必然失败、
    #   直接把启动拦掉。这不是「文件缺了要补」，是「这一版不要它」⇒ 跳过。
    if not ports.environment.is_lite() and config.reshade_dll:
        if not ports.files.is_file(reshade_dll_path(ports, config)):
            problems.append(f"ReShade DLL not found: {config.reshade_dll}")
    conflict = ports.files.library_conflict(config.library_path, config.staging_mods_path)
    if conflict:
        problems.append(
            f"Staging Mods 目录与 Mod 库重叠：{conflict}；"
            f"请把 staging 改到 Mod 库之外（默认的内置 XXMI 目录是安全的）"
        )
    return problems

