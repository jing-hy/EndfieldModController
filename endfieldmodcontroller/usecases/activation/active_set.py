# SPDX-License-Identifier: AGPL-3.0-only
"""最终生效集合解析：同角色互斥、辅助 Mod 分组、依赖按需激活。"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

from ...mods.constants import DEFAULT_DEPENDENCIES, WALLPAPER_GROUP
from .dependency import plan_dependencies
from .models import ActivationReport
from .ports import Ports

if TYPE_CHECKING:            # 跨域类型只在类型检查时引用（运行时零依赖：库域不认识激活域）
    from ..library.models import ModInfo


def resolve_active_set(
    ports: Ports,
    mods: Iterable[ModInfo],
    selected_ids: Iterable[str] | None = None,
    *,
    allow_same_character: bool = False,
    prefer_internal_dependencies: bool = True,
    # 2026-10-02：默认 `False` = 不再自动屏蔽 `KNOWN_BAD_DEPENDENCIES`（RabbitFX 照常进 staging）。
    # 原因见 `plan_dependencies` 的 ⑥：那次"进 staging 就崩"是我们自己删 shader 汇编 `endif`
    # 造成的，用户在等实测。要恢复屏蔽就把这里改回 `True`。
    skip_known_bad_dependencies: bool = False,
) -> tuple[list[ModInfo], ActivationReport]:
    """解析"最终要生效的 Mod 集合"。

    ``allow_same_character=True`` = **关闭同角色互斥**（用户 2026-10-01 要求：「强行关闭
    角色 Mod 互斥…便于部分同角色但不冲突的 mod」）：此时同一个 ``conflict_group`` 下的
    多个 Mod 会**全部保留**，不再只留第一个。默认 False 保持原行为 —— 同角色两个 Mod
    同时生效常会让游戏崩，所以只在用户明确开启时才放行。
    """
    selected_ids = set(selected_ids or [])
    mods = list(mods)
    candidates = [m for m in mods if not m.is_dependency and (not selected_ids or m.id in selected_ids)]

    chosen: dict[str, ModInfo] = {}
    report = ActivationReport()
    for mod in candidates:
        key = mod.conflict_group or mod.group or mod.id
        # ⚠️⚠️ **辅助 Mod 里只有「加载页与壁纸」互斥**（2026-10-03 用户明确：
        #     「那个壁纸是互斥的，但是功能类不是，修一下」）。
        # 背景：辅助 Mod 按 `group` 分组显示，而互斥原本是**按 group 一刀切**的 ——
        # 于是四个分组（加载页与壁纸 / 界面功能类 / 工具画质类 / 其它辅助）全变成
        # "同组只能开一个"，而功能类本来就该能叠加（多个 UI/功能增强一起用是常态）。
        # 现在：壁纸类保持互斥（同时开多个壁纸会互相抢同一张界面图），
        # 其它辅助分组改成**各自独立**（用 mod.id 当 key ⇒ 全部保留）。
        if not allow_same_character and getattr(mod, "kind", "") == "assist":
            # ⚠️⚠️ **判据必须看 `mod.group`，不能看 `key`**（2026-10-03 修「壁纸互斥失效」）。
            # 上一版写的是 `if key != WALLPAPER_GROUP: key = mod.id` —— 而 `key` 来自
            # `mod.conflict_group`（辅助 Mod 的值是 `assist:<各自路径>`）⇒
            # **那个比较永远成立** ⇒ 壁纸也被改成 `mod.id` ⇒ **两个壁纸可以同时开**。
            #（用户实测问「壁纸互斥呢」，一看 `conflict_group` 两者各不相同就露馅了。）
            #
            # 现在：**壁纸类（`group == 加载页与壁纸`）统一用一个 key** ⇒ 组内互斥；
            # 其它辅助分组各自独立（用 `mod.id`）⇒ 可以叠加。
            if str(getattr(mod, "group", "") or "") == WALLPAPER_GROUP:
                key = WALLPAPER_GROUP
            else:
                key = mod.id
        if allow_same_character:
            # 不用「角色」当 key，改用 Mod 自己的 id —— 于是同角色多个都进 chosen。
            key = mod.id
        if key in chosen:
            report.dropped.append({
                "id": mod.id,
                "name": mod.name,
                "conflict_group": key,
                "kept": chosen[key].id,
            })
            continue
        chosen[key] = mod
        report.selected.append(mod.id)

    # 依赖**按需**激活：只启用被选中 Mod 通过 `requires` 真正引用到的依赖（含传递依赖）。
    #
    # 2026-09-27 修正（用户实测「手动放进去的 Mod 没问题，从控制器放进去的就闪退」）：
    # 原先这里是 `dependencies = [m for m in mods if m.is_dependency]` —— 无条件把
    # `_deps` 下的**全部**依赖都 stage 进去，与用户选了什么无关。于是哪怕只选一个
    # 根本不需要依赖的 Mod，也会被动背上会改写游戏 shader 的库（例如 RabbitFX 的
    # `[ShaderRegex*]` 段），游戏直接闪退；而手动放 Mod 时这些依赖并不存在，所以不崩。
    #
    # 2026-10-02 再修（用户当场实测暴露的"下载了不生效"）：
    # ① **判据统一** —— 以前这里只读 `mod.requires`（sidecar 文件，库里几乎没人写），
    #    而"要不要下载这个依赖"那条链路用的是 `collect_required_dependency_names()`
    #    （**会扫 ini 文本**）。两条链路两套判据 ⇒ 依赖下得来、进不去。现在共用同一判据。
    # ② **候选按名字"包含"来找**（`core.dependency_key_of`）—— 用户手动导入的
    #    `（重要前置）RabbitFX v24_3d366` / `RabbitFX -ENDMI-` 用相等匹配永远命不中。
    # ③ **同一依赖只允许一份进 staging**（`plan_dependencies`）—— RabbitFX 作者写死过
    #    "多个实例会导致异常行为与游戏崩溃"；按用户要求"内部优先（默认）/ 外部优先，
    #    同侧多份取最后安装的"。
    needed: dict[str, ModInfo] = {}
    blocked: list[dict[str, str]] = []
    # 每个 Mod 只扫一次 ini（`collect_required_dependency_names` 会读它全部 ini 文本）
    cache: dict[str, list[str]] = {}

    def _needs(mod: ModInfo) -> list[str]:
        cache_key = str(mod.id)
        if cache_key not in cache:
            cache[cache_key] = ports.library.collect_required_dependency_names([mod])
        return cache[cache_key]

    pending = list(chosen.values())
    for _round in range(4):             # 传递依赖：依赖自己引用的依赖，最多跟四层
        keys = {str(name).lower() for mod in pending for name in _needs(mod)} - set(needed)
        if not keys:
            break
        picked, dropped = plan_dependencies(
            ports, mods, keys,
            prefer_internal=prefer_internal_dependencies,
            skip_known_bad=skip_known_bad_dependencies,
        )
        blocked.extend(dropped)
        pending = []
        for key, dep in picked.items():
            if key in needed:
                continue
            needed[key] = dep
            pending.append(dep)

    report.dependencies = [m.id for m in needed.values()]
    report.dependency_choices = {key: mod.name for key, mod in needed.items()}
    report.blocked_dependencies = blocked
    # 被"已知有害"那道闸**主动跳过**的依赖 key —— 它们**不算"库里没有"**。
    # 2026-10-02：否则日志会自相矛盾（一边说"已自动跳过 RabbitFX"，一边又说
    # "依赖缺失：RabbitFX（库里没有…）"）。
    skipped_keys = {
        str(item.get("key") or "") for item in blocked if item.get("skipped") == "known_bad"
    }

    for mod in list(chosen.values()) + list(needed.values()):
        for name in _needs(mod):
            key = str(name).lower()
            if key in skipped_keys:
                continue
            if key in DEFAULT_DEPENDENCIES and key not in needed:
                if name not in report.missing_dependencies:
                    report.missing_dependencies.append(name)

    active = list(needed.values()) + list(chosen.values())
    return active, report
