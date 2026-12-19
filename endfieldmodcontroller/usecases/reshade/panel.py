# SPDX-License-Identifier: AGPL-3.0-only
"""我们自己那个游戏内面板：能不能用、装到哪、怎么装、怎么清理旧位置。

⚠️ 2026-11-29 起统一面板默认由**外部覆盖层**承载（`panel_backend="overlay"`），
本模块只在显式回退成 `"reshade"` 时才往 ReShade 目录写 addon 与 `actions.tsv`。

⚠️ **addon 必须放在 ReShade 自己的 base 目录**（2026-10-01 实测证据，见
`lesson 0muovz4ap`）：ReShade 6.8 的日志写死了
`Searching for add-ons (*.addon, *.addon64) in '<d3d12.dll 所在目录>'` ——
此前代码把面板写进 `runtime\\reshade\\Addons\\`、`runtime\\migoto\\Addons\\`，
两处都不在搜索范围内，于是"键被改死了、面板却不存在"，用户的 Mod 快捷键全没了。
所以部署目标是 :func:`panel_base_dirs` 给出的目录（dlss5 优先，能定位到游戏目录时再补一份）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...reshade import constants as _c
from ...messages import msg

from . import detect as _detect


def built_addon_path(ports) -> Path | None:
    """随包的自研面板 addon 在哪（找不到时**由调用方记日志**，绝不静默）。"""
    return ports.layout.built_addon_path()


def reshade_base_wanted(ports, config: Any) -> tuple[bool, str]:
    """当前配置下，ReShade 底座（`d3d12.dll`）**到底会不会被注入进程**？（2026-10-06 加）

    **判据唯一来源**：`launcher.dlss5_injection_targets()` 是按这个条件决定列不列底座的
    —— 那边原本自己写了一遍，这里再写一遍就等着两边漂移（历史教训：「下载侧与激活侧
    必须共用同一判据」）。所以两边都调这里。

    为什么需要它：反馈者（数据根 `G:\\`）把「DLSS5 神经渲染」和「第一人称视角」**都关了**，
    于是注入库里只剩 EFMI 的 `d3d11.dll`、**没有一个 ReShade 底座** ⇒ 游戏里根本没有面板；
    而「Mod 快捷键锁定」照样把 Mod 的 `[Key*]` 改写成 `VK_F24` ⇒ **键被锁死、面板却不存在**
    （用户感受就是「皮肤打不进去」）。这正是 2026-10-01 那次事故的翻版，只是换了一条路径。

    两个入口（DLSS5 神经渲染 / 第一人称视角）**任意一个开着**就要底座。
    """
    # ★ Lite 版本**不含 ReShade** ⇒ 一个底座都不注入（底座/面板/锁键/总闸全从这一处跟着关）。
    if ports.environment.is_lite():
        return False, "轻量版不含 ReShade"
    # ★★ **总闸优先**（2026-10-09）：「禁用所有 ReShade 注入」开着就一个底座都不注入 ——
    #    这正是用户明说的效果（「这个开了之后就像现在 dlss4 的那个一样阻止所有 reshade 注入」）。
    #    放在最前面：它必须**压过** minimal_injection 与三个 addon 开关，否则用户点了总闸
    #    却发现"面板还在"，那就等于没生效。
    if bool(getattr(config, "reshade_disabled", False)):
        return False, ("「禁用所有 ReShade 注入」开着 ⇒ 不会注入 ReShade 底座"
                       "（DLSS5 神经渲染 / 第一人称视角 / 统一管理器面板"
                       "都因此不可用）")
    if bool(getattr(config, "minimal_injection", False)):
        return True, ""                      # 最小注入模式**就是**只要底座 + 面板
    if (bool(getattr(config, "dlss5_addon_enabled", True))
            or bool(getattr(config, "firstperson_addon_enabled", True))):
        return True, ""
    return False, ("「DLSS5 神经渲染」「第一人称视角」两者都关着 "
                   "⇒ ReShade 底座不会被注入，游戏里没有面板")


def panel_base_dirs(ports, config: Any) -> list[Path]:
    """面板要落地的目录（按优先级）。

    * **`xxmi_extra`（推荐方式）**：base = DLSS5 目录（`d3d12.dll` 的家），只装那儿一份
      —— 游戏目录里既不需要、也不该多出文件（用户的规矩：不往游戏本体目录塞东西）。
    * **`external`（用户自己在游戏目录装了 ReShade）**：base 就是游戏目录，那里也装一份。
    * **`none`（不注入 ReShade）**：没有 base，**一个地方都不装**（面板也没法出现，
      所以 `takeover_possible` 会拒绝锁键）。
    """
    injection = str(getattr(config, "reshade_injection", "") or "").lower()
    if injection not in {"external", "xxmi_extra"}:
        return []
    dirs: list[Path] = [config.dlss5_path]
    if injection == "external":
        try:
            game_dir = _detect.detect_game_dir(ports, config, allow_scan=False)
        except Exception:  # noqa: BLE001 - 探测失败不该拦住部署
            game_dir = None
        if game_dir is not None:
            resolved = Path(game_dir)
            if all(str(resolved).lower() != str(item).lower() for item in dirs):
                dirs.append(resolved)
    return dirs


def takeover_possible(ports, config: Any) -> tuple[bool, str]:
    """现在这套配置下，面板真的能出现在游戏里吗？（"锁键"必须先过这一关）

    教训（2026-10-01）：把用户原本能用的东西改成"由我们中转"之前，必须先证明
    中转件真的会被加载。所以只要有一条不满足，调用方就**不许**改写 Mod 热键。

    ⚠️ **2026-10-06 补第四条**：以前只查"配置文件在不在磁盘上"，没查"**这次会不会真的注入**"。
    反馈者把 DLSS5 与第一人称都关掉后，注入库里连 `d3d12.dll` 都没有（面板住在 ReShade 里）
    —— 文件在磁盘上当然还在，判据就放行了，于是"键锁死了、面板不存在"。
    """
    injection = str(getattr(config, "reshade_injection", "") or "").lower()
    if injection not in {"external", "xxmi_extra"}:
        return False, "当前设置为「不注入 ReShade」，游戏里没有面板可供操作"
    wanted, why = reshade_base_wanted(ports, config)
    if not wanted:
        return False, why
    dll = config.reshade_dll_path
    if dll is None or not ports.files.is_file(dll):
        return False, "找不到 ReShade 底座 d3d12.dll"
    if built_addon_path(ports) is None:
        return False, "随包的面板 addon 文件缺失（安装不完整）"
    return True, ""


def panel_status(ports, config: Any) -> dict[str, Any]:
    """面板现状（自检 / 界面共用一套判据）。"""
    backend = str(getattr(config, "panel_backend", "overlay") or "overlay").strip().lower()
    if backend == "overlay":
        enabled = bool(getattr(config, "panel_enabled", True))
        return {
            "base_dir": "",
            "addon": "",
            "addon_present": False,
            "actions_present": False,
            "built_addon": "",
            "backend": "overlay",
            "possible": enabled,
            "reason": "" if enabled else msg("panel.overlay_disabled"),
            "ready": enabled,
        }
    base = config.dlss5_path
    addon = base / _c.ADDON_NAME
    actions = base / "actions.tsv"
    possible, reason = takeover_possible(ports, config)
    return {
        "base_dir": str(base),
        "addon": str(addon),
        "addon_present": ports.files.is_file(addon),
        "actions_present": ports.files.is_file(actions),
        "built_addon": str(built_addon_path(ports) or ""),
        "possible": possible,
        "reason": reason,
        "ready": possible and ports.files.is_file(addon) and ports.files.is_file(actions),
    }


def cleanup_legacy_panels(ports, config: Any, *,
                          log: Callable[[str], None] | None = None) -> list[str]:
    """删掉以前放在错误目录里的那一份面板（只删我们自己命名的文件）。"""
    removed: list[str] = []
    stale_dirs = [config.reshade_runtime_path / "Addons", config.reshade_runtime_path]
    for directory in stale_dirs:
        for name in _c.LEGACY_ADDON_NAMES + (_c.ADDON_NAME,):
            target = directory / name
            if not ports.files.is_file(target):
                continue
            # 别把新位置的文件删了（两个目录理论上不会重叠，防一手）
            if any(
                str(target).lower() == str(base / _c.ADDON_NAME).lower()
                for base in panel_base_dirs(ports, config)
            ):
                continue
            try:
                ports.files.unlink(target)
                removed.append(str(target))
                if log is not None:
                    log(f"清理旧位置的面板: {target}")
            except OSError as exc:
                if log is not None:
                    log(f"清理旧面板失败（忽略）: {target} -> {exc}")
    return removed


def deploy_panel(ports, config: Any, controller_dir: Path, *,
                 log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把统一面板装进 ReShade 会读的目录。

    写三样东西到每个 base 目录：`endfieldmodcontroller.addon64`、`actions.tsv`、
    `user_ini_path.txt`（addon 靠最后这个找到 `d3dx_user.ini`）。
    任何一步失败都**记进结果与日志**，绝不静默跳过（这正是上次翻车的地方）。
    """
    # Lite 不写任何 ReShade 文件：面板 addon / actions.tsv 都不该落进 dlss5 目录。
    if ports.environment.is_lite():
        return {"addon_source": "", "base_dirs": [], "deployed": [], "warnings": [],
                "possible": False, "reason": msg("common.lite_no_reshade"),
                "takeover": False, "action_count": 0}
    # 2026-11-29：统一面板默认改由**外部覆盖层**承载（`config.panel_backend = "overlay"`）。
    # 这里加一道闸，让七个调用点（启动自检 / 完整性 / 一键启动 / 修复 …）一处都不用改：
    # 只有显式回退成 "reshade" 时才继续往 ReShade 目录写 addon 与 actions.tsv。
    backend = str(getattr(config, "panel_backend", "overlay") or "overlay").strip().lower()
    if backend != "reshade":
        return {"addon_source": "", "base_dirs": [], "deployed": [], "warnings": [],
                "possible": False,
                "reason": msg("reshade.overlay_backend", backend=backend),
                "takeover": False, "action_count": 0}
    addon_source = built_addon_path(ports)
    actions_source = Path(controller_dir) / "actions.tsv"
    deployed: list[str] = []
    warnings: list[str] = []

    def note(message: str) -> None:
        warnings.append(message)
        if log is not None:
            log(message)

    if addon_source is None:
        note("面板 addon 文件缺失：没有可部署的 endfieldmodcontroller.addon64")
    if not ports.files.is_file(actions_source):
        note(f"动作清单缺失：{actions_source}（先跑一次「一键启动」/「热重载」）")

    cleanup_legacy_panels(ports, config, log=log)

    for base in panel_base_dirs(ports, config):
        try:
            ports.files.mkdir(base)
        except OSError as exc:
            note(f"创建目录失败 {base}: {exc}")
            continue
        if addon_source is not None:
            target = base / _c.ADDON_NAME
            try:
                ports.files.copy(addon_source, target)
                deployed.append(str(target))
            except OSError as exc:
                # 游戏/XXMI 正在运行时会占住这个文件；这不是致命错误，
                # 但要留痕（下次一键启动会再试一遍）。
                note(f"写入面板失败 {target}: {exc}")
        if ports.files.is_file(actions_source):
            try:
                ports.files.copy(actions_source, base / "actions.tsv")
            except OSError as exc:
                note(f"写入 actions.tsv 失败 {base}: {exc}")
        try:
            ports.files.write_text(
                base / "user_ini_path.txt", str(config.user_ini_path),
                encoding="utf-8", newline="\n")
        except OSError as exc:
            note(f"写入 user_ini_path.txt 失败 {base}: {exc}")

    possible, reason = takeover_possible(ports, config)
    # `panel_info.txt` 的 `takeover` 字段只有**一个**含义：Mod 原键到底有没有被锁住 ——
    # 面板靠它决定要不要显示"原键被锁、面板按键不会生效"那条橙色警告。
    # 2026-10-02：锁键动作已停用（见 `core.HOTKEY_LOCK_ENABLED` 的说明）⇒ 恒为 0，
    # 于是面板不会误报"按键不会生效"（它现在是直接发原键的遥控器）。
    takeover = (
        ports.environment.hotkey_lock_enabled()
        and bool(getattr(config, "hotkey_takeover", False))
        and possible
    )
    action_count = 0
    if ports.files.is_file(actions_source):
        # 读与数行都是「怎么动手」，一律经 files 端口（原来这里自己 open 一份文件）。
        try:
            text = ports.files.read_text(actions_source, errors="replace")
            action_count = max(0, len(text.splitlines()) - 1)
        except OSError:
            action_count = 0
    info_text = (
        f"takeover={'1' if takeover else '0'}\n"
        f"actions={action_count}\n"
        f"generated={ports.environment.now_stamp()}\n"
        f"base={config.dlss5_path}\n"
    )
    for base in panel_base_dirs(ports, config):
        try:
            ports.files.write_text(base / "panel_info.txt", info_text,
                                   encoding="utf-8", newline="\n")
        except OSError:
            pass

    return {
        "addon_source": str(addon_source) if addon_source else "",
        "base_dirs": [str(item) for item in panel_base_dirs(ports, config)],
        "deployed": deployed,
        "warnings": warnings,
        "possible": possible,
        "reason": reason,
        "takeover": takeover,
        "action_count": action_count,
    }
