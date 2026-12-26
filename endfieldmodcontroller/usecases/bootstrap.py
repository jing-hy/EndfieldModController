# SPDX-License-Identifier: AGPL-3.0-only
"""一键启动的用例层：**启动顺序只写在这里**，动手一律经端口。

三层分工（`emc-feature-dev` §1）：
* 本模块（编排 + 判断）：这一趟按什么顺序做什么、什么条件下中止/跳过；
* `ports.py`：为了做这些，需要外部提供的能力（进程 / 环境 / 文件 / 第三方 / 观测）；
* `adapters/launch_ports.py`：怎么真的动手（子进程、注册表旁路、文件、第三方布局）。

⚠️ 搬进来的顺序注释**一条都不许改位置**：`ensure_injections` 之前必须净化、
`sync_effective_reshade_ini` 必须在 `ensure_injections` 之后、EFMI 提前加载纠正必须在
注入之后……排错会复现「面板能开、按键全不生效」这类现场（见各处注释的原始出处）。
"""
from __future__ import annotations

from typing import Any, Mapping

from ..config import AppConfig
from ..messages import msg

from . import errors as _errors
from . import ports as _ports


# ────────────────────────────── 纯判断（可单测） ──────────────────────────────


def launch_env_from(
    base: Mapping[str, str],
    config: AppConfig,
    *,
    existing_reshade: bool = False,
) -> dict[str, str]:
    """纯函数：在给定的环境快照上算出启动要用的环境变量（**不读 `os.environ`**）。

    抽出来是为了可测：给什么 `base` 就得到什么结果，没有进程级副作用；
    唯一读环境的地方是 `build_launch_env`（经 `ports.environment.environ()`）。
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


def missing_modules_block(missing_modules: list[str]) -> dict[str, Any] | None:
    """净化后缺系统模块 ⇒ 返回「停止启动 + 交给下载页补回」的结果（**不是异常**）。

    2026-12-05 用户要求：这里以前 `raise LaunchError(...)`，界面上就是一句
    「launch failed: 游戏目录缺系统模块（…）—— 修复方式：设置页 →「获取官方基线」→
    「还原游戏本体」」的死路红框。现在只如实说**缺哪些 dll**，由前端自动跳到
    「下载」页从官方 CDN 补回，补完回启动页继续启动。

    返回 None 表示不缺（照常往下走）。
    """
    modules = [str(name) for name in missing_modules if str(name or "").strip()]
    if not modules:
        return None
    return {
        "ok": False,
        "code": "system_module_missing",
        "missing_modules": modules,
        "message": msg("launch.system_modules_missing", modules="、".join(modules)),
    }


def blocking_builtin_components(
    results: list[Any],
    blocking: tuple[str, ...] = ("XXMI", "XXMI-Libs", "EFMI"),
) -> list[str]:
    """哪些内置组件"本地没有、要联网补" ⇒ 启动必须停下（交给下载页）。

    `ensure_all(force=False)` 现在遇到"本地没有"只报 `update_available`，不再下载；
    但启动继续走下去只会撞上"找不到 XXMI Launcher"之类的半截失败 —— 所以要先在这里
    如实中止。Poser 是可选插件（required=False），缺它不拦启动。
    """
    keys: list[str] = []
    for result in results or []:
        if str(getattr(result, "status", "")) != "update_available":
            continue
        key = str(getattr(result, "key", ""))
        if key in blocking and key not in keys:
            keys.append(key)
    return keys


def elevated_start_hint(*, frozen: bool) -> str:
    """告诉用户「怎么用管理员身份重开本程序」。

    2026-12-05 用户（原话）：「这里文案也要改，应该是提权 exe 文件」—— 打包版的用户手上
    只有 `EndfieldModController.exe`，`run.vbs` / `run.bat` 只存在于源码仓库里，
    照着旧提示去找是找不到的。
    """
    if frozen:
        return msg("launch.elevated_hint_exe")
    return msg("launch.elevated_hint_source")


def reshade_notice(existing_reshade: Mapping[str, Any], *, lite: bool) -> str:
    """游戏目录里还残留 ReShade 时的提示语（原样两个版本，Lite 与完整版分开说）。"""
    ini = str(existing_reshade.get("ini"))
    if lite:
        return ("检测到游戏目录仍有 ReShade（" + ini
                + "）—— 本版本不含 ReShade，启动前净化会把它移走（有备份、可还原）。")
    return ("检测到游戏目录仍有 ReShade（"
            + ini
            + "）——本方案不使用它，唯一底座由 XXMI 注入；"
            "建议用「清理游戏目录注入」把它停放，避免两个 ReShade 抢 hook。")


# ──────────────────────────────── 命令与环境 ────────────────────────────────


def build_launch_env(config: AppConfig, ports: _ports.Ports, *,
                     existing_reshade: bool = False) -> dict[str, str]:
    """壳：把当前环境快照交给纯函数 `launch_env_from`。"""
    return launch_env_from(ports.environment.environ(), config,
                           existing_reshade=existing_reshade)


def build_launch_command(config: AppConfig, ports: _ports.Ports, *,
                         start_game: bool = False) -> list[str]:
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
    return ports.thirdparty.xxmi_command(config, nogui=nogui)


def install_missing_dependencies(config: AppConfig, ports: _ports.Ports) -> list[dict[str, Any]]:
    """Install dependencies required by the current selection but not present locally."""
    return ports.files.install_missing_dependencies(config)


# ──────────────────────────────── 官方 XXMI GUI ────────────────────────────────


def launch_official_gui(config: AppConfig, ports: _ports.Ports) -> dict[str, Any]:
    """Open the official XXMI Launcher GUI with the EFMI package selected.

    This deliberately avoids EndfieldModController's custom 3DMigoto loader,
    bootstrap DLL, ReShade proxy deployment and game-directory edits.  It only
    stages the selected mods into the official XXMI/EFMI ``Mods`` folder and
    starts the official XXMI Launcher window; the user then uses XXMI's own
    EFMI interface to start the game.
    """
    def log(message: str) -> None:
        ports.observe.log(config, message)

    ports.files.ensure_dirs(config)
    # Prevent an old custom loader from injecting a second 3DMigoto proxy.
    try:
        ports.processes.stop_locked_files_processes(config)
    except Exception as exc:  # noqa: BLE001
        log(f"清理旧 loader 失败（继续启动官方 XXMI）: {exc}")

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
        log("«自动收编 XXMI 里的外来 Mod» 已关闭：Mods 目录里的外来目录保持原样")
    else:
        adopted = ports.thirdparty.import_manual_mods(config, log)
        if adopted.get("ok"):
            synced = adopted.get("result") or {}
            if synced.get("found"):
                detail = (f"手动 Mod 同步: 收进库 {len(synced['imported'])} 个、"
                          f"库中已有 {len(synced['matched'])} 个")
                if synced.get("selected_added"):
                    detail += f"；已在界面勾选: {', '.join(synced['selected_added'])}"
                log(detail)
        elif adopted.get("guard"):
            # 「不要动用户的 Mod 库」（用户 2026-10-01 硬规则）：staging 与库重叠时拒绝执行。
            log(f"同步手动 Mod 已拒绝（保护 Mod 库）: {adopted.get('error')}")
        else:
            log(f"同步手动 Mod 失败（已跳过，继续启动）: {adopted.get('error')}")

    # Mods 目录由控制器全权管理：最终只放"用户在 Mod 库勾选的那些"。
    # stage_and_prepare 会先清空整个 Mods 里的 `MC_*`（用户手动放的照样保留），再按选择生成。
    #
    # ⚠️ **一律 stage**（2026-10-02 改）：以前"没勾选 / 皮肤开关关着就**跳过** staging"，
    #    结果是**上一次的 `MC_*` 留在 Mods 里照样被 EFMI 加载**（幽灵 Mod）。现在统一传
    #    `Config.effective_selected_mods` —— 皮肤总开关关着 → 空 → 直接清空 Mods；
    #    一个都没勾 → 同样清空。
    selected_now = config.effective_selected_mods
    if not getattr(config, "efmi_injection", True):
        log("皮肤 Mod 已关闭：EFMI 照常注入，但不加载任何皮肤（Mods 将清空）")
    try:
        ports.files.stage_and_prepare(
            config,
            selected_ids=selected_now,
            hotkey_takeover=ports.thirdparty.resolve_hotkey_takeover(config),
            allow_same_character=bool(getattr(config, "allow_same_character_mods", False)),
            prefer_internal_dependencies=bool(
                getattr(config, "prefer_internal_dependencies", True)
            ),
            log=log,
        )
        if selected_now:
            # 每次 staging 之后都刷新一次面板与动作清单（面板读的是 base 目录里的
            # actions.tsv —— 不刷新的话它显示的是上一轮选中的 Mod）。
            ports.thirdparty.deploy_panel(config, config.controller_dir, log)
    except Exception as exc:  # noqa: BLE001
        log(f"暂存所选 mod 失败: {exc}")

    # 拉起 XXMI **之前最后一刻**再做两件事（2026-10-01 现场加固，对应 memory 0mup0ktzd
    # 记的"写早了会被 XXMI 退出时覆盖"）：
    #   ① 兜住 Launcher 路径：留空/被删 → 找内置 → 没有就自动下载（用户明确要求）；
    #   ② 把 game_folder / active_importer / enabled_importers 再确认一次 ——
    #      顺序必须是「我们写 → 它启动 → 它保存」，反了就等于没写。
    # ★ 0：先收掉官方启动器（2026-11-28）。XXMI 自己会去停它、停不掉就抛
    #   `Failed to stop already running GRYPHLINK launcher process Games.exe`。
    try:
        ports.processes.stop_gryphlink_launcher(config)
    except _errors.LaunchError:
        raise
    except Exception as exc:  # noqa: BLE001 —— 收不掉也别把启动整个打断
        log(f"关闭官方启动器失败（继续）: {exc}")
    try:
        available = ports.thirdparty.ensure_xxmi_available(config)
        if available.get("changed"):
            log(f"拉起 XXMI 前: {available.get('message')}")
        elif not available.get("ok"):
            log(f"WARN 拉起 XXMI 前: {available.get('message')}")
    except Exception as exc:  # noqa: BLE001
        log(f"拉起 XXMI 前准备 Launcher 失败（继续）: {exc}")
    try:
        folder_state = ports.thirdparty.ensure_xxmi_game_folder(config, log)
        if folder_state.get("changed"):
            log(f"拉起 XXMI 前补写配置: {folder_state.get('message')}")
        elif not folder_state.get("ok"):
            log(f"WARN 拉起 XXMI 前: {folder_state.get('message')}")
    except Exception as exc:  # noqa: BLE001
        log(f"拉起 XXMI 前补写 XXMI 配置失败（继续）: {exc}")

    launcher = ports.thirdparty.usable_launcher(config)
    if launcher is None:
        raise _errors.LaunchError(msg("launch.xxmi_launcher_missing"))

    # 用 os.startfile 启动 = **字面意义上的"双击"**：Windows 走 shell 关联，
    # 工作目录 / 权限 / 环境变量全部按系统默认来，不再受本 Python 进程影响。
    # 之前用 subprocess / ShellExecuteW 时，cwd、CREATE_NO_WINDOW、
    # os.environ.copy() 都会把控制器的进程属性带过去，实测会让游戏起不来。
    log(f"以系统默认方式启动 XXMI: {launcher}")
    try:
        ports.processes.startfile(str(launcher))
        process = None
    except OSError as exc:  # noqa: PERF203
        if getattr(exc, "winerror", None) == 740:
            raise _errors.LaunchError(
                msg("launch.xxmi_needs_admin_short",
                    hint=elevated_start_hint(frozen=ports.environment.is_frozen()))
            ) from exc
        raise
    # 启动崩溃监控：游戏是 XXMI 拉起来的，这里起个后台线程等进程出现、跟踪到退出，
    # 自动把崩溃现场（CrashSight / 崩溃栈 / 模块清单 / 注入快照）写成报告。
    try:
        ports.observe.start_crash_watch(config, log)
    except Exception as exc:  # noqa: BLE001
        log(f"启动崩溃监控失败: {exc}")
    return {
        "mode": "official_xxmi_gui",
        "command": [str(launcher)],
        "pid": None,
        "elevated": False,
        "message": msg("launch.xxmi_opened_default"),
    }

# ───────────────────────────────── 一键启动 ─────────────────────────────────


def launch(
    config: AppConfig,
    ports: _ports.Ports,
    *,
    dry_run: bool = True,
    start_game: bool = False,
    inject_timeout: float = 60.0,
) -> dict[str, Any]:
    """一键启动：按固定顺序检查 → 净化 → 铺注入 → 拉起 XXMI → 起监视。

    `dry_run=True` 只做"只读 + 预览"（前端「启动预览」用）；`start_game=True` 才会
    带 `--nogui` 让 XXMI 直接把游戏拉起来。
    """
    def log(message: str) -> None:
        ports.observe.log(config, message)

    ports.files.ensure_dirs(config)
    # Lite 不含 ReShade：下面 prepare_reshade_runtime / sync_effective_reshade_ini 全跳过
    #（它们都会往 runtime\reshade 写 ReShade 文件，Lite 一个都不写）。
    lite = ports.environment.is_lite()
    # ★ 注入现场时间线·**时机 1／5：一键启动最开始**（用户 2026-10-05 要求：
    #   「在一键启动最开始和 xxmi 拉起后和终末地启动后和终末地关闭和崩溃后都要收注入列表」）。
    #   此刻还没净化、还没写注入库，记的是"**这一趟出发前**"的状态 —— 与后面四个点一比，
    #   就能看出"注入库/游戏目录是被谁、在什么时候改掉的"（`0xC0000135` 的两种来源只有
    #   时间线分得开：真缺依赖 vs 进程内 `LoadLibrary` 失败后异常传播成退出码）。
    if not dry_run:
        try:
            ports.observe.record_injection_timeline(config, "launch-begin")
        except Exception as exc:  # noqa: BLE001 —— 取证失败绝不能影响启动
            log(f"注入时间线: 记录失败（忽略）: {exc}")
    # 防多开：真的要启动游戏时（或 --nogui 直启游戏时），先确认没有别的实例在跑
    if not dry_run and (start_game or bool(getattr(config, "launch_nogui", False))):
        state = ports.processes.check_game_multi_instance(config)
        if state["blocked"]:
            raise _errors.LaunchError(state["message"])
        if state["running"]:
            log(f"⚠ {state['message']}")
    ports.observe.set_stage("正在检查游戏目录与注入库…")
    game_dir = ports.thirdparty.detect_game_dir(config)
    if not dry_run:
        ports.observe.begin_launch(config, "xxmi", game_dir)
    # ★★ 2026-12-13：**每次启动都核一遍"有没有内外混用"**（不能只靠加载/保存时纠正）。
    #   旧配置可能本来就是"开内置 + 中转钉在外部 EFMI"（用户升级前的状态）；
    #   加载时那次纠正只在读配置的那一次发生，启动链路必须有自己的一遍 ——
    #   否则升级完第一次启动照样把 Mod 铺到游戏读不到的地方。
    #   能安全对齐就改（日志写明"原来是 X，已改成 Y"）；改不了（撞 Mod 库 /
    #   找不到生效 EFMI）就留给紧随其后的 `validate_config` 拦住，绝不静默继续。
    if not dry_run:
        try:
            aligned = ports.files.align_staging(config)
            if aligned.get("changed"):
                log(str(aligned.get("message") or ""))
        except Exception as exc:  # noqa: BLE001 —— 对齐失败不能静默，交给下面的校验
            log(f"WARN 中转 Mod 目录对齐失败（将由启动前校验拦截）: {exc}")

    if config.use_builtin_runtime and not dry_run:
        builtin_results: list[Any] = []
        try:
            ports.observe.set_stage("正在检查随包组件与运行库…")

            def _progress(current: int, total: int, key: str, status: str) -> None:
                log(f"builtin {key}: {status}")

            builtin_results = ports.thirdparty.ensure_builtin_runtime(config, _progress)
        except Exception as exc:  # noqa: BLE001
            log(f"builtin runtime install failed: {exc}")
        # ★ 缺内置组件 ⇒ **立刻停下**，把它交给「下载」页（2026-11-28 用户现场：
        #   「一键启动要是要安装应该调到下载安装，而不是卡在那」）。
        #   `ensure_all(force=False)` 现在遇到"本地没有"只报 update_available，不再下载；
        #   但启动继续走下去只会撞上"找不到 XXMI Launcher"之类的半截失败 —— 所以这里
        #   如实中止，让前端把用户送到「下载」页（那边有进度、速度、线路切换）。
        #   Poser 是可选插件（required=False），缺它不拦启动。
        need_download = blocking_builtin_components(builtin_results)
        if need_download:
            names = "、".join(need_download)
            log(f"缺少内置组件：{names} —— 已停止启动，请到「下载」页下载")
            raise _errors.LaunchError(msg("launch.builtin_components_missing", names=names),
                                      code="missing_builtin_components")

    dependency_updates: list[dict[str, Any]] = []
    if not dry_run:
        # Install dependencies before staging so newly installed libraries are
        # copied into the active Mods directory in the same launch.
        try:
            dependency_updates = install_missing_dependencies(config, ports)
        except Exception as exc:  # noqa: BLE001
            log(f"missing dependency install failed: {exc}")

    if not dry_run:
        # ★ 触摸形变 Mod（EndfieldJiggle）**在一键启动这条路上真正生效的关键**（2026-10-19）：
        #   它已经改成 Mod 库里的一个普通辅助 Mod，所以必须在 stage **之前**把它识别进库
        #   （2026-12-12 起**不再代为下载**：缺 sidecar 就归一，旧版铺在 Mods 顶层的那份
        #   就地收编，库里没有就什么都不做）—— 之后 stage_and_prepare 按 `selected_mods`
        #   一并铺进 `Mods`。
        #   以前只有 `initialize.ensure_all` 那条路（"检查/修复完整性"按钮）会部署它，
        #   而 `launcher.launch` 根本不调 initialize ⇒ 用户反馈"一键启动不行、得手动移进 Mods"。
        try:
            touch = ports.thirdparty.ensure_touch_mod_in_library(config, log)
            if touch.get("changed"):
                log(str(touch.get("message") or ""))
        except Exception as exc:  # noqa: BLE001 —— 可选 Mod，失败绝不能拦启动
            log(f"WARN EndfieldJiggle 识别/收编失败（继续启动）: {exc}")
        ports.observe.set_stage("正在重建 Mod 目录（按当前勾选，可能要复制较大的 Mod）…")
        try:
            ports.files.stage_and_prepare(
                config,
                selected_ids=config.effective_selected_mods,
                hotkey_takeover=ports.thirdparty.resolve_hotkey_takeover(config),
                allow_same_character=bool(getattr(config, "allow_same_character_mods", False)),
                prefer_internal_dependencies=bool(
                    getattr(config, "prefer_internal_dependencies", True)
                ),
                # 把 staging 的警告（复制失败、旧产物没删干净）写进启动日志 ——
                # 这样"某个 Mod 没就绪"能查到原因，而不是只看到一句无头无尾的失败。
                log=log,
            )
        except _errors.LaunchError:
            raise
        except Exception as exc:  # noqa: BLE001 —— 文件占用/权限/磁盘满转人话
            raise _errors.LaunchError(msg("launch.stage_failed", error=exc)) from exc

    problems = ports.files.validate_config(config)
    if problems:
        raise _errors.LaunchError("; ".join(problems))

    controller_dir = config.controller_dir
    if not dry_run and not ports.files.controller_actions_present(config):
        raise _errors.LaunchError("Controller files are missing. Run prepare first.")

    if config.auto_update_dependencies and not dry_run:
        try:
            dependency_updates += ports.files.update_all_dependencies(config)
        except Exception as exc:  # noqa: BLE001 —— 自动更新失败不拦启动
            log(f"WARN 自动更新依赖失败（继续启动）: {exc}")

    ports.observe.set_stage("正在准备注入环境…" if lite else "正在准备 ReShade 底座与游戏内面板…")
    if lite:
        # 同一套键的占位（前端照旧读这些字段），但不写任何 ReShade 文件。
        reshade = {"reshade_dir": "", "panel_dir": "", "addon": "", "actions_tsv": "",
                   "user_ini_path": str(config.user_ini_path), "deploy": {},
                   "skipped": "轻量版不含 ReShade"}
    else:
        try:
            reshade = ports.files.prepare_reshade_runtime(config, controller_dir)
        except _errors.LaunchError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise _errors.LaunchError(msg("launch.reshade_prepare_failed", error=exc)) from exc
    # 只读检测保留：Lite 用它告诉用户"残留会被启动前净化移走"。
    existing_reshade = ports.thirdparty.detect_existing_reshade(config)
    if not dry_run and game_dir is not None:
        ports.observe.log_runtime_snapshot(config, game_dir)

    # —— 本方案唯一的注入路径 ——
    # 由 XXMI 在进程启动时把 DLSS5 的 d3d12.dll（唯一 ReShade 底座：DLSS5 +
    # 第一人称两个插件）和 EFMI 的 d3d11.dll（服装 Mod）一起注入。
    # 因此不再往游戏目录写任何文件，也不接管游戏目录里可能残留的旧 ReShade。
    integration: dict[str, Any] | None = None
    if existing_reshade is not None and not getattr(config, "clear_game_injections_on_launch", True):
        log(reshade_notice(existing_reshade, lite=lite))

    # ★ 2026-12-02：**原版基线核对**，必须排在净化**之前** —— 净化会把 proxy 搬走，
    #   之后再判就分不清"是我们铺的"还是"别人铺的"。它只读 + 必要时刷新基线，
    #   任何异常都只记日志、**不阻断启动**（基线不是启动的前置条件）。
    if not dry_run:
        try:
            baseline_state = ports.thirdparty.preflight_baseline(config, log)
            log(
                "原版基线: " + str(baseline_state.get("state") or "?")
                + "（" + str(baseline_state.get("message") or "") + "）",
            )
        except Exception as exc:  # noqa: BLE001
            log(f"WARN 原版基线核对失败（继续启动）: {exc}")

    # ★ 2026-12-02：**着色器缓存与显卡驱动不匹配 → 自动改名让游戏重建**。
    #   用户原话：「这个应该自动处理，不用同意，只在日志提示，自动改」。
    #   判据只比时间（缓存早于驱动），不解析缓存内容；失败只记日志、不阻断启动。
    if not dry_run:
        try:
            pso_state = ports.thirdparty.check_and_clean_pso(log)
            if pso_state.get("cleared"):
                log("着色器缓存: " + str(pso_state.get("message")))
        except Exception as exc:  # noqa: BLE001
            log(f"WARN 着色器缓存检查失败（继续启动）: {exc}")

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
        ports.observe.set_stage("正在净化游戏目录与检查系统模块…")
        try:
            clean_report = ports.thirdparty.auto_clean_before_launch(config, log)
            if clean_report.get("moved"):
                log(f"启动前净化完成：移走 {len(clean_report['moved'])} 项；"
                    f"备份在 {clean_report.get('backup_dir')}（可在设置页一键还原）")
            # ★ 记下净化后的现场（用户 2026-10-05 要求：「净化后没有'**按开关铺回了哪些**'
            #   的显式说明也做一下」）：下面按开关铺回之后再扫一次，**差集**就是本次铺回来的
            #   —— 免得读日志的人把"我们又装回来的 poser/sbm"误判成"净化没生效"。
            purged = ports.thirdparty.injection_snapshot(config)
            missing_modules = list(clean_report.get("system_module_missing") or [])
        except Exception as exc:  # noqa: BLE001 —— 净化失败不能拦住启动
            log(f"WARN 启动前净化失败（继续启动）: {exc}")

    # ★★★ 2026-12-04：**净化后缺系统模块 ⇒ 直接中止启动**。
    #   本地基线副本已废弃（proxy 移走后补不回原版）：缺 d3dcompiler_47 / vulkan-1
    #   还能把游戏拉起来，结果一定是崩溃。与其让用户去看崩溃，不如在这里挡住。
    #   ★ 2026-12-05 用户要求：中止**不再抛异常**（那只是把用户堵在一条死路红框里），
    #   改为返回结构化结果 —— 前端据此自动跳「下载」页从官方 CDN 补回，
    #   补完回启动页继续启动（`code=system_module_missing`）。
    blocked = missing_modules_block(missing_modules)
    if blocked is not None:
        log("BLOCK 启动前中止：" + str(blocked["message"]))
        return blocked

    if not dry_run:
        try:
            injection_report = ports.thirdparty.ensure_injections(config)
        except _errors.LaunchError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise _errors.LaunchError(msg("launch.ensure_injections_failed", error=exc)) from exc
        reshade["injection_report"] = injection_report
        for warning in injection_report.get("warnings", []):
            log(f"WARN 注入自检: {warning}")
        # ★ **净化后按开关铺回了哪些**（用户 2026-10-05 要求）：与净化后的基线求差集。
        #   `plugin/poser.dll`、`plugin/sbm.dll`、`d3dcompiler_47.dll`、`vulkan-1.dll` 这些
        #   是**我们按开关铺的**，不是"净化没生效"、也不是第三方残留 —— 不写清楚，
        #   读日志的人（包括我们自己排查崩溃时）就会把它当成污染源。
        if purged is not None:
            try:
                restored = sorted(ports.thirdparty.injection_snapshot(config) - purged)
            except Exception:  # noqa: BLE001
                restored = []
            if restored:
                shown = "、".join(restored[:12]) + ("…" if len(restored) > 12 else "")
                log(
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
            try:
                ports.files.sync_effective_reshade_ini(config, log)
            except Exception as exc:  # noqa: BLE001 —— ini 同步失败只记日志，不拦启动
                log(f"WARN 同步 ReShade.ini 失败（继续启动）: {exc}")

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
    #
    #   ⚠️ 判据与动作都在端口实现里（要的是 **EFMI 自己的 `d3dx.ini`**，取 `config.efmi_dir`）；
    #   这里只负责记日志，纠正失败不能拦住启动。
    if not dry_run:
        try:
            if ports.thirdparty.ensure_efmi_early_includes(config):
                log("EFMI: 已改为初始化阶段加载 Mods（否则 [Key*] 按键全部不注册）")
        except Exception as exc:  # noqa: BLE001 —— 纠正失败不能拦住启动
            log(f"WARN EFMI 提前加载纠正失败: {exc}")

    integrity_report = {"ok": True, "failures": []}
    if not dry_run:
        integrity_report = ports.thirdparty.check_integrity(config)
        if not integrity_report["ok"]:
            for failure in integrity_report["failures"]:
                log(f"integrity missing: {failure['key']} -> {failure['path']}")
            ports.thirdparty.repair_integrity(config, log)
            controller_dir = config.controller_dir
            reshade = ports.files.prepare_reshade_runtime(config, controller_dir)
            if not lite and config.dlss5_injection:
                ports.thirdparty.configure_dlss5_injection(config, True)
            integrity_report = ports.thirdparty.check_integrity(config)
        if not integrity_report["ok"]:
            raise _errors.LaunchError(
                msg("launch.integrity_failed",
                    detail="; ".join(item["message"] for item in integrity_report["failures"])))
        log("完整性检查通过")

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
                ports.thirdparty.apply_minimal_injection(config, log)
                for _component, _flag in (("dlss5", "dlss5_addon_enabled"),
                                          ("firstperson", "firstperson_addon_enabled")):
                    ports.thirdparty.set_component_addons(
                        config, _component, bool(getattr(config, _flag, False)))
            except Exception as exc:  # noqa: BLE001 - 对齐失败不该拦住启动
                log(f"插件位置对齐失败（忽略）: {exc}")

    ports.observe.set_stage("正在拉起 XXMI 启动器…")
    command = build_launch_command(config, ports, start_game=start_game)
    env = build_launch_env(config, ports, existing_reshade=existing_reshade is not None)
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
        ports.processes.stop_gryphlink_launcher(config)
    except _errors.LaunchError:
        raise
    except Exception as exc:  # noqa: BLE001 —— 收不掉也别把启动整个打断
        log(f"关闭官方启动器失败（继续）: {exc}")
    log(f"launch command: {command}")
    log(f"RESHADE_BASE_PATH_OVERRIDE={env.get('RESHADE_BASE_PATH_OVERRIDE')}")
    if not start_game and not bool(getattr(config, "launch_nogui", False)):
        log("游戏未由 EndfieldModController 启动；请从 XXMI Launcher 手动启动游戏。")

    # 非管理员时**只记一条日志，不阻止启动**。
    # 原来这里写的是 `hasattr(os, "geteuid") and os.geteuid() != 0` —— 那是 Unix 专用，
    # 在 Windows 上恒为假，等于这个开关从来没生效过（2026-09-29 发现）。
    # 真正需要提权的是 XXMI Launcher（它的 exe 要求管理员），那一步在
    # `_spawn_command` 里会按 require_admin 自动走 runas 提权；这里补一条可读的提示。
    if config.require_admin and ports.environment.os_name() == "nt":
        try:
            if not ports.environment.is_admin():
                log("当前不是管理员：启动 XXMI 时会自动请求提权（XXMI 需要管理员）")
        except Exception:  # noqa: BLE001
            pass

    launcher_path = config.xxmi_launcher_path
    assert launcher_path is not None
    # ★ **已在运行的 XXMI 不再重复拉起**（2026-10-06 修；实测"点一次启动出现 4 个 XXMI"）。
    #   这一步以前无条件 `_spawn_command` ⇒ 重复送达的每一次请求都真的拉起一个实例，
    #   每个实例各挂一套 EFMI。进程监视器那一步本来就有防重（日志里的"已在运行，
    #   跳过重复启动"），唯独**真正拉起进程**这一步没有 —— 判据要放在执行动作的那一层。
    if ports.processes.xxmi_process_running(config):
        log("XXMI Launcher 已在运行 —— 本次不再重复拉起（避免多开）")
        result["xxmi_already_running"] = True
        ports.observe.start_process_monitor(config, game_dir, 1800.0)
        ports.observe.start_secondary_motion_injection(config, log)
        return result
    try:
        process = ports.processes.spawn(config, command, str(launcher_path.parent), env)
    except _errors.LaunchError:
        raise
    except OSError as exc:
        raise _errors.LaunchError(msg("launch.spawn_xxmi_failed", error=exc)) from exc
    if process is not None:
        result["pid"] = process.pid
    else:
        result["elevated"] = True

    log(
        "EFMI（服装 Mod）由 XXMI 注入库在进程启动时加载；本版本不含 ReShade，无外部注入。"
        if lite else
        "ReShade/DLSS5 与第一人称插件由 XXMI 注入库在进程启动时加载，无外部注入。")
    ports.observe.start_process_monitor(config, game_dir, 1800.0)
    # 乳摇（sbm.dll）由控制器直接注入：与进程监视同一处、拉起 XXMI 之后启动后台等待
    # （等 Endfield.exe → 等 GameAssembly.dll → LoadLibraryW → 轮询插件状态）。
    # 失败/超时只记日志与状态，**绝不拦启动**。
    ports.observe.start_secondary_motion_injection(config, log)
    return result
