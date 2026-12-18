# SPDX-License-Identifier: AGPL-3.0-only
"""设置保存：**校验 → 迁移 → 落盘 → 广播** 的顺序只写在这里。

接口层（`api/mixins/settings.py` / `state.py`）只按这里给的步骤表执行，不再自己判断
"这个键要不要认、改完要不要重铺、要不要重启 Web 服务"。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ...messages import msg

#: 保存时**必须按这个顺序**跑的步骤（迁移 → 落盘）。接口层按表派发，别另写第二份。
#:
#: 顺序有讲究：
#:   1. `normalize_blank_paths` —— 「留空 = 自动」必须真的成立：空串原样留着会被
#:      `resolve_path("")` 解析成**数据根本身**（`dlss5_dir` 空了 DLSS5 就直接失效）；
#:   2. `autofill` —— 把能自动推导的（内置 XXMI / ReShade 底座 / 乳摇 / Poser）补上；
#:   3. `path_lock` —— 「自动管理路径」开着时把路径**覆盖成程序算的那份**（排在 autofill 后面：
#:      那时内置布局与中转目录都就位了）；
#:   4. `ensure_dirs` —— 目录得先存在，`save` 才能写进去；
#:   5. `save` —— 最后落盘。
SAVE_STEPS: tuple[str, ...] = ("normalize_blank_paths", "autofill", "path_lock", "ensure_dirs", "save")

#: 落盘之后要**立刻生效**的广播（顺序固定：下载策略 → 重铺 staging → 本机 Web 服务）。
FOLLOW_UPS: tuple[str, ...] = ("fastnet", "restage", "ui_api")

#: `save_config` 认的键之外一律忽略（前端可能带来旧版本/拼错的键）。
UI_API_KEYS = ("ui_api_enabled", "ui_api_port")


@dataclass(frozen=True)
class SavePlan:
    """一次保存要做的事（接口层照着执行即可，不需要再判断）。"""

    accepted: dict[str, Any] = field(default_factory=dict)
    steps: tuple[str, ...] = SAVE_STEPS
    follow_ups: tuple[str, ...] = FOLLOW_UPS
    efmi_toggled: bool = False
    ui_before: tuple[bool, int] = (False, 0)
    #: 被「自动管理路径」挡下来的键（接口层用它告诉界面"这些没被采纳"）。
    locked: tuple[str, ...] = ()


def save_plan(config: Any, data: dict[str, Any]) -> SavePlan:
    """校验：只留已知键；并判断这次保存会牵动哪几个广播。

    * `efmi_injection` 被改到 ⇒ 立刻重铺 staging。语义是"关掉总开关 = 一个皮肤都不加载"，
      但那只在跑过一次重铺后才发生；拨开关只走保存 ⇒ 用户看到的是"关了但 Mod 还在"
      （2026-10-06 实测：关掉后 Mods 目录仍有 22 个，手动 prepare 一次才降到 2 个）。
    * Web 服务（UI 自动化）的开关/端口被改到 ⇒ 立刻启停（不然要重启程序才生效）。
    """
    known = set(config.to_dict().keys())
    accepted = {key: value for key, value in (data or {}).items() if key in known}
    # ★★ 「锁定所有路径」开着 ⇒ 路径类键**一个都不收**（判据在 config/paths.py，别在这里再写一份）：
    #    路径全由程序算，界面就算偷偷发了也不许改动 —— 否则"锁死"只是界面上的假象。
    #    「锁定内置 XXMI」一起被拒，因为它一转就把选路切到了外部那份。
    #    两个锁开关自己永远放行，否则用户关不掉。
    locked: list[str] = []
    if is_autopath_locked(config):
        locked = [key for key in accepted if key in (_LOCKED_KEYS)]
        for key in locked:
            accepted.pop(key, None)
    followed: list[str] = ["fastnet"]
    efmi_toggled = "efmi_injection" in accepted
    if efmi_toggled:
        followed.append("restage")
    if any(key in accepted for key in UI_API_KEYS):
        followed.append("ui_api")
    return SavePlan(
        accepted=accepted,
        follow_ups=tuple(name for name in FOLLOW_UPS if name in followed),
        efmi_toggled=efmi_toggled,
        ui_before=ui_api_state(config),
        locked=tuple(locked),
    )


def ui_api_state(config: Any) -> tuple[bool, int]:
    """本机 Web 服务的（开关, 端口）—— 保存前后对比用。"""
    return (bool(getattr(config, "ui_api_enabled", False)),
            int(getattr(config, "ui_api_port", 0) or 0))


def ui_api_action(enabled: bool) -> str:
    """保存后该对 Web 服务做什么：`stop` / `start`。"""
    return "start" if enabled else "stop"


def restage_message(config: Any, staged: dict[str, Any]) -> str:
    """重铺 staging 的结果文案（`prepare()` **成功时不返回 ok**，判据是"没有明确的 False"）。"""
    if not bool(getattr(config, "efmi_injection", False)):
        return msg("settings.skin_all_off")
    return msg("settings.skin_restored", count=len(config.effective_selected_mods))


# ─────────────────────── 锁定所有路径（2026-12-13）───────────────────────

#: 锁着时**一律不收**的键（别的键照收）。路径键清单只在 `config/paths.AUTOPATH_KEYS` 写一份。
#:
#: ⚠️ `use_builtin_runtime` 在锁着时也不收：它一转，选路就从内置切到外部那份，
#:   等于绕过「锁定内置 XXMI」。用户想换回来，先把「锁定所有路径」关掉。
AUTOPATH_REJECTED_KEYS: tuple[str, ...] = ("use_builtin_runtime", "reshade_injection")

#: 锁开关本身（唯一一个锁着也照收的键，否则用户关不掉）。
AUTOPATH_TOGGLE_KEY = "auto_manage_paths"


#: 锁开关被拨动时要跟着做的事（接在保存的步骤表与广播表后面）：
#:   * `path_lock` —— 打开时立刻把路径覆盖掉（否则要等下一次保存才生效）；
#:   * `restage`   —— 覆盖后中转目录可能刚跟着换位置，重铺一次，别让 Mod 与游戏读到两处。
AUTOPATH_STEPS: tuple[str, ...] = ("path_lock",)
AUTOPATH_FOLLOW_UPS: tuple[str, ...] = ("restage",)


def is_autopath_locked(config: Any) -> bool:
    """「锁定所有路径」开着没有（字段就是这一条，别在别处再判一遍）。"""
    return bool(getattr(config, AUTOPATH_TOGGLE_KEY, False))


#: 路径类键（被「锁定所有路径」全面接管）。接口层按它把"锁着不许改"的键清单交给界面。
AUTOPATH_PATH_KEYS: tuple[str, ...] = (
    "library_dir",
    "runtime_dir",
    "mod_backup_dir",
    "builtin_runtime_dir",
    "staging_mods_dir",
    "dlss5_dir",
    "reshade_dll",
    "xxmi_launcher",
    "migoto_loader",
    "official_launcher",
    "game_exe",
    "secondary_motion_dir",
    "poser_dir",
    "eff_dir",
    "jiggle_efmi_dir",
    "dlss5_source_dir",
    "nvngx_assets_dir",
    "dependency_manifest",
)

#: 保存时真正被挡下的键集合（路径键 + 两个跟随开关）。
_LOCKED_KEYS: frozenset[str] = frozenset(AUTOPATH_PATH_KEYS) | frozenset(AUTOPATH_REJECTED_KEYS)


def autopath_keys(data: dict[str, Any]) -> tuple[str, ...]:
    """这次保存里带上了锁开关没有（接口层据此决定要不要跑跟随动作）。"""
    return (AUTOPATH_TOGGLE_KEY,) if AUTOPATH_TOGGLE_KEY in (data or {}) else ()


def autopath_message(enabled: bool, changed: list[str] | None = None) -> str:
    """开关切换时写进运行日志的那一行（"自动 ≠ 静默"）。"""
    return msg("settings.autopath_on" if enabled else "settings.autopath_off",
               count=len(changed or []))


# ─────────────────────────── 下载设置 ───────────────────────────


def download_settings_updates(policy: str = "", line_mode: str = "",
                              mirror: str | None = None) -> list[tuple[str, str]]:
    """要应用哪几项下载设置（`(键, 值)`，按顺序）。

    ⚠️ `mirror` 不能像 policy/line_mode 那样"空就跳过"：镜像源里 `""` 本身就是
    「自动」，用"空就跳过"会让用户**永远切不回自动**（选了某条镜像之后卡在那儿）。
    """
    updates: list[tuple[str, str]] = []
    if policy:
        updates.append(("policy", policy))
    if line_mode:
        updates.append(("line_mode", line_mode))
    if mirror is not None:
        updates.append(("mirror", str(mirror)))
    return updates


def download_settings_message(policy: str, line_mode: str, mirror: str) -> str:
    return msg("settings.download_settings", policy=policy, line_mode=line_mode,
               mirror=mirror or msg("settings.mirror_auto"))


# ─────────────────────────── 界面背景图 ───────────────────────────

BACKGROUND_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"})


def background_image_gate(path: Any, exists: bool) -> str:
    """校验用户选的背景图；返回空串 = 通过，否则是给用户看的中文原因。"""
    if path.suffix.lower() not in BACKGROUND_SUFFIXES:
        return msg("settings.background_unsupported_format",
                   suffix=path.suffix or msg("settings.no_extension"))
    if not exists:
        return msg("settings.background_file_missing", path=path)
    return ""


# ─────────────────────────── Mod 备份 ───────────────────────────


def backup_gate(enabled: bool, status: dict[str, Any], running: bool) -> str:
    """这次备份该不该跑：`run` / `disabled` / `overlap` / `running`。

    总开关关着时**不复制、不建目录、也不写日志** —— 关掉是用户的明确选择，
    不是故障，不该每扫一次就刷一行。
    """
    if not enabled:
        return "disabled"
    if status.get("overlaps_library"):
        return "overlap"
    if running:
        return "running"
    return "run"


def backup_overlap_message(status: dict[str, Any]) -> str:
    return msg("settings.backup_overlap", dir=status["dir"])


def backup_done_message(result: dict[str, Any], total_mb: float) -> str:
    return msg("settings.backup_done", count=len(result["created"]),
               total_mb=f"{total_mb:.1f}", dir=result["dir"])


def backup_failed_message(result: dict[str, Any]) -> str:
    return msg("settings.backup_failed", count=len(result["failed"]))


# ─────────────────────────── 日志清理 ───────────────────────────


def clear_logs_message(result: dict[str, Any]) -> str:
    removed = result.get("removed") or []
    if removed:
        return msg("settings.logs_cleared", count=len(removed),
                   kept_days=result.get("kept_days"))
    return msg("settings.no_logs_to_clear")
