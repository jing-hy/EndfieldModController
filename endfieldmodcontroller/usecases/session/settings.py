# SPDX-License-Identifier: AGPL-3.0-only
"""设置保存：**校验 → 迁移 → 落盘 → 广播** 的顺序只写在这里。

接口层（`api/mixins/settings.py` / `state.py`）只按这里给的步骤表执行，不再自己判断
"这个键要不要认、改完要不要重铺、要不要重启 Web 服务"。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

#: 保存时**必须按这个顺序**跑的步骤（迁移 → 落盘）。接口层按表派发，别另写第二份。
#:
#: 顺序有讲究：
#:   1. `normalize_blank_paths` —— 「留空 = 自动」必须真的成立：空串原样留着会被
#:      `resolve_path("")` 解析成**数据根本身**（`dlss5_dir` 空了 DLSS5 就直接失效）；
#:   2. `autofill` —— 把能自动推导的（内置 XXMI / ReShade 底座 / 乳摇 / Poser）补上；
#:   3. `ensure_dirs` —— 目录得先存在，`save` 才能写进去；
#:   4. `save` —— 最后落盘。
SAVE_STEPS: tuple[str, ...] = ("normalize_blank_paths", "autofill", "ensure_dirs", "save")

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


def save_plan(config: Any, data: dict[str, Any]) -> SavePlan:
    """校验：只留已知键；并判断这次保存会牵动哪几个广播。

    * `efmi_injection` 被改到 ⇒ 立刻重铺 staging。语义是"关掉总开关 = 一个皮肤都不加载"，
      但那只在跑过一次重铺后才发生；拨开关只走保存 ⇒ 用户看到的是"关了但 Mod 还在"
      （2026-10-06 实测：关掉后 Mods 目录仍有 22 个，手动 prepare 一次才降到 2 个）。
    * Web 服务（UI 自动化）的开关/端口被改到 ⇒ 立刻启停（不然要重启程序才生效）。
    """
    known = set(config.to_dict().keys())
    accepted = {key: value for key, value in (data or {}).items() if key in known}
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
        return "皮肤 Mod 已全部关闭（Mods 目录已清空）"
    return f"皮肤 Mod 已恢复加载（{len(config.effective_selected_mods)} 个）"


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
    return f"下载设置: 加速={policy} 线路={line_mode} 镜像源={mirror or '自动'}"


# ─────────────────────────── 界面背景图 ───────────────────────────

BACKGROUND_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"})


def background_image_gate(path: Path, exists: bool) -> str:
    """校验用户选的背景图；返回空串 = 通过，否则是给用户看的中文原因。"""
    if path.suffix.lower() not in BACKGROUND_SUFFIXES:
        return f"不是支持的图片格式：{path.suffix or '（无扩展名）'}"
    if not exists:
        return f"找不到这个文件：{path}"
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
    return f"WARN Mod 备份：备份目录与 Mod 库/中转目录重叠，已跳过（{status['dir']}）"


def backup_done_message(result: dict[str, Any], total_mb: float) -> str:
    return (f"Mod 备份：新增 {len(result['created'])} 个 Mod 备份（{total_mb:.1f} MB）"
            f" → {result['dir']}")


def backup_failed_message(result: dict[str, Any]) -> str:
    return f"WARN Mod 备份：{len(result['failed'])} 个打包失败（见上）"


# ─────────────────────────── 日志清理 ───────────────────────────


def clear_logs_message(result: dict[str, Any]) -> str:
    removed = result.get("removed") or []
    if removed:
        return f"已清理 {len(removed)} 个超过 {result.get('kept_days')} 天的日志"
    return "没有需要清理的旧日志"
