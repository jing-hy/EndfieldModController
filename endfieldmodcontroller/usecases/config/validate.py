# SPDX-License-Identifier: AGPL-3.0-only
"""配置校验：路径填了却找不到、把 staging 指进 Mod 库 —— 这两类必须拦在启动前。

为什么单列（2026-12-08 v2 重构 · 卡「配置与路径」）：校验是「启动前最后一道判断」，与
加载顺序、迁移规则混在一起时，最容易被顺手加一条进去而没人知道它拦的是什么。现在这里的
每条都对应一次真实事故，注释写清了「为什么是它」。
"""
from __future__ import annotations

from typing import Any

from . import staging as _staging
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
    # Lite 版不含 ReShade；完整版主动禁用 ReShade 总闸（默认 reshade_disabled=True）或
    # reshade_injection="none" 时同样不注入底座，缺文件不该拦启动。
    reshade_wanted = (
        not ports.environment.is_lite()
        and not bool(getattr(config, "reshade_disabled", False))
        and str(getattr(config, "reshade_injection", "") or "") != "none"
    )
    if reshade_wanted and config.reshade_dll:
        if not ports.files.is_file(reshade_dll_path(ports, config)):
            problems.append(f"ReShade DLL not found: {config.reshade_dll}")
    conflict = ports.files.library_conflict(config.library_path, config.staging_mods_path)
    if conflict:
        problems.append(
            f"Staging Mods 目录与 Mod 库重叠：{conflict}；"
            f"请把 staging 改到 Mod 库之外（默认的内置 XXMI 目录是安全的）"
        )
    # ★★ 2026-12-13：**中转目录必须就是"本次生效那个 EFMI"的 `Mods`**（判据只一处：
    #   `usecases/config/staging.py`）。两者不是同一个目录时，控制器把 Mod 铺进一处、
    #   游戏从另一处读 ⇒ 用户看到的是「Mod 一个都不显示」，而手动用另一份 XXMI 启动又正常
    #   （诊断包 capture-20261209-180815：开了「使用内置」但中转还钉在外部 `D:\EFMI\Mods`）。
    #   `autofill` 会在加载/保存时自动对齐；走到这里还不一致 = 自动对齐被拒绝（撞库 /
    #   找不到生效 EFMI），**必须拦住启动**并说清怎么改，不能让用户对着空 Mods 猜。
    mismatch = _staging.mismatch_reason(ports, config)
    if mismatch:
        problems.append(mismatch)
    return problems

