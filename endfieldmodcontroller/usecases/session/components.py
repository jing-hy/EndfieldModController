# SPDX-License-Identifier: AGPL-3.0-only
"""组件开关：开关语义（开哪几个文件 / 停哪几个）与回读。

判据全在这一个文件里，接口层只负责"改配置、调门面、把结果回给前端"。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from ...messages import msg

#: 各组件给用户看的名字（日志里也要用这张表）。
#:
#: ⚠️ 曾经写成 `'DLSS5' if component == 'dlss5' else '第一人称'` ⇒ **mfg（DLSS4）被打印成
#: "第一人称"**，现场日志里"DLSS4 被启用"看起来像"第一人称被停用"，排查时误读了自己的日志。
COMPONENT_LABELS: dict[str, str] = {
    "dlss5": "DLSS5 神经渲染",
    "firstperson": "第一人称",
    "mfg": "DLSS4 多帧生成",
}

#: 组件 → 配置键。**白的键必须从这张表派生**，不要在各处写死（2026-10-06 加 `mfg` 时
#: 写死的白名单漏改 ⇒ 点「DLSS4 多帧生成」被"未知组件: mfg"直接拒掉）。
ADDON_CONFIG_KEYS: dict[str, str] = {
    "dlss5": "dlss5_addon_enabled",
    "firstperson": "firstperson_addon_enabled",
    "mfg": "mfg_addon_enabled",
}

#: 总闸关闭清单里给用户看的名字。
#: ⚠️ **与日志短名不同**（这里是「第一人称视角」，日志里是「第一人称」）——
#: 两个场景各有各的说法，别合并成一张表；2026-12-09 合并过一次，被
#: tests/reshade-dlss/test_reshade_disabled_master_switch.py 当场抓住。
MASTER_CLOSE_LABELS: dict[str, str] = {
    "dlss5_addon_enabled": "DLSS5 神经渲染",
    "firstperson_addon_enabled": "第一人称视角",
    "minimal_injection": "统一管理器",
}

#: 总闸开着 ⇒ 这些开关**必须都是"关"**（与前端 `RESHADE_DEPENDENT` 一一对应）。
#: 2026-11-29：`hotkey_takeover` **已移出** —— 锁键与 ReShade 解绑后不该再被总闸管。
MASTER_SWITCH_DEPENDENTS: tuple[str, ...] = (
    "minimal_injection", "dlss5_addon_enabled", "firstperson_addon_enabled")


@dataclass(frozen=True)
class Gate:
    """一次开关操作放不放行（不放行时带**给用户看的中文原因**）。"""

    ok: bool = True
    rejected: str = ""
    message: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def payload(self) -> dict[str, Any]:
        """拒绝时回给前端的形状（前端据此把开关弹回去）。"""
        data: dict[str, Any] = {"ok": False}
        if self.rejected:
            data["rejected"] = self.rejected
        if self.message:
            data["message"] = self.message
        data.update(self.extra)
        return data


LITE_REJECT = Gate(
    ok=False, rejected="lite",
    message="轻量版不含 ReShade 相关功能")


def addon_gate(config: Any, component: str, enabled: bool, *, known: Iterable[str],
               is_lite: bool, gpu: tuple[bool, str, str] | None) -> Gate:
    """单独启停 DLSS5 / 第一人称 / DLSS4：四道闸门，**顺序有讲究**。

    1. 未知组件 —— 白名单从门面的真源派生（`launcher.COMPONENT_ADDON_GLOBS`）；
    2. Lite —— 两版共用同一份 config.json ⇒ 直接拒，**一个字都不改配置**；
    3. **总闸最优先**（2026-10-09 用户定：「不是 dlss4 互斥，是**禁用**，直接不能点开开关
       那种」）—— 刻意放在显卡判据**之前**，免得用户在非 40 系机器上收到"显卡不支持"
       这种文不对题的理由；
    4. 显卡支持范围 —— 不支持时明确拒绝并说明原因（`deviceinfo.dlss5_supported()` 是
       唯一判据：NVIDIA + 型号名含 RTX = 有 tensor core）。
    """
    if component not in set(known):
        return Gate(ok=False, message=f"未知组件: {component}")
    if is_lite and component in {"dlss5", "firstperson"}:
        return LITE_REJECT
    if enabled and bool(getattr(config, "reshade_disabled", False)):
        return Gate(
            ok=False, rejected="reshade_disabled",
            message=("「禁用所有 ReShade 注入」正开着 —— 它开着的时候，任何需要 "
                     "ReShade 的功能都打不开。\n\n"
                     "要开这个功能，先到启动页最上面把那个总闸关掉。"))
    if component == "dlss5" and enabled:
        supported, gpu_name, reason = gpu or (True, "", "")
        if not supported:
            return Gate(
                ok=False, rejected="dlss5_unsupported_gpu",
                message=(f"这台机器的显卡是 {gpu_name}，{reason}\n\n"
                         "所以这个开关不给你开 —— 开了也是白开：进游戏后面板会一直显示"
                         "「成功NR帧 0」和 `最新NR NGX结果 0xBAD00001`。\n\n"
                         "DLSS5 神经渲染必须跑在 NVIDIA 自己的运行库上，而那需要 tensor core"
                         "（RTX 20 系及以上才有）—— 这是硬件层面的前提，不是配置问题，"
                         "也不用重装或改画质档位。"),
                extra={"gpu": gpu_name})
    return Gate()


def addon_config_key(component: str) -> str:
    return ADDON_CONFIG_KEYS.get(component, "dlss5_addon_enabled")


def addon_label(component: str) -> str:
    return COMPONENT_LABELS.get(component, component)


def addon_message(component: str, enabled: bool, moved: int) -> str:
    return msg("components.addon_enabled" if enabled else "components.addon_disabled",
               label=addon_label(component), moved=moved)


def addon_config_echo(config: Any) -> dict[str, Any]:
    """落盘后的配置回传给前端 —— **必须回传**。

    前端 `toggleSwitch()` 是"乐观更新 + 后台刷新"：它判断"后端到底存了什么"的唯一依据
    就是返回值里的 `config`。这里以前不回传 ⇒ 后台刷新一旦读到旧值，界面就被**弹回原样**
    （用户看到的就是"关了，过一会又开了"，2026-10-06 反馈）。
    包含**互斥时一起被改掉的另一个键**：前端据此把它们一起显示对。
    """
    return {
        "dlss5_addon_enabled": bool(getattr(config, "dlss5_addon_enabled", True)),
        "firstperson_addon_enabled": bool(getattr(config, "firstperson_addon_enabled", True)),
    }


def minimal_gate(config: Any, enabled: bool, *, is_lite: bool) -> Gate:
    """「统一管理器」开关的闸门（与 `addon_gate` 同一道总闸）。

    它管「ReShade 底座 + 统一管理器面板」在不在游戏里；关掉时
    `apply_minimal_injection()` 会顺带把「Mod 快捷键锁定」强制关掉
    （没有面板就没有替代换装入口）。
    """
    if is_lite:
        return LITE_REJECT
    if enabled and bool(getattr(config, "reshade_disabled", False)):
        return Gate(
            ok=False, rejected="reshade_disabled",
            message=("「禁用所有 ReShade 注入」正开着 —— 统一管理器用的是同一个 ReShade "
                     "底座，所以它同样打不开。\n\n要开它，先到启动页最上面把那个总闸关掉。"))
    return Gate()


@dataclass(frozen=True)
class DisablePlan:
    """「禁用所有 ReShade 注入」总闸开启时要做的事（顺序由领域给）。"""

    gate: Gate = field(default_factory=Gate)
    close: tuple[tuple[str, str], ...] = ()
    clean_game_dir: bool = False


def reshade_disable_plan(config: Any, enabled: bool, *, is_lite: bool) -> DisablePlan:
    """总闸的语义（用户 2026-10-09 原话：「…这个开了之后就像现在 dlss4 的那个一样阻止所有
    reshade 注入，要加一层保险，就算之前有 reshade 注入，也能清理出终末地」）。

    **开**：
      1. 落盘 `reshade_disabled=True` ⇒ 注入库里不会再列任何 ReShade 底座；
      2. **关掉依赖它的开关**（DLSS5 / 第一人称 / 统一管理器）—— 总闸开着时它们本来就
         "点不开"了，留着"开着"只会让人以为还在生效；
      3. **保险**：把游戏目录里已经存在的 ReShade 痕迹与第三方注入搬出去（只移动、可还原）。
    **关**：只落盘，**不会**自动把那些功能开回来（要不要开由用户自己决定）。
    """
    if is_lite:
        return DisablePlan(gate=LITE_REJECT)
    if not enabled:
        return DisablePlan(clean_game_dir=False)
    close = tuple(
        (key, label) for key, label in MASTER_CLOSE_LABELS.items()
        if bool(getattr(config, key, False)))
    return DisablePlan(close=close, clean_game_dir=True)


def reshade_disable_message(enabled: bool, closed: list[str], moved: int) -> str:
    text = f"「禁用所有 ReShade 注入」{'开启' if enabled else '关闭'}"
    if closed:
        text += f"（已关闭 {'、'.join(closed)}；清理 {moved} 项）"
    return text


def reshade_config_echo(config: Any, enabled: bool) -> dict[str, Any]:
    """前端要照后端落盘的结果回显（这几个键都可能被这次操作改掉）。"""
    return {
        "reshade_disabled": bool(enabled),
        "dlss5_addon_enabled": bool(getattr(config, "dlss5_addon_enabled", False)),
        "firstperson_addon_enabled": bool(getattr(config, "firstperson_addon_enabled", False)),
        "minimal_injection": bool(getattr(config, "minimal_injection", False)),
        "hotkey_takeover": bool(getattr(config, "hotkey_takeover", False)),
    }


def minimal_config_echo(config: Any, enabled: bool) -> dict[str, Any]:
    return {
        "minimal_injection": bool(enabled),
        # 关掉统一管理器时锁键会被强制关 —— 前端要照后端落盘的结果回显
        "hotkey_takeover": bool(getattr(config, "hotkey_takeover", False)),
    }


def minimal_message(enabled: bool, moved: int) -> str:
    return msg("components.minimal_enabled" if enabled else "components.minimal_disabled",
               moved=moved)


def panel_enabled_result(enabled: bool, *, instant: bool = False) -> dict[str, Any]:
    """「统一面板」开关：支持立即切换待命状态；无法热切换时退回提示重启。"""
    if instant:
        return {
            "ok": True,
            "config": {"panel_enabled": bool(enabled)},
            "enabled": bool(enabled),
            "restart_required": False,
            "message": msg("components.panel_enabled_instant_on" if enabled
                           else "components.panel_enabled_instant_off"),
        }
    return {
        "ok": False,
        "config": {"panel_enabled": bool(enabled)},
        "enabled": bool(enabled),
        "restart_required": True,
        "message": msg("components.panel_enabled_saved_on" if enabled
                       else "components.panel_enabled_saved_off"),
    }


def hotkey_takeover_result(config: Any, enabled: bool, *, panel_ok: bool,
                           lock_enabled: bool, running: bool, reprepared: bool
                           ) -> dict[str, Any]:
    """「Mod 快捷键锁定」的语义（2026-11-29 起**与 ReShade 解绑**）。

    锁键做的事没变：把 staging 里每个 Mod 的 `[Key*]` 改写成内部键，避免多个 Mod 抢同一个
    真实键。变的是前提 —— 替代入口不再是铺在 ReShade 里的 addon，而是**统一面板**
    （外部覆盖层，两版都有）⇒ 不再要求 ReShade 底座、不再被总闸拦住。

    锁键能不能真的生效，只取决于两件事：面板可用（替代入口）+ 锁键动作没被模块开关停用。
    """
    possible = bool(panel_ok and lock_enabled)
    if not enabled:
        message = (msg("components.hotkey_takeover_off_running") if running
                   else "已关闭：Mod 自带按键照常生效")
    elif not panel_ok:
        message = ("已记录，但统一面板当前不可用（面板开关关着 / 载体为 off / 产物缺失）—— "
                   "这时不会锁键，Mod 自带按键继续有效")
    elif not lock_enabled:
        message = "已记录，但锁键动作已在 core.HOTKEY_LOCK_ENABLED 里停用"
    elif running:
        message = "已打开：退出游戏后点「一键启动」才会把锁键写进 staging"
    else:
        message = "已打开：正在后台重铺 Mod（几秒），下次进游戏生效；操作改到统一面板"
    return {
        "ok": True,
        "config": {"hotkey_takeover": bool(enabled)},
        "enabled": bool(enabled),
        "possible": bool(panel_ok),
        "ready": possible,
        "reason": "" if panel_ok else msg("common.panel_unavailable"),
        "panel": {
            "backend": str(getattr(config, "panel_backend", "overlay") or "overlay"),
            "enabled": bool(getattr(config, "panel_enabled", True)),
            "available": bool(panel_ok),
        },
        "warnings": [],
        "reprepared": bool(reprepared),
        "game_running": bool(running),
        "message": message,
    }


def hotkey_takeover_message(enabled: bool, *, panel_ok: bool, possible: bool) -> str:
    return msg("components.hotkey_takeover_enabled" if enabled
               else "components.hotkey_takeover_disabled",
               lock=msg("common.lock_takes_effect") if possible else msg("common.lock_no_effect"),
               panel=msg("common.panel_available") if panel_ok else msg("common.panel_unavailable"))
