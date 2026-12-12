# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade add-on 的停放/启用位置、统一面板与喂帧开关；面板热键解析也在这里。"""
from __future__ import annotations
import shutil
from pathlib import Path
from typing import Any, Callable

from .. import core
from .. import reshade_integration
from ..config import AppConfig
from ..messages import msg

from . import fs as _fs
from . import state as _state

def _built_addon_path() -> Path | None:
    return reshade_integration.built_addon_path()


def merge_disabled_addons_text(existing: str | None, value: str) -> str:
    """纯函数：把 `value` 并入 `ReShade.ini` 文本的 `[ADDON] DisabledAddons`。

    `existing is None` ⇒ 文件不存在，直接给一份最小 ini。
    **保留用户已有的其它项**（去重而不是覆盖），并移除 `LoadFromDllMain` 行。
    """
    if existing is None:
        return "[ADDON]" + chr(10) + "DisabledAddons=" + value + chr(10)
    out: list[str] = []
    in_addon = False
    inserted = False
    for line in existing.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_addon and not inserted:
                out.append("DisabledAddons=" + value)
                inserted = True
            in_addon = stripped.lower() == "[addon]"
            out.append(line)
            continue
        if in_addon and stripped.lower().startswith("loadfromdllmain"):
            continue
        if in_addon and stripped.lower().startswith("disabledaddons"):
            # **保留用户已有的其它项**，只把我们要禁用的这个补进去（去重）
            kept = [item.strip() for item in line.split("=", 1)[1].split(",") if item.strip()]
            if value not in kept:
                kept.append(value)
            out.append("DisabledAddons=" + ",".join(kept))
            inserted = True
            continue
        out.append(line)
    if in_addon and not inserted:
        out.append("DisabledAddons=" + value)
    return chr(10).join(out) + chr(10)


def _merge_disabled_addons(game_dir: Path) -> str:
    """把 `renodx-dlss.addon64` **并入**游戏目录 `ReShade.ini` 的 `[ADDON] DisabledAddons`。

    ⚠️⚠️ 三处修正（2026-10-04，都属于**备份语义 / 别毁用户原有配置**）：
      ① **写入必须走 `_write_ini_atomic`**（会先留一份 `ReShade.ini.mc.bak`、且是原子写）
         —— 原来直接 `write_text`，**没有备份、写到一半被杀就是半截 ini**；
      ② **`DisabledAddons` 要合并而不是覆盖**：用户/其它整合包可能已经禁用了别的 addon，
         原来整行替换成只留 `renodx-dlss.addon64`，**把用户原有的项静默删掉**；
      ③ `LoadFromDllMain` 行仍然移除（这是原设计的意图，保持）。

    壳：文本改写全在纯函数 `merge_disabled_addons_text` 里，这里只读文件 + 原子写。
    """
    disabled_value = "renodx-dlss.addon64"
    ini_path = game_dir / "ReShade.ini"
    existing = ini_path.read_text(encoding="utf-8", errors="ignore") if ini_path.is_file() else None
    _fs._write_ini_atomic(ini_path, merge_disabled_addons_text(existing, disabled_value))
    return disabled_value

def _ensure_reshade_disabled_addons(game_dir: Path) -> None:
    """Disable only RenoDX/DLSS add-on while keeping Endfield Enhancer enabled.

    EndfieldModController and the user's ``终末地EE.addon64`` are expected to coexist.
    RenoDX/DLSS is the known conflicting add-on in the current mixed setup, so
    only that one is listed in DisabledAddons.  Files are never deleted.
    """
    _merge_disabled_addons(game_dir)


def resolve_hotkey_takeover(
    config: AppConfig,
    controller_dir: Path,
    *,
    log: Callable[[str], None] | None = None,
) -> bool:
    """「整合 Mod 快捷键」到底能不能接管？能就先把面板铺好，再返回 True。

    用户 2026-10-01 的需求是「开了要**锁 mod 快捷键**，**注入 reshade**」——这两件事
    原本必须绑在一起做：先把面板放进 ReShade 真正会读的目录（见
    `reshade_integration.panel_base_dirs` 的说明），确认这条路可用之后，**才**允许把
    Mod 自己的热键改写成 `VK_F24`。反过来（钥匙收了、门没有）就是 2026-10-01 那次
    事故：用户的按键全失效、面板却不存在。

    **2026-10-02 变更**：面板改成**直接发 Mod 自己的原键**（用户：「让面板走 mod 的按键」
    「不要用开关或滑块，都是一个键，做切换的按键就行」），而锁键恰恰会让这条链路失效
    （见 `activation.HOTKEY_LOCK_ENABLED` 的说明）。所以：**面板照铺，锁键动作停用**，
    本函数在锁键被停用时返回 False（返回值就是
    `stage_and_prepare(hotkey_takeover=...)` 该用的值）。配置项语义相应变成
    「游戏内 Mod 面板：要不要注入这个面板」，默认仍为开（零配置即用）。
    """
    enabled = bool(getattr(config, "hotkey_takeover", False))
    if not enabled:
        return False

    def note(message: str) -> None:
        _state._append_log(config, message)
        if log is not None:
            log(message)

    backend = str(getattr(config, "panel_backend", "overlay") or "overlay").strip().lower()
    if backend == "reshade":
        # 回退载体：仍按老逻辑"先把 addon 铺进 ReShade，再决定能不能锁"。
        possible, reason = reshade_integration.takeover_possible(config)
        result = reshade_integration.deploy_panel(config, Path(controller_dir), log=note)
        for warning in result.get("warnings", []):
            note(f"WARN 统一面板: {warning}")
        font = reshade_integration.ensure_panel_font(config, log=note)
        if font.get("reason") and not font.get("changed"):
            note(f"面板字体: {font['reason']}")
        if not possible:
            note(f"Mod 快捷键锁定已打开，但面板用不了（{reason}）→ **本次不改写 Mod 热键**，原按键继续可用")
            return False
        if not result.get("deployed"):
            note("Mod 快捷键锁定已打开，但面板文件一个都没写成功 → **本次不改写 Mod 热键**")
            return False
    else:
        # 2026-11-29：锁键**不再依赖 ReShade**。它的替代入口是统一面板（外部覆盖层，两版都有），
        # 所以判据换成"面板开着且产物在"，与 ReShade 底座、addon 部署统统无关。
        if not panel_available(config):
            note(
                "Mod 快捷键锁定已打开，但统一面板不可用（panel_enabled 关着 / panel_backend=off / "
                "面板产物缺失）→ **本次不改写 Mod 热键**，原按键继续可用"
            )
            return False

    if not core.HOTKEY_LOCK_ENABLED:
        note("Mod 快捷键锁定已打开，但锁键动作在 core.HOTKEY_LOCK_ENABLED 里被停用 → 不改写 Mod 热键")
        return False
    note(
        "Mod 快捷键锁定已接管：Mod 自带按键将被锁住"
        + ("（面板已铺进 ReShade）" if backend == "reshade" else "；操作改到统一面板（游戏内按热键呼出）")
    )
    return True


def panel_available(config: AppConfig) -> bool:
    """统一面板此刻是否**真的能给用户当入口**（锁键、自检共用这一个判据）。

    2026-11-29：面板已从 ReShade 搬到外部覆盖层，所以判据是"开关开着 + 载体不是 off +
    产物存在"；`panel_backend="reshade"` 的回退形态仍按 ReShade 底座是否可用来判。
    """
    if not bool(getattr(config, "panel_enabled", True)):
        return False
    backend = str(getattr(config, "panel_backend", "overlay") or "overlay").strip().lower()
    if backend == "off":
        return False
    if backend == "reshade":
        possible, _reason = reshade_integration.takeover_possible(config)
        return bool(possible)
    from .. import overlay_host

    return overlay_host.overlay_html_path().is_file()


DLSS5_ADDON_GLOBS = ("renodx-dlss5.addon64", "dlss5-feed.addon64", "trans-zh.addon64", "translations.txt")


DLSS5_RETIRED_GLOBS = ("renodx-dlss5-4.7*.addon64",)


FIRSTPERSON_ADDON_GLOBS = ("renodx-endfield-enhancer.addon64",)


FEED_ADDON_GLOBS = ("dlss5-feed.addon64",)


ADDON_DISABLED_DIR = "_disabled"


def _sync_addon_location(source_dir: Path, target_dir: Path,
                         globs: tuple[str, ...]) -> tuple[list[str], list[str]]:
    """把 `source_dir` 里匹配 `globs` 的 addon **搬到** `target_dir`，返回 (移动, 清理)。

    ⚠️ **目标已存在时不能只是 `continue`**（2026-10-04 抽出）：这正是
    `set_feed_addon_enabled` 那处修过的坑 —— 用户机器上 `runtime\\dlss5\\` 与
    `_disabled\\` **各有一份同名 addon**（"放回"时用了复制而不是移动、或手工拷回），
    于是状态判据说"启用中"、这里说"无需处理"，**两处互相矛盾、实际什么都没做**，
    连点几次开关都毫无反应。目标位置已经是我们想要的状态 ⇒ 把源位置那份**多余副本删掉**
    才算真到位。
    """
    moved: list[str] = []
    removed: list[str] = []
    for pattern in globs:
        for path in sorted(source_dir.glob(pattern)):
            target = target_dir / path.name
            if target.exists():
                try:
                    path.unlink()
                except OSError:
                    continue
                removed.append(path.name)
                continue
            try:
                shutil.move(str(path), str(target))
            except OSError:
                continue
            moved.append(path.name)
    return moved, removed


COMPONENT_ADDON_GLOBS: dict[str, tuple[str, ...]] = {}


def set_component_addons(config: AppConfig, component: str, enabled: bool) -> dict[str, Any]:
    """单独启停 DLSS5 或第一人称插件（移动 addon 文件，可逆）。

    component: "dlss5" | "firstperson"
    """
    globs = COMPONENT_ADDON_GLOBS.get(component)
    if globs is None:
        return {"ok": False, "message": msg("common.unknown_component", key=component)}
    if component == "dlss5" and not enabled:
        # 停用要盖住退役旧名（放回**不盖**）—— 见 `DLSS5_RETIRED_GLOBS` 的说明。
        globs = tuple(globs) + DLSS5_RETIRED_GLOBS
    base = config.dlss5_path
    disabled = base / ADDON_DISABLED_DIR
    disabled.mkdir(parents=True, exist_ok=True)
    source_dir, target_dir = (disabled, base) if enabled else (base, disabled)
    # ⚠️ 复用 `_sync_addon_location`（2026-10-04）：这里原来与 `set_feed_addon_enabled`
    # 是两套实现，而那处已经为"两处各有一份同名 addon ⇒ 点了开关毫无反应"修过一次
    # —— 只修一处的后果就是同一个 bug 在 DLSS5 / 第一人称这两个开关上继续存在。
    moved, removed = _sync_addon_location(source_dir, target_dir, tuple(globs))
    return {"ok": True, "component": component, "enabled": enabled,
            "moved": moved, "removed": removed}


UNIFIED_PANEL_ADDON = "endfieldmodcontroller.addon64"


def minimal_injection_status(config: AppConfig) -> dict[str, Any]:
    """「统一管理器」现在的状态：开关值 / 面板在根目录还是被停用。"""
    base = config.dlss5_path
    disabled = base / ADDON_DISABLED_DIR
    return {
        "enabled": bool(getattr(config, "minimal_injection", False)),
        "panel_active": (base / UNIFIED_PANEL_ADDON).is_file(),
        "panel_parked": (disabled / UNIFIED_PANEL_ADDON).is_file(),
        "addon": UNIFIED_PANEL_ADDON,
    }


def apply_minimal_injection(config: AppConfig,
                            log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """按 `config.minimal_injection`（启动页「统一管理器」）铺上 / 收走面板。

    两层**都真的动**（用户准则：「那些滑块要真的有用，不要就做表面功夫」）：
    文件层把面板 addon 在 `runtime\\dlss5\\` 与 `_disabled\\` 之间搬；
    配置层在关掉时把「Mod 快捷键锁定」一并关掉（否则用户按 Mod 原键没反应、
    面板又不存在 —— 两边都没了）。
    """
    want = bool(getattr(config, "minimal_injection", False))
    actions: list[str] = []
    warnings: list[str] = []
    base = config.dlss5_path
    disabled = base / ADDON_DISABLED_DIR

    def emit(text: str) -> None:
        if log is not None:
            try:
                log(text)
            except Exception:  # noqa: BLE001 - 日志失败绝不影响动作
                pass

    try:
        disabled.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {"ok": False, "enabled": want, "actions": [],
                "warnings": [msg("launch.disabled_dir_failed", error=exc)], "moved": [],
                "status": minimal_injection_status(config),
                "message": msg("launch.disabled_dir_failed", error=exc)}

    source_dir, target_dir = (disabled, base) if want else (base, disabled)
    moved, removed = _sync_addon_location(source_dir, target_dir, (UNIFIED_PANEL_ADDON,))
    if want:
        if not (base / UNIFIED_PANEL_ADDON).is_file():
            warnings.append("面板没能在 ReShade 目录就位（随包资产缺失？）⇒ 游戏里不会出现统一管理器")
        else:
            actions.append("统一管理器已就位（ReShade 面板 + 统一管理器面板）")
    else:
        actions.append("统一管理器已关闭：面板已从 ReShade 目录移走")
        # ★ 用户 2026-10-06：「如果这个不开，锁快捷键强制关」
        if bool(getattr(config, "hotkey_takeover", False)):
            config.hotkey_takeover = False
            try:
                config.save()
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"写配置失败（锁键可能没关干净）: {exc}")
            emit("统一管理器已关闭 → 一并关闭「Mod 快捷键锁定」（Mod 原键恢复可用）")
            actions.append("「Mod 快捷键锁定」已强制关闭")
    if removed:
        emit(f"统一管理器: 清掉多余副本 {', '.join(removed)}")
    return {
        "ok": not warnings,
        "enabled": want,
        "actions": actions,
        "warnings": warnings,
        "moved": sorted(set(moved)),
        "status": minimal_injection_status(config),
        "message": "；".join(actions) if actions else msg("launch.unified_panel_confirmed"),
    }


def set_feed_addon_enabled(
    config: AppConfig,
    enabled: bool,
    *,
    log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """单独启停「喂帧组件」`dlss5-feed.addon64`（移动文件，**可逆**；不动 preset / shader）。

    与 `set_component_addons` 同一套机制（底座根目录 ↔ `_disabled` 子目录，ReShade 只加载
    根目录里的 `*.addon`/`*.addon64`），但**粒度更细**：只动这一个文件，避免把
    `renodx-dlss5*.addon64` / 汉化一起停掉。

    为什么需要它：在**游戏自带 DLSS**（`sl.interposer.dll` / 游戏原版 `nvngx_dlss.dll`）的机器上，
    `dlss5-feed` 组件自己就会在日志里建议「这个项目是给没有 DLSS 的游戏用的 —— 用游戏自己的
    DLSS，并移除 dlss5-feed.addon64」；留着它会与游戏自己的 DLSS（以及第三方 NGX 注入器）
    抢同一条 NGX 链路。用户 2026-10-01 要求这件事**自动做掉**（默认开启、设置页可关掉）。
    """
    base = config.dlss5_path
    disabled = base / ADDON_DISABLED_DIR
    try:
        disabled.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {"ok": False, "enabled": enabled, "moved": [],
                "message": msg("launch.disabled_dir_failed", error=exc)}
    source_dir, target_dir = (disabled, base) if enabled else (base, disabled)
    moved: list[str] = []
    removed: list[str] = []
    for pattern in FEED_ADDON_GLOBS:
        for path in sorted(source_dir.glob(pattern)):
            target = target_dir / path.name
            if target.exists():
                # ⚠️ **目标已存在不能只是 `continue`**（2026-10-02 反馈者 31002 的现场）：
                # 他那台机器 `runtime\dlss5\` 与 `_disabled\` 里**各有一份**
                # `dlss5-feed.addon64`（大概是"放回"时用复制而不是移动、或手工拷回来的）。
                # 于是 `feed_addon_status` 说"启用中"（走进停用分支）、这里说"无需停用"，
                # 两个判据互相矛盾 ⇒ **什么也没做** ⇒ ReShade 一直加载着 feed，
                # 与 `renodx-dlss5` 抢同一条 NGX 链路 ⇒ 游戏 42 秒静默退出。
                # 目标位置**已经是我们想要的状态** ⇒ 把源位置这份多余的删掉，才算真到位。
                try:
                    path.unlink()
                except OSError as exc:
                    return {"ok": False, "enabled": enabled, "moved": moved, "removed": removed,
                            "message": msg("launch.extra_copy_cleanup_failed",
                                           name=path.name, error=exc)}
                removed.append(path.name)
                if log is not None:
                    try:
                        log(f"喂帧组件 dlss5-feed: 清掉多余副本 {path.name}（两处各有一份）")
                    except Exception:  # noqa: BLE001
                        pass
                continue
            try:
                shutil.move(str(path), str(target))
            except OSError as exc:
                return {"ok": False, "enabled": enabled, "moved": moved,
                        "message": msg("launch.move_failed", name=path.name, error=exc)}
            moved.append(path.name)
            if log is not None:
                try:
                    log(f"喂帧组件 dlss5-feed: {'放回' if enabled else '停用'} {path.name}")
                except Exception:  # noqa: BLE001
                    pass
    action = msg("launch.feed_action_restore") if enabled else msg("launch.feed_action_stop")
    return {
        "ok": True,
        "enabled": enabled,
        "moved": moved,
        "removed": removed,
        "message": (msg("launch.feed_addon_moved", action=action,
                        files=", ".join(moved)) if moved
                    else (msg("launch.feed_addon_cleaned", count=len(removed),
                              files=", ".join(removed)) if removed
                          else msg("launch.feed_addon_noop", action=action))),
    }


def feed_addon_status(config: AppConfig) -> dict[str, Any]:
    """喂帧组件 `dlss5-feed.addon64` 现在在哪（根目录 = 启用中；`_disabled` = 已停用）。"""
    base = config.dlss5_path
    disabled = base / ADDON_DISABLED_DIR
    active = [p.name for pattern in FEED_ADDON_GLOBS for p in base.glob(pattern)]
    inactive = [p.name for pattern in FEED_ADDON_GLOBS for p in disabled.glob(pattern)]
    return {
        "active": sorted(active),
        "disabled": sorted(inactive),
        "on": bool(active),
        "present": bool(active or inactive),
    }


# 唯一真源的内容在这里登记（放在 globs 三兄弟都定义好之后）。
COMPONENT_ADDON_GLOBS.update({
    "dlss5": DLSS5_ADDON_GLOBS,
    "firstperson": FIRSTPERSON_ADDON_GLOBS,
})


def component_addon_status(config: AppConfig) -> dict[str, Any]:
    """各插件的 addon 是否在位。

    ⚠️ **必须覆盖 `set_component_addons` 支持的每一个组件**（2026-10-06 的教训）：
    `ensure_injections` 会按组件名取 `status[component]`，这里少登记一个就是 `KeyError`
    ⇒ 用户看到「**launch failed: 'mfg'**」，而且**一键启动直接失败**。
    新增组件时**两处一起加**（本函数 + `ensure_injections` 的组件循环）。
    """
    base = config.dlss5_path
    disabled = base / ADDON_DISABLED_DIR

    def probe(globs: tuple[str, ...]) -> dict[str, Any]:
        active: list[str] = []
        inactive: list[str] = []
        for pattern in globs:
            active.extend(p.name for p in base.glob(pattern))
            inactive.extend(p.name for p in disabled.glob(pattern))
        return {"active": sorted(active), "disabled": sorted(inactive), "on": bool(active)}

    return {name: probe(globs) for name, globs in COMPONENT_ADDON_GLOBS.items()}
