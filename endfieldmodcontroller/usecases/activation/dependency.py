# SPDX-License-Identifier: AGPL-3.0-only
"""依赖规划：为每个"需要的依赖"挑**唯一一份**，其余记成"已屏蔽"，并把账翻译成人话。"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable

from ...messages import msg
from ...mods.constants import DEFAULT_DEPENDENCIES, KNOWN_BAD_DEPENDENCIES
from .ports import Ports

if TYPE_CHECKING:            # 跨域类型只在类型检查时引用（运行时零依赖：库域不认识激活域）
    from ..library.models import ModInfo

# 内部依赖 = 位于 `<库>\_deps\<名字>` 下（控制器自己下载/维护的那一份）
_INTERNAL_DEPS_DIRNAME = "_deps"


def _is_internal_dependency(mod: ModInfo) -> bool:
    try:
        return Path(str(getattr(mod, "path", ""))).parent.name.lower() == _INTERNAL_DEPS_DIRNAME
    except Exception:  # noqa: BLE001
        return False


def plan_dependencies(
    ports: Ports,
    mods: Iterable[ModInfo],
    keys: Iterable[str],
    *,
    prefer_internal: bool = True,
    skip_known_bad: bool = False,
) -> tuple[dict[str, ModInfo], list[dict[str, str]]]:
    """为每个"需要的依赖"挑**唯一一份**，其余记成"已屏蔽"。

    用户 2026-10-02 原话：「加个去重，在设置里加个**内部 RabbitFX 优先，默认开**，开的话
    如果还有外部 RabbitFX 就把**外部的屏蔽掉**，没开就把**内部屏蔽掉、就算外部优先**，
    如果**外部有多个，按最后安装的优先**。」
    ⇒ 规则：① 开关决定"内部 / 外部"哪一侧优先；② **优先侧有就只从这一侧取**，另一侧
    整侧屏蔽；③ 同一侧有多份时**只留最后安装的那一份**；④ 优先侧没有才退到另一侧
    （同样只留最后安装的那一份）；⑤ 两侧都没有 → 不在这里决定（调用方按"缺失"报）。
    ⑥ `skip_known_bad`（**2026-10-02 起默认 `False` = 不屏蔽**）：`core.KNOWN_BAD_DEPENDENCIES`
    里的依赖**照常进 staging**。
    **为什么把默认翻转过来**：当初给 RabbitFX 定罪的判据是"它一进 staging，游戏启动几十秒后
    必崩在 `nvgpucomp64`"—— 而那个现场是**我们自己的 bug 造的**：`core.sanitize_ini_control_flow()`
    把 `[ShaderRegex*.Pattern.Replace]` 里**要塞进游戏 shader 的汇编 `endif`** 当成 ini 控制流删掉
    （实测 `RabbitFX.ini`：67 → 5 个 endif，**删了 62 行**），汇编不闭合 ⇒ 驱动编译器当场崩。
    **0.9.2 修掉该 bug 后**，回测显示 staging 产物与库里的源**逐字节一致**（350 个文件 0 差异）。
    ⇒ 按用户准则「**先保留判断机制、停掉动作**」：判据与理由都留在 `KNOWN_BAD_DEPENDENCIES` 里，
    只是不再自动屏蔽。**用户原话：「你把 RabbitFX 加回去，然后让我测试」** —— 等实测确认
    "现在真的不崩"之后再定是永久解除还是恢复屏蔽。
    **要复活（改回屏蔽）**：把这里和 `resolve_active_set` 的默认值改回 `True`
    （或在设置页做成开关）。

    ⚠️ **为什么必须有"只留一份"**：RabbitFX 作者在 GameBanana 页面上写死过
    「Having multiple RabbitFXs will cause unexpected behaviours and game crashes…
    only ever have **one instance**」。
    """
    internal: dict[str, list[ModInfo]] = {}
    external: dict[str, list[ModInfo]] = {}
    for mod in mods:
        name = str(getattr(mod, "name", ""))
        # **皮肤包不能当依赖候选**（2026-10-02，与 `core.infer_kind_and_group` 同一判据）：
        # 作者会把前置名写进皮肤包名（`laevatain_..._rabbitfx_da62a`），只按名字匹配就会把
        # 它当成"RabbitFX 的一份"—— 一旦 RabbitFX 不再被"已知有害"那道闸拦住，这个 208 MB
        # 的皮肤包就会被当作依赖整个塞进 staging。判据要求"名字像依赖 **且** 没有换装资源"。
        if not ports.library.is_dependency_package(name, Path(str(getattr(mod, "path", "")))):
            continue
        key = ports.library.dependency_key_of(name)
        if not key:
            continue
        (internal if _is_internal_dependency(mod) else external).setdefault(key, []).append(mod)

    chosen: dict[str, ModInfo] = {}
    blocked: list[dict[str, str]] = []
    for key in sorted({str(k).lower() for k in keys}):
        if key not in DEFAULT_DEPENDENCIES:
            continue                    # 未知依赖：不在这里处理（调用方按 missing 报）
        bad_reason = KNOWN_BAD_DEPENDENCIES.get(key) if skip_known_bad else None
        if bad_reason:
            # **已知会崩的依赖：一个变体都不放进 staging**（内外两侧都屏蔽，如实说清原因）
            for mod in list(internal.get(key, [])) + list(external.get(key, [])):
                blocked.append({
                    "name": str(getattr(mod, "name", "")),
                    "path": str(getattr(mod, "path", "")),
                    "key": key,
                    "skipped": "known_bad",
                    "reason": msg("activation.known_bad_skipped", bad_reason=bad_reason),
                })
            # 库里连一份都没有时，也要留一条"跳过"记录（这样不会被误报成"依赖缺失"）
            if not (internal.get(key) or external.get(key)):
                blocked.append({
                    "name": DEFAULT_DEPENDENCIES[key]["display"],
                    "path": "",
                    "key": key,
                    "skipped": "known_bad",
                    "reason": msg("activation.known_bad_skipped", bad_reason=bad_reason),
                })
            continue
        ins = sorted(internal.get(key, []), key=lambda m: ports.files.installed_at(
            Path(str(getattr(m, "path", "")))))
        outs = sorted(external.get(key, []), key=lambda m: ports.files.installed_at(
            Path(str(getattr(m, "path", "")))))
        keep, drop = (ins, outs) if prefer_internal else (outs, ins)
        keep_side, drop_side = ("内部", "外部") if prefer_internal else ("外部", "内部")
        pool = keep or drop
        if not pool:
            continue
        picked = pool[-1]               # 同侧多份 → 最后安装的那份
        chosen[key] = picked
        for mod in pool[:-1]:
            blocked.append({
                "name": str(getattr(mod, "name", "")),
                "path": str(getattr(mod, "path", "")),
                "reason": msg("activation.dedupe_same_side", side=keep_side, name=picked.name),
            })
        if keep and drop:
            for mod in drop:
                blocked.append({
                    "name": str(getattr(mod, "name", "")),
                    "path": str(getattr(mod, "path", "")),
                    "reason": msg("activation.dedupe_blocked", side=keep_side,
                                  drop_side=drop_side, name=mod.name),
                })
    return chosen, blocked


def dependency_note(report: dict[str, Any]) -> list[str]:
    """把"依赖用了哪一份、屏蔽了哪几份、缺了谁"翻译成给人看的日志行。

    用户 2026-10-02 要求依赖去重 + 内外优先级；做完必须**说出来** —— 否则界面上只是
    "少了一个 Mod"，用户无从判断是被屏蔽了还是丢了。
    """
    lines: list[str] = []
    choices = report.get("dependency_choices") or {}
    if choices:
        lines.append(
            "依赖启用：" + "；".join(f"{key} → {name}" for key, name in sorted(choices.items()))
        )
    for item in report.get("blocked_dependencies") or []:
        lines.append(f"依赖去重：屏蔽「{item.get('name')}」（{item.get('reason')}）")
    missing = sorted({str(x) for x in (report.get("missing_dependencies") or [])})
    if missing:
        lines.append(
            "依赖缺失：" + "、".join(missing) + "（库里没有；用到它的 Mod 可能显示不正常）"
        )
    return lines
