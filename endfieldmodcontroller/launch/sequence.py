# SPDX-License-Identifier: AGPL-3.0-only
"""启动序列本体：环境、命令行、预览/真实启动、官方 GUI。"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Any, Mapping

from .. import activation
from .. import core
from .. import dependencies
from .. import diagnostics
from .. import edition
from .. import integrity
from .. import runtime_deps
from .. import reshade_integration
from ..config import AppConfig

from . import errors as _errors
from . import state as _state
from . import procs as _procs
from . import spawn as _spawn
from . import addons as _addons
from . import reshade_runtime as _reshade_runtime
from . import dlss5_targets as _dlss5_targets
from . import efmi_layout as _efmi_layout
from . import efmi_globals as _efmi_globals
from . import importers as _importers
from . import xxmi_config as _xxmi_config

def launch_env_from(
    base: Mapping[str, str],
    config: AppConfig,
    *,
    existing_reshade: bool = False,
) -> dict[str, str]:
    """纯函数：在给定的环境快照上算出启动要用的环境变量（**不读 `os.environ`**）。

    抽出来是为了可测：给什么 `base` 就得到什么结果，没有进程级副作用；
    唯一读环境的地方是下面的 `build_launch_env`。
    """
    env = dict(base)
    if existing_reshade:
        # Let the existing game-directory ReShade keep its own base path.
        env.pop("RESHADE_BASE_PATH_OVERRIDE", None)
        env.pop("RESHADE_DISABLE_LOADING_CHECK", None)
    else:
        env["RESHADE_BASE_PATH_OVERRIDE"] = str(config.reshade_runtime_path)
        env["RESHADE_DISABLE_LOADING_CHECK"] = "1"
    env["ENDFIELDMODCONTROLLER_USER_INI"] = str(config.user_ini_path)
    return env


def build_launch_env(config: AppConfig, *, existing_reshade: bool = False) -> dict[str, str]:
    """壳：把当前 `os.environ` 交给纯函数 `launch_env_from`。"""
    return launch_env_from(os.environ, config, existing_reshade=existing_reshade)

def build_launch_command(config: AppConfig, *, start_game: bool = False) -> list[str]:
    launcher = config.xxmi_launcher_path
    if launcher is None:
        raise _errors.LaunchError("XXMI Launcher path is not configured")
    nogui = bool(getattr(config, "launch_nogui", False))
    if not start_game and not nogui:
        # 默认：只开 XXMI 窗口，由用户自己点 Start。
        #
        # ⚠️ 2026-11-29 回滚记录（v1.6.4 → v1.6.5）：v1.6.4 曾**无条件**改成
        #   `--nogui --xxmi EFMI <game>`（无界面直启），用户实测**拉不起来终末地**。
        #   本机对照实验定位到：`--nogui` 下 XXMI 仍会弹「性能提示」这类**模态框**，
        #   而那时没有主窗口 ⇒ 用户看不见、也点不到 ⇒ 流程永远卡在"启动游戏之前"
        #   （EMC 日志停在「进程监视启动」，之后没有「检测到游戏进程」）。
        #   所以改成**开关**（`launch_nogui`，默认关）：默认走看得见的窗口方式。
        return [str(launcher)]
    game_exe = config.game_exe_path
    return core.build_xxmi_launch_command(launcher, game_exe, nogui=nogui)


def launch_official_gui(config: AppConfig) -> dict[str, Any]:
    """Open the official XXMI Launcher GUI with the EFMI package selected.

    This deliberately avoids EndfieldModController's custom 3DMigoto loader,
    bootstrap DLL, ReShade proxy deployment and game-directory edits.  It only
    stages the selected mods into the official XXMI/EFMI ``Mods`` folder and
    starts the official XXMI Launcher window; the user then uses XXMI's own
    EFMI interface to start the game.
    """
    config.ensure_dirs()
    # Prevent an old custom loader from injecting a second 3DMigoto proxy.
    try:
        _procs._stop_locked_files_processes(config)
    except Exception as exc:  # noqa: BLE001
        _state._append_log(config, f"清理旧 loader 失败（继续启动官方 XXMI）: {exc}")

    # 先把「手动放进 Mods 目录的 Mod」收编进来，再做 staging。
    #
    # 用户需求（原话）：「手动放进去的和库里的进行比对，如果库里已有，就在 UI 中显示
    # 那个开启，库里没有就把它放到库里，然后显示开启」。
    # 时机很关键：必须在下面对 Mods 的整目录清空**之前**执行，否则手动放的 Mod 会被
    # 直接清掉。收编后它们进入 selected_mods，本次 staging 就会正常生成 MC_* 产物。
    #
    # ★ 2026-10-06 用户要求把它**做成开关**（默认开）：「设置加个按钮，xxmi 自动清理
    #   非管理器插件，默认开，如果 xxmi 中有其他 mod，就反向同步到库里，然后直接删掉」。
    #   关掉 ⇒ `Mods\` 里的外来目录**原样保留**（给"我有特殊摆法"的用户留退路）。
    if not bool(getattr(config, "auto_adopt_manual_mods", True)):
        _state._append_log(config, "«自动收编 XXMI 里的外来 Mod» 已关闭：Mods 目录里的外来目录保持原样")
    else:
        try:
            synced = activation.import_manual_mods(config, log=lambda m: _state._append_log(config, m))
            if synced.get("found"):
                detail = (f"手动 Mod 同步: 收进库 {len(synced['imported'])} 个、"
                          f"库中已有 {len(synced['matched'])} 个")
                if synced.get("selected_added"):
                    detail += f"；已在界面勾选: {', '.join(synced['selected_added'])}"
                _state._append_log(config, detail)
        except activation.LibraryGuardError as exc:
            # 「不要动用户的 Mod 库」（用户 2026-10-01 硬规则）：staging 与库重叠时拒绝执行。
            _state._append_log(config, f"同步手动 Mod 已拒绝（保护 Mod 库）: {exc}")
        except Exception as exc:  # noqa: BLE001
            _state._append_log(config, f"同步手动 Mod 失败（已跳过，继续启动）: {exc}")

    # Mods 目录由控制器全权管理：最终只放"用户在 Mod 库勾选的那些"。
    # stage_and_prepare 会先清空整个 Mods 里的 `MC_*`（用户手动放的照样保留），再按选择生成。
    #
    # ⚠️ **一律 stage**（2026-10-02 改）：以前"没勾选 / 皮肤开关关着就**跳过** staging"，
    #    结果是**上一次的 `MC_*` 留在 Mods 里照样被 EFMI 加载**（幽灵 Mod）。现在统一传
    #    `Config.effective_selected_mods` —— 皮肤总开关关着 → 空 → 直接清空 Mods；
    #    一个都没勾 → 同样清空。
    selected_now = config.effective_selected_mods
    if not getattr(config, "efmi_injection", True):
        _state._append_log(config, "皮肤 Mod 已关闭：EFMI 照常注入，但不加载任何皮肤（Mods 将清空）")
    try:
        activation.stage_and_prepare(
            config.library_path,
            config.staging_mods_path,
            config.runtime_path,
            selected_ids=selected_now,
            hotkey_takeover=_addons.resolve_hotkey_takeover(config, config.controller_dir),
            allow_same_character=bool(getattr(config, "allow_same_character_mods", False)),
            prefer_internal_dependencies=bool(
                getattr(config, "prefer_internal_dependencies", True)
            ),
        )
        if selected_now:
            # 每次 staging 之后都刷新一次面板与动作清单（面板读的是 base 目录里的
            # actions.tsv —— 不刷新的话它显示的是上一轮选中的 Mod）。
            reshade_integration.deploy_panel(
                config, config.controller_dir, log=lambda m: _state._append_log(config, m)
            )
    except Exception as exc:  # noqa: BLE001
        _state._append_log(config, f"暂存所选 mod 失败: {exc}")

    # 拉起 XXMI **之前最后一刻**再做两件事（2026-10-01 现场加固，对应 memory 0mup0ktzd
    # 记的"写早了会被 XXMI 退出时覆盖"）：
    #   ① 兜住 Launcher 路径：留空/被删 → 找内置 → 没有就自动下载（用户明确要求）；
    #   ② 把 game_folder / active_importer / enabled_importers 再确认一次 ——
    #      顺序必须是「我们写 → 它启动 → 它保存」，反了就等于没写。
    # ★ 0：先收掉官方启动器（2026-11-28）。XXMI 自己会去停它、停不掉就抛
    #   `Failed to stop already running GRYPHLINK launcher process Games.exe`。
    try:
        _procs._stop_gryphlink_launcher(config)
    except _errors.LaunchError:
        raise
    except Exception as exc:  # noqa: BLE001 —— 收不掉也别把启动整个打断
        _state._append_log(config, f"关闭官方启动器失败（继续）: {exc}")
    try:
        available = _xxmi_config.ensure_xxmi_available(config)
        if available.get("changed"):
            _state._append_log(config, f"拉起 XXMI 前: {available.get('message')}")
        elif not available.get("ok"):
            _state._append_log(config, f"WARN 拉起 XXMI 前: {available.get('message')}")
    except Exception as exc:  # noqa: BLE001
        _state._append_log(config, f"拉起 XXMI 前准备 Launcher 失败（继续）: {exc}")
    try:
        folder_state = _xxmi_config.ensure_xxmi_game_folder(config, log=lambda m: _state._append_log(config, m))
        if folder_state.get("changed"):
            _state._append_log(config, f"拉起 XXMI 前补写配置: {folder_state.get('message')}")
        elif not folder_state.get("ok"):
            _state._append_log(config, f"WARN 拉起 XXMI 前: {folder_state.get('message')}")
    except Exception as exc:  # noqa: BLE001
        _state._append_log(config, f"拉起 XXMI 前补写 XXMI 配置失败（继续）: {exc}")

    launcher = config.xxmi_launcher_path
    if launcher is None or not launcher.is_file():
        raise _errors.LaunchError(
            "找不到可用的 XXMI Launcher。到「依赖」页点「自动安装/更新」装好内置 XXMI，"
            "或在设置页填上你自己的 XXMI Launcher 路径。"
        )

    # 用 os.startfile 启动 = **字面意义上的"双击"**：Windows 走 shell 关联，
    # 工作目录 / 权限 / 环境变量全部按系统默认来，不再受本 Python 进程影响。
    # 之前用 subprocess / ShellExecuteW 时，cwd、CREATE_NO_WINDOW、
    # os.environ.copy() 都会把控制器的进程属性带过去，实测会让游戏起不来。
    _state._append_log(config, f"以系统默认方式启动 XXMI: {launcher}")
    try:
        os.startfile(str(launcher))  # type: ignore[attr-defined]
        process = None
    except OSError as exc:  # noqa: PERF203
        if getattr(exc, "winerror", None) == 740:
            raise _errors.LaunchError(
                "XXMI Launcher 需要管理员权限。请关闭本控制器，"
                + _state.elevated_start_hint() + "后重试。"
            ) from exc
        raise
    # 启动崩溃监控：游戏是 XXMI 拉起来的，这里起个后台线程等进程出现、跟踪到退出，
    # 自动把崩溃现场（CrashSight / 崩溃栈 / 模块清单 / 注入快照）写成报告。
    try:
        from .. import crashwatch

        crashwatch.start_watch(config, log=lambda msg: _state._append_log(config, msg))
    except Exception as exc:  # noqa: BLE001
        _state._append_log(config, f"启动崩溃监控失败: {exc}")
    return {
        "mode": "official_xxmi_gui",
        "command": [str(launcher)],
        "pid": None,
        "elevated": False,
        "message": "已以系统默认方式（等同双击）打开 XXMI Launcher；请在它的 EFMI 界面里启动游戏。",
    }


def install_missing_dependencies(config: AppConfig) -> list[dict[str, Any]]:
    """Install dependencies required by the current selection but not present locally."""
    mods = core.scan_library(config.library_path, config.staging_mods_path)
    selected = set(config.selected_mods or [])
    if selected:
        mods = [mod for mod in mods if mod.id in selected or mod.is_dependency]
    required = core.collect_required_dependency_names(mods)
    manifest = dependencies.load_manifest(config.dependency_manifest_path)
    missing = dependencies.select_missing_dependencies(manifest, config.library_path, required)
    if not missing:
        return []
    return [result.__dict__ for result in dependencies.update_all(missing, config.library_path, dry_run=False, enabled_only=False)]


def launch(
    config: AppConfig,
    *,
    dry_run: bool = True,
    start_game: bool = False,
    inject_timeout: float = 60.0,
) -> dict[str, Any]:
    config.ensure_dirs()
    # Lite 不含 ReShade：下面 prepare_reshade_runtime / sync_effective_reshade_ini 全跳过
    #（它们都会往 runtime\reshade 写 ReShade 文件，Lite 一个都不写）。
    lite = edition.is_lite()
    # ★ 注入现场时间线·**时机 1／5：一键启动最开始**（用户 2026-10-05 要求：
    #   「在一键启动最开始和 xxmi 拉起后和终末地启动后和终末地关闭和崩溃后都要收注入列表」）。
    #   此刻还没净化、还没写注入库，记的是"**这一趟出发前**"的状态 —— 与后面四个点一比，
    #   就能看出"注入库/游戏目录是被谁、在什么时候改掉的"（`0xC0000135` 的两种来源只有
    #   时间线分得开：真缺依赖 vs 进程内 `LoadLibrary` 失败后异常传播成退出码）。
    if not dry_run:
        try:
            from .. import injecttrace

            injecttrace.record(config, phase="launch-begin",
                               log=lambda message: _state._append_log(config, message))
        except Exception as exc:  # noqa: BLE001 —— 取证失败绝不能影响启动
            _state._append_log(config, f"注入时间线: 记录失败（忽略）: {exc}")
    # 防多开：真的要启动游戏时，先确认没有别的事例在跑
    if not dry_run and start_game:
        state = _procs.check_game_multi_instance(config)
        if state["blocked"]:
            raise _errors.LaunchError(state["message"])
        if state["running"]:
            _state._append_log(config, f"⚠ {state['message']}")
    _state.set_launch_stage("正在检查游戏目录与注入库…")
    game_dir = reshade_integration.detect_game_dir(config)
    if not dry_run:
        diagnostics.begin_launch(config, "xxmi", game_dir=game_dir)
    if config.use_builtin_runtime and not dry_run:
        builtin_results: list[Any] = []
        try:
            _state.set_launch_stage("正在检查随包组件与运行库…")
            builtin_results = runtime_deps.ensure_all(
                config,
                progress=lambda current, total, key, status: _state._append_log(config, f"builtin {key}: {status}"),
            )
        except Exception as exc:  # noqa: BLE001
            _state._append_log(config, f"builtin runtime install failed: {exc}")
        # ★ 缺内置组件 ⇒ **立刻停下**，把它交给「下载」页（2026-11-28 用户现场：
        #   「一键启动要是要安装应该调到下载安装，而不是卡在那」）。
        #   `ensure_all(force=False)` 现在遇到"本地没有"只报 update_available，不再下载；
        #   但启动继续走下去只会撞上"找不到 XXMI Launcher"之类的半截失败 —— 所以这里
        #   如实中止，让前端把用户送到「下载」页（那边有进度、速度、线路切换）。
        #   Poser 是可选插件（required=False），缺它不拦启动。
        blocking = {"XXMI", "XXMI-Libs", "EFMI"}
        need_download = [r.key for r in builtin_results
                         if str(getattr(r, "status", "")) == "update_available"
                         and str(getattr(r, "key", "")) in blocking]
        if need_download:
            names = "、".join(need_download)
            _state._append_log(config, f"缺少内置组件：{names} —— 已停止启动，请到「下载」页下载")
            raise _errors.LaunchError(
                f"缺少内置组件：{names}。已停止启动（不在启动流程里下载）—— "
                f"到「下载」页点「下载并补齐组件」装好再启动。"
            )

    dependency_updates: list[dict[str, Any]] = []
    if not dry_run:
        # Install dependencies before staging so newly installed libraries are
        # copied into the active Mods directory in the same launch.
        try:
            dependency_updates = install_missing_dependencies(config)
        except Exception as exc:  # noqa: BLE001
            _state._append_log(config, f"missing dependency install failed: {exc}")

    if not dry_run:
        # ★ 触摸形变 Mod（EndfieldJiggle）**在一键启动这条路上真正生效的关键**（2026-10-19）：
        #   它已经改成 Mod 库里的一个普通辅助 Mod，所以必须在 stage **之前**把它放进库
        #   （没有就自动装；旧版直接铺在 Mods 顶层的会被收进库）—— 之后 stage_and_prepare
        #   按 `selected_mods` 一并铺进 `Mods`。
        #   以前只有 `initialize.ensure_all` 那条路（"检查/修复完整性"按钮）会部署它，
        #   而 `launcher.launch` 根本不调 initialize ⇒ 用户反馈"一键启动不行、得手动移进 Mods"。
        try:
            from .. import efmi_jiggle

            touch = efmi_jiggle.ensure_in_library(
                config, log=lambda message: _state._append_log(config, message))
            if touch.get("changed"):
                _state._append_log(config, str(touch.get("message") or ""))
        except Exception as exc:  # noqa: BLE001 —— 可选 Mod，失败绝不能拦启动
            _state._append_log(config, f"WARN EndfieldJiggle 自动安装失败（继续启动）: {exc}")
        _state.set_launch_stage("正在重建 Mod 目录（按当前勾选，可能要复制较大的 Mod）…")
        activation.stage_and_prepare(
            config.library_path,
            config.staging_mods_path,
            config.runtime_path,
            selected_ids=config.effective_selected_mods,
            hotkey_takeover=_addons.resolve_hotkey_takeover(config, config.controller_dir),
            allow_same_character=bool(getattr(config, "allow_same_character_mods", False)),
            prefer_internal_dependencies=bool(
                getattr(config, "prefer_internal_dependencies", True)
            ),
            # 把 staging 的警告（复制失败、旧产物没删干净）写进启动日志 ——
            # 这样"某个 Mod 没就绪"能查到原因，而不是只看到一句无头无尾的失败。
            log=lambda m: _state._append_log(config, m),
        )

    problems = config.validate()
    if problems:
        raise _errors.LaunchError("; ".join(problems))

    controller_dir = config.controller_dir
    if not dry_run and not (controller_dir / "actions.tsv").is_file():
        raise _errors.LaunchError("Controller files are missing. Run prepare first.")

    if config.auto_update_dependencies and not dry_run:
        manifest = dependencies.load_manifest(Path(config.dependency_manifest))
        dependency_updates += [r.__dict__ for r in dependencies.update_all(manifest, config.library_path, dry_run=False)]

    _state.set_launch_stage("正在准备注入环境…" if lite else "正在准备 ReShade 底座与游戏内面板…")
    if lite:
        # 同一套键的占位（前端照旧读这些字段），但不写任何 ReShade 文件。
        reshade = {"reshade_dir": "", "panel_dir": "", "addon": "", "actions_tsv": "",
                   "user_ini_path": str(config.user_ini_path), "deploy": {},
                   "skipped": "轻量版不含 ReShade"}
    else:
        reshade = _reshade_runtime.prepare_reshade_runtime(config, controller_dir)
    # 只读检测保留：Lite 用它告诉用户"残留会被启动前净化移走"。
    existing_reshade = reshade_integration.detect_existing_reshade(config)
    if not dry_run and game_dir is not None:
        diagnostics.log_runtime_snapshot(config, game_dir=game_dir)

    # —— 本方案唯一的注入路径 ——
    # 由 XXMI 在进程启动时把 DLSS5 的 d3d12.dll（唯一 ReShade 底座：DLSS5 +
    # 第一人称两个插件）和 EFMI 的 d3d11.dll（服装 Mod）一起注入。
    # 因此不再往游戏目录写任何文件，也不接管游戏目录里可能残留的旧 ReShade。
    integration: dict[str, Any] | None = None
    if existing_reshade is not None:
        _state._append_log(
            config,
            ("检测到游戏目录仍有 ReShade（" + str(existing_reshade.get("ini"))
             + "）—— 本版本不含 ReShade，启动前净化会把它移走（有备份、可还原）。")
            if lite else
            ("检测到游戏目录仍有 ReShade（"
             + str(existing_reshade.get("ini"))
             + "）——本方案不使用它，唯一底座由 XXMI 注入；"
             "建议用「清理游戏目录注入」把它停放，避免两个 ReShade 抢 hook。"),
        )

    # ★ 2026-12-02：**原版基线核对**，必须排在净化**之前** —— 净化会把 proxy 搬走，
    #   之后再判就分不清"是我们铺的"还是"别人铺的"。它只读 + 必要时刷新基线，
    #   任何异常都只记日志、**不阻断启动**（基线不是启动的前置条件）。
    if not dry_run:
        try:
            from .. import game_original

            baseline_state = game_original.preflight(
                config, log=lambda message: _state._append_log(config, message))
            _state._append_log(
                config,
                "原版基线: " + str(baseline_state.get("state") or "?")
                + "（" + str(baseline_state.get("message") or "") + "）",
            )
        except Exception as exc:  # noqa: BLE001
            _state._append_log(config, f"WARN 原版基线核对失败（继续启动）: {exc}")

    # ★ 2026-12-02：**着色器缓存与显卡驱动不匹配 → 自动改名让游戏重建**。
    #   用户原话：「这个应该自动处理，不用同意，只在日志提示，自动改」。
    #   判据只比时间（缓存早于驱动），不解析缓存内容；失败只记日志、不阻断启动。
    if not dry_run:
        try:
            from .. import pso_cache

            pso_state = pso_cache.check_and_clean(
                log=lambda message: _state._append_log(config, message))
            if pso_state.get("cleared"):
                _state._append_log(config, "着色器缓存: " + str(pso_state.get("message")))
        except Exception as exc:  # noqa: BLE001
            _state._append_log(config, f"WARN 着色器缓存检查失败（继续启动）: {exc}")

    # **一键启动前的自动净化**（2026-10-04 用户要求；设置页开关，默认开）。
    #
    # 原话：「在设置做个开关，一键还原终末地清除所有第三方注入，**默认开**，
    # 开了之后**不管是不是管理器注入的，都要去掉（要备份）**」。
    # 顺序**必须**在这里（`ensure_injections` 之前）：先把游戏目录里任何第三方注入
    # 痕迹备份移走、把系统原版补回，再由下面按当前开关重新铺我们自己那一份 ——
    # 反过来的话，刚铺好的注入会被当成"残留"清掉。
    # 只搬不删、写备份清单、随时可一键还原（`game_clean.restore`）。
    purged: set[str] | None = None      # 净化后的"干净基线"，用来算"铺回了哪些"
    missing_modules: list[str] = []     # 净化后缺失的系统模块（补不回原版时）
    if not dry_run:
        try:
            from .. import game_clean

            clean_report = game_clean.auto_clean_before_launch(
                config, log=lambda message: _state._append_log(config, message))
            if clean_report.get("moved"):
                _state._append_log(config,
                            f"启动前净化完成：移走 {len(clean_report['moved'])} 项；"
                            f"备份在 {clean_report.get('backup_dir')}（可在设置页一键还原）")
            # ★ 记下净化后的现场（用户 2026-10-05 要求：「净化后没有'**按开关铺回了哪些**'
            #   的显式说明也做一下」）：下面按开关铺回之后再扫一次，**差集**就是本次铺回来的
            #   —— 免得读日志的人把"我们又装回来的 poser/sbm"误判成"净化没生效"。
            purged = game_clean.injection_snapshot(config)
            missing_modules = list(clean_report.get("system_module_missing") or [])
        except Exception as exc:  # noqa: BLE001 —— 净化失败不能拦住启动
            _state._append_log(config, f"WARN 启动前净化失败（继续启动）: {exc}")

    # ★★★ 2026-12-04：**净化后缺系统模块 ⇒ 直接中止启动**。
    #   本地基线副本已废弃（proxy 移走后补不回原版）：缺 d3dcompiler_47 / vulkan-1
    #   还能把游戏拉起来，结果一定是崩溃。与其让用户去看崩溃，不如在这里挡住。
    #   ★ 2026-12-05 用户要求：中止**不再抛异常**（那只是把用户堵在一条死路红框里），
    #   改为返回结构化结果 —— 前端据此自动跳「下载」页从官方 CDN 补回，
    #   补完回启动页继续启动（`code=system_module_missing`）。
    blocked = _state.missing_modules_block(missing_modules)
    if blocked is not None:
        _state._append_log(config, "BLOCK 启动前中止：" + str(blocked["message"]))
        return blocked

    if not dry_run:
        injection_report = _importers.ensure_injections(config)
        reshade["injection_report"] = injection_report
        for warning in injection_report.get("warnings", []):
            _state._append_log(config, f"WARN 注入自检: {warning}")
        # ★ **净化后按开关铺回了哪些**（用户 2026-10-05 要求）：与净化后的基线求差集。
        #   `plugin/poser.dll`、`plugin/sbm.dll`、`d3dcompiler_47.dll`、`vulkan-1.dll` 这些
        #   是**我们按开关铺的**，不是"净化没生效"、也不是第三方残留 —— 不写清楚，
        #   读日志的人（包括我们自己排查崩溃时）就会把它当成污染源。
        if purged is not None:
            try:
                from .. import game_clean

                restored = sorted(game_clean.injection_snapshot(config) - purged)
            except Exception:  # noqa: BLE001
                restored = []
            if restored:
                shown = "、".join(restored[:12]) + ("…" if len(restored) > 12 else "")
                _state._append_log(
                    config,
                    f"净化后按当前开关重新铺设了 {len(restored)} 项：{shown}"
                    f"（这些是**我们要的**注入、不是第三方残留；不想让它们进来就去设置页"
                    f"关掉对应开关 —— Poser / 乳摇 / DLSS5 / 第一人称）")
        # ⚠️ **必须放在 `ensure_injections()` 之后**（2026-10-04 用户报「第一人称的中文没了」的根因）：
        # `initialize.ensure_all()` 会在这一步**重建** `dlss5\ReShade.ini`（里面才带
        # `[endfield-enhancer] Language=1` 与中文字体）；而上面 `prepare_reshade_runtime()`
        # 里的那次同步跑在它**之前** —— 源 ini 还不存在时同步只会静默返回 0，
        # 于是"生效的那份"（`runtime\reshade\ReShade.ini`，由 `RESHADE_BASE_PATH_OVERRIDE`
        # 决定）保持 addon 写的 `Language=0`（英文）⇒ 用户进游戏看到英文。
        # 这里再同步一次是**幂等**的，只补差异项，不会覆盖用户自己调过的值。
        # Lite 跳过：这一步写的就是 runtime\reshade\ReShade.ini（Lite 一个 ReShade 文件都不写）。
        if not lite:
            _reshade_runtime.sync_effective_reshade_ini(config, log=lambda message: _state._append_log(config, message))


    # ⚠ **2026-10-01 根因修复：EFMI 的 `skip_early_includes_load` 必须为 0。**
    #   EFMI 的 `d3dx.ini` 出厂默认是 `skip_early_includes_load = 1`（配套
    #   `config_initialization_delay = 0`）：**Mods/ 下的 ini 不在 DLL 初始化阶段加载**。
    #   而 `[Key*]` 段的**按键注册只发生在初始化阶段** ⇒
    #   **所有按键一律不生效** —— Mod 自己的键、我们面板发的合成键，全都收不到；
    #   可 `[Present]` / `[Constants]` 是**运行时**读取，所以照常工作。
    #   于是现象是「注入正常、面板能开、变量能读能写、每帧探针还在涨，但按什么都没反应」，
    #   极难往 ini 加载时机上想（2026-10-01 排查了整轮才定位，判据是
    #   `$mc_probe_frames` 在涨而 `$mc_hit_F13..F24` 与 `mc_last_wire` 恒为 0）。
    #   原先的纠正函数 `ensure_efmi_early_includes()` 挂在**已废弃**的
    #   `launch_migoto_loader()` 上（该函数全库无人调用），所以从来没执行过。
    if not dry_run:
        try:
            # ⚠️ 这里要的是 **EFMI 自己的 `d3dx.ini`**，所以直接取 `config.efmi_dir`。
            # 原来写的是 `config.auto_detect_migoto_loader()` —— 而 `auto_detect_migoto_loader`
            # 是 `config.py` 里的**模块级函数**、不是 `AppConfig` 的方法，于是每次都抛
            # `'AppConfig' object has no attribute 'auto_detect_migoto_loader'`、
            # 被下面的 except 吞成一句 WARN ⇒ **这段纠正从来没生效过**
            #（用户日志里 14:48 / 14:53 / 14:55 三次全是这个 WARN）。
            # 后果不小：不把 `skip_early_includes_load` 改回 0，`[Key*]` 段就不会在初始化阶段
            # 注册，**所有按键（Mod 自带的、我们面板发的）一律收不到**。
            efmi_dir = config.efmi_dir
            efmi_d3dx = (efmi_dir / "d3dx.ini") if efmi_dir else None
            if efmi_d3dx and efmi_d3dx.is_file() and _efmi_layout._has_efmi_core_config(efmi_d3dx) and _efmi_globals.ensure_efmi_early_includes(efmi_d3dx):
                _state._append_log(config, "EFMI: 已改为初始化阶段加载 Mods（否则 [Key*] 按键全部不注册）")
        except Exception as exc:  # noqa: BLE001 —— 纠正失败不能拦住启动
            _state._append_log(config, f"WARN EFMI 提前加载纠正失败: {exc}")

    integrity_report = {"ok": True, "failures": []}
    if not dry_run:
        integrity_report = integrity.check_integrity(config)
        if not integrity_report["ok"]:
            for failure in integrity_report["failures"]:
                _state._append_log(config, f"integrity missing: {failure['key']} -> {failure['path']}")
            integrity.repair_integrity(config, log=lambda message: _state._append_log(config, f"repair: {message}"))
            controller_dir = config.controller_dir
            reshade = _reshade_runtime.prepare_reshade_runtime(config, controller_dir)
            if config.dlss5_injection:
                _dlss5_targets.configure_dlss5_injection(config, enabled=True)
            integrity_report = integrity.check_integrity(config)
        if not integrity_report["ok"]:
            raise _errors.LaunchError("完整性检查失败: " + "; ".join(item["message"] for item in integrity_report["failures"]))
        _state._append_log(config, "完整性检查通过")

        # ★★ **修复流程之后必须再按配置对齐一次插件位置**（2026-10-06，实测定案）——
        #    `repair_integrity()` 会调 `ensure_all()` **再展开一轮**，把"按开关搬进
        #    `_disabled\`"的插件又放回根目录。实测现场（用户那次一键启动的日志）：
        #      `注入自检: 统一管理器: 清掉多余副本 endfieldmodcontroller.addon64`   ← 对齐做过了
        #      `integrity missing: dlss5_enhancer_addon -> …\renodx-endfield-enhancer.addon64`
        #      `repair: 展开内置资产 renodx-endfield-enhancer.addon64`             ← 又被放回
        #    随后 ReShade 就加载了它 ⇒ 用户报「关掉了还是注入进去了」。
        #    ⚠️ 治本在 `integrity.check_integrity()` 那一侧（已改成按开关判"要不要检"），
        #       这里再对齐一次是**兜底**：任何"修复/补齐"路径都可能顺手把文件铺回来。
        # Lite 跳过：面板与这两个 addon 都是 ReShade 侧文件，而且
        # `apply_minimal_injection()` 会顺手写 `hotkey_takeover`（ReShade 配置键）。
        if lite:
            pass
        else:
            try:
                _addons.apply_minimal_injection(config, log=lambda message: _state._append_log(config, message))
                for _component, _flag in (("dlss5", "dlss5_addon_enabled"),
                                          ("firstperson", "firstperson_addon_enabled")):
                    _addons.set_component_addons(config, _component,
                                         bool(getattr(config, _flag, False)))
            except Exception as exc:  # noqa: BLE001 - 对齐失败不该拦住启动
                _state._append_log(config, f"插件位置对齐失败（忽略）: {exc}")

    _state.set_launch_stage("正在拉起 XXMI 启动器…")
    command = build_launch_command(config, start_game=start_game)
    env = build_launch_env(config, existing_reshade=existing_reshade is not None)
    result: dict[str, Any] = {
        "command": command,
        "env": {k: v for k, v in env.items() if k.startswith(("RESHADE", "ENDFIELDMODCONTROLLER"))},
        "reshade": reshade,
        "existing_reshade": integration if integration is not None else existing_reshade,
        "dependency_updates": dependency_updates,
        "start_game": start_game,
        "dry_run": dry_run,
    }
    if dry_run:
        return result

    # ★ 拉起 XXMI 之前先收掉**官方启动器**（`Games.exe`）—— 2026-11-28 用户实测：
    #   XXMI 自己会去停它，停不掉就抛 `Failed to stop already running GRYPHLINK
    #   launcher process Games.exe` 并弹「EFMI 加载失败」。它停不掉、我们（提权进程）能停。
    try:
        _procs._stop_gryphlink_launcher(config)
    except _errors.LaunchError:
        raise
    except Exception as exc:  # noqa: BLE001 —— 收不掉也别把启动整个打断
        _state._append_log(config, f"关闭官方启动器失败（继续）: {exc}")
    _state._append_log(config, f"launch command: {command}")
    _state._append_log(config, f"RESHADE_BASE_PATH_OVERRIDE={env.get('RESHADE_BASE_PATH_OVERRIDE')}")
    if not start_game:
        _state._append_log(config, "游戏未由 EndfieldModController 启动；请从 XXMI Launcher 手动启动游戏。")

    # 非管理员时**只记一条日志，不阻止启动**。
    # 原来这里写的是 `hasattr(os, "geteuid") and os.geteuid() != 0` —— 那是 Unix 专用，
    # 在 Windows 上恒为假，等于这个开关从来没生效过（2026-09-29 发现）。
    # 真正需要提权的是 XXMI Launcher（它的 exe 要求管理员），那一步在下面的
    # _spawn_command 里会按 require_admin 自动走 runas 提权；这里补一条可读的提示。
    if config.require_admin and os.name == "nt":
        try:
            import ctypes

            if not ctypes.windll.shell32.IsUserAnAdmin():
                _state._append_log(config, "当前不是管理员：启动 XXMI 时会自动请求提权（XXMI 需要管理员）")
        except Exception:  # noqa: BLE001
            pass

    launcher_path = config.xxmi_launcher_path
    assert launcher_path is not None
    # ★ **已在运行的 XXMI 不再重复拉起**（2026-10-06 修；实测"点一次启动出现 4 个 XXMI"）。
    #   这一步以前无条件 `_spawn_command` ⇒ 重复送达的每一次请求都真的拉起一个实例，
    #   每个实例各挂一套 EFMI。进程监视器那一步本来就有防重（日志里的"已在运行，
    #   跳过重复启动"），唯独**真正拉起进程**这一步没有 —— 判据要放在执行动作的那一层。
    if _procs.xxmi_process_running(config):
        _state._append_log(config, "XXMI Launcher 已在运行 —— 本次不再重复拉起（避免多开）")
        result["xxmi_already_running"] = True
        diagnostics.start_process_monitor(config, game_dir=game_dir, timeout=1800.0)
        return result
    process = _spawn._spawn_command(config, command, str(launcher_path.parent), env)
    if process is not None:
        result["pid"] = process.pid
    else:
        result["elevated"] = True

    _state._append_log(config,
                "EFMI（服装 Mod）由 XXMI 注入库在进程启动时加载；本版本不含 ReShade，无外部注入。"
                if lite else
                "ReShade/DLSS5 与第一人称插件由 XXMI 注入库在进程启动时加载，无外部注入。")
    diagnostics.start_process_monitor(config, game_dir=game_dir, timeout=1800.0)
    return result
