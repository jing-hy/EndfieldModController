# SPDX-License-Identifier: AGPL-3.0-only
"""激活域的**纯数据**：报告结构、控制器自己的产物名单。零 IO、零判断。"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

MANAGED_DIR_NAME = "EndfieldModControllerManaged"

# 控制器自己在 staging 目录里生成的东西 —— 都不算「用户手动放的 Mod」
CONTROLLER_OWNED_NAMES = frozenset({
    "MC_Controller",
    "MC_Probe.ini",
    MANAGED_DIR_NAME,
    "_endfieldmodcontroller_managed",
    "DISABLED",
    # EndfieldJiggle（触摸形变 Mod，2026-10-13 接入）：它是**控制器自己铺的 EFMI Mod**，
    # 不是用户拖进来的服装 Mod。⚠️ 不写进这里就会出事：`find_manual_mods` 会把它当
    # "用户手工放的 Mod"收编进库、勾选，**再从 staging 搬走**（`import_manual_mods`），
    # 而 `api.prepare_launch`（点「生成控制器」）**无条件**调用收编、不受
    # `auto_adopt_manual_mods` 开关保护 ⇒ 用户点一次按钮它就没了。
    "EndfieldJiggleEFMI",
})


@dataclass
class ActivationReport:
    selected: list[str] = field(default_factory=list)
    dropped: list[dict[str, str]] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    missing_dependencies: list[str] = field(default_factory=list)
    # 2026-10-02：依赖**去重与内外优先级**的账 —— 哪些候选被屏蔽了、为什么。
    # 前端/日志靠它说清"你库里有两个 RabbitFX，按'内部优先'只启用了内部那份"。
    dependency_choices: dict[str, str] = field(default_factory=dict)
    blocked_dependencies: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
