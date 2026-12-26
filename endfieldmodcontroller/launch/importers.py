# SPDX-License-Identifier: AGPL-3.0-only
"""XXMI 注入库总装：ensure_injections 及配套（对齐、引导、备份还原）。"""
from __future__ import annotations
import shutil
import time
from pathlib import Path
from typing import Any, Callable

from .. import edition
from ..messages import msg
from .. import runtime_deps
from .. import reshade_integration
from ..config import AppConfig

from . import state as _state
from . import procs as _procs
from . import spawn as _spawn
from . import signing as _signing
from . import addons as _addons
from . import dlss5_targets as _dlss5_targets
from . import efmi_layout as _efmi_layout
from . import xxmi_config as _xxmi_config

def restore_ini_backups(config: AppConfig) -> dict[str, Any]:
    r"""把 `<某个 ini>.mc.bak` 搬回原位（**`.mc.bak` 家族此前没有任何还原入口**）。

    2026-10-04 补。`_write_ini_atomic()` 会在**首次**改写前留一份 `<名>.mc.bak`，覆盖了
    EFMI 的 `d3dx.ini`、`runtime\dlss5\ReShade.ini`、游戏目录 `ReShade.ini` 与
    `user_ini_path.txt`；但全库只有 `restore_xxmi_extra_libraries()` 和 `api.rollback()`
    会读它，而且只覆盖 XXMI 配置与 `d3dx_user.ini` —— 其余几个用户**没有任何办法**搬回去
    （只能在资源管理器里翻出隐藏的 `.mc.bak` 手工改名）。这里统一处理我们能枚举到的那些。

    备份文件**保留不动**（它是唯一的"改之前"副本，删了就真回不去了）。
    """
    candidates: list[Path] = []

    def _add(path: Any) -> None:
        if not path:
            return
        try:
            candidate = Path(path)
        except TypeError:
            return
        if candidate not in candidates:
            candidates.append(candidate)

    _add(getattr(config, "dlss5_ini_path", None))
    _add(getattr(config, "user_ini_path", None))
    loader = getattr(config, "migoto_loader_path", None)
    if loader is not None:
        try:
            loader_dir = Path(loader).parent
            _add(loader_dir / "d3dx.ini")
            _add(loader_dir / "ReShade.ini")
        except (TypeError, OSError):
            pass
    try:
        from .. import reshade_integration

        game_dir = reshade_integration.detect_game_dir(config)
        if game_dir is not None:
            _add(game_dir / "ReShade.ini")
            _add(game_dir / "user_ini_path.txt")
    except Exception:  # noqa: BLE001
        pass

    actions: list[str] = []
    warnings: list[str] = []
    for target in candidates:
        backup = target.with_name(target.name + ".mc.bak")
        if not backup.is_file():
            continue
        try:
            shutil.copy2(backup, target)
            actions.append(f"restored {target}（来自 {backup.name}）")
        except OSError as exc:
            warnings.append(f"还原 {target.name} 失败: {exc}")
    return {"ok": not warnings, "actions": actions, "warnings": warnings, "checked": len(candidates)}


def realign_component_addons(config: AppConfig, *,
                             log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """**按当前开关把所有 addon 与面板归位**（唯一实现，凡"展开过资产"的入口末尾都要调）。

    **为什么必须收口成一处**（2026-10-07，lzh18 现场 + 用户「dlss4 还是能开」）：
      * 随包资产展开（`runtime_assets.ensure_all` → `initialize._check_bundled_assets`）**不认开关**：
        它只看"`runtime\\dlss5\\` 顶层有没有这个文件"，发现缺就**又解压一份回去**；
      * 而"按开关把 addon 搬进 `_disabled\\`"是另一步 ⇒ **展开会撤销停用**；
      * 在这之前只有**两处**各自补了一刀：`ensure_injections()` 末尾（三个组件 + 面板，齐的）、
        `initialize.ensure_all()` 末尾（**只管 DLSS5**）。于是只要走"初始化自检"这条路
        （不经过一键启动），`renodx-mfgunlock.addon64` 就会被展开放回顶层 ——
        实测现场（lzh18，v1.1.0）：`mfg_unlock_enabled=False`、`_disabled\\` 不存在，
        而根目录里 `renodx-mfgunlock.addon64`（1,191,424 B）**在**、且 mtime 正是他点
        "初始化自检"的那一秒（12:47）⇒ ReShade 照样加载它 ⇒ 游戏里 DLSS4 那个 addon 还在。
      * ⇒ 判据只留这一份，两个入口都调它；以后任何"展开/补齐"路径的末尾也调它。

    返回 `{"moved": [...], "errors": [...]}`；**任何单项失败都不抛**（归位失败不该拦住启动）。
    """
    moved: list[str] = []
    errors: list[str] = []
    for component, flag in (("dlss5", "dlss5_addon_enabled"),
                            ("firstperson", "firstperson_addon_enabled")):
        try:
            result = _addons.set_component_addons(config, component, bool(getattr(config, flag, False)))
            if not result.get("ok"):
                errors.append(f"{component}: {result.get('message') or '归位失败'}")
                continue
            moved.extend(result.get("moved") or [])
            moved.extend(f"{name}（清掉多余副本）" for name in (result.get("removed") or []))
        except Exception as exc:  # noqa: BLE001 - 单个组件失败不影响其它
            errors.append(f"{component}: {exc}")
    try:
        panel = _addons.apply_minimal_injection(config, log=log)
        moved.extend(panel.get("moved") or [])
        for warning in panel.get("warnings") or []:
            errors.append(f"面板: {warning}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"面板: {exc}")
    return {"moved": sorted(set(str(item) for item in moved)), "errors": errors}


def ensure_injections(config: AppConfig) -> dict[str, Any]:
    """一键启动前的完整自检。

    分工：
      * **XXMI 负责的注入**（进程启动时把 d3d12.dll / d3d11.dll 注进游戏）不在检查范围内，
        这里只保证「XXMI 注入库」这个配置写对了。
      * **文件层面的初始化**全部交给 ``initialize.ensure_all``：DLSS5 目录内容、
        ReShade.ini 与 [endfield-enhancer] 段、游戏目录 nvngx 运行库、控制器文件、
        Mod staging、乳摇注入 —— 缺什么补什么。
    """
    actions: list[str] = []
    warnings: list[str] = []
    # Lite 不含 ReShade：本函数里所有 ReShade 面板 / addon 相关步骤都跳过（见各段注释）。
    lite = edition.is_lite()
    # 本次是否"为了生成配置临时拉起过一次 XXMI" —— 是的话说明这是第一次启动，
    # 紧接着那次真正的启动有较大概率失败，UI 要在**拉起 XXMI 之后**据此弹提示
    # （用户 2026-10-01：「我说的第一次启动是在拉起 xxmi 之后再谈，选项应该是
    #   再次启动和先不启动」）。
    xxmi_bootstrapped = False

    # ⓪ **先确保有一个能用的 XXMI Launcher**（用户 2026-10-01：「xxmi 如果留空应该就找内置
    #    正常会放的地方，没有就下载」）。留空 → 内置；内置不在 → 自动下载安装。
    #    以前这一步缺失，`xxmi_launcher` 一旦为空就直接抛「没有配置可用的 XXMI Launcher
    #    路径」，用户看到的是一句看不懂的报错 + 界面像卡住了。
    try:
        available = _xxmi_config.ensure_xxmi_available(config)
        if available.get("changed"):
            actions.append(str(available.get("message") or "已安装内置 XXMI"))
        elif not available.get("ok"):
            warnings.append(str(available.get("message") or "找不到可用的 XXMI Launcher"))
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"准备 XXMI Launcher 失败: {exc}")

    # ⓪b **最小注入模式**（2026-10-06 用户要求）：先把"除统一管理器面板以外的东西"停掉
    #     （或按记录恢复），再往下走注入库那几步 —— `dlss5_injection_targets()` 是**按开关
    #     状态**决定注入哪几个 dll 的，顺序反了就会出现"开关关了、注入库里还列着"。
    # Lite 跳过「统一管理器」那一步：它搬的是 ReShade 面板 addon，本版本不含 ReShade。
    if not lite:
        try:
            minimal = _addons.apply_minimal_injection(config, log=lambda message: actions.append(message))
            if minimal.get("enabled"):
                actions.append("最小注入模式：只加载 ReShade 底座与统一管理器面板")
            for warning in minimal.get("warnings") or []:
                warnings.append(str(warning))
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"应用最小注入模式失败: {exc}")

    # ⓪c **Streamline/NGX 的 server manifest 坏了就备份移走**（2026-10-06）。
    #     现场（一台 i9-13980HX + Win11 + RTX 40 系）：游戏启动后 **15 毫秒**连打 10 条
    #     `[streamline][error] ota.cpp:329 [parseServerManifest] Unexpected line in manifest file`，
    #     随后内存从 627 MB 涨到 **1694 MB**、线程掉到 1、进程自己退出 ——
    #     **没有 WER、也不像崩溃**，光看崩溃取证什么都抓不到；而包内
    #     `%LOCALAPPDATA%\NVIDIA\NGX\models\config\versions\2\files\nvngx_server_config.txt`
    #     **是 0 字节**（名字与报错的 `parseServerManifest` 直接对应）。
    #     判据读游戏 `Player.log`；命中就把 NGX 的 server manifest 与 Streamline 的 OTA 缓存
    #     **备份移走**（只搬不删，驱动/游戏下次启动会自己重建）。
    try:
        from .. import crashwatch

        if crashwatch.streamline_manifest_broken(config):
            moved = crashwatch.repair_streamline_manifest(
                config, log=lambda message: actions.append(message))
            if moved:
                actions.append(f"Streamline 的 server manifest 读不懂 → 已备份移走 "
                               f"{len(moved)} 个缓存文件（驱动下次启动会自动重建）")
            else:
                warnings.append("Streamline 的 server manifest 读不懂，但没找到可清理的缓存文件"
                                "（可能不在标准位置，请把诊断包发来）")
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"检查 Streamline 缓存失败: {exc}")

    # ① **XXMI 的配置文件本身必须先存在** —— 它是 XXMI 首次运行时生成的，空环境里没有，
    #    于是下面所有写入（game_folder / enabled_importers / 签名 / extra_libraries）
    #    全都会落空，表现为「注入失败」（2026-09-29 端到端实测定位）。
    try:
        boot = bootstrap_xxmi_config(config, log=lambda m: actions.append(m))
        if boot.get("created"):
            xxmi_bootstrapped = True
            actions.append(str(boot.get("message")))
        elif not boot.get("ok"):
            warnings.append(str(boot.get("message")))
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"准备 XXMI 配置文件失败: {exc}")

    # ⚠️ **必须在任何配置改写之前**先确保 XXMI 的签名密钥与 Security.user_signature 就位。
    # 否则会出现"后写覆盖先写"：写 extra_libraries 时才发现缺密钥、于是生成密钥并写好
    # user_signature，可紧接着上层又用手里的**旧配置副本**写回，把 user_signature 盖回空值
    # —— XXMI 启动时发现它无效，就自己重新生成一对密钥，把我们写的所有签名全废掉，
    # 再弹「Failed to validate unsecure settings!」（2026-09-29 实测：user_signature 长度 0）。
    try:
        launcher_path = config.xxmi_launcher_path
        if launcher_path is not None:
            xxmi_config = reshade_integration.xxmi_config_path(launcher_path)
            if xxmi_config is not None and xxmi_config.is_file():
                key_state = _signing.ensure_xxmi_signing_key(xxmi_config)
                if key_state.get("generated"):
                    actions.append(str(key_state.get("message") or "已生成 XXMI 签名密钥"))
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"准备 XXMI 签名密钥失败: {exc}")

    # ⚠️ **2026-10-01 修 NameError（由反馈者诊断包定位）**：本函数里从来没有名为 `log` 的
    # 局部变量（其它调用点用的是 `log=lambda ...`），而下面两处写成了 `log=log` →
    # **抛 `NameError` 被 except 吞成一条 WARN**，后果是：
    #   ① `ensure_xxmi_game_folder()` **从来没执行过** ⇒ XXMI 配置里 `active_importer` /
    #      `enabled_importers` 一直是 None ⇒ **XXMI 界面里不出现终末地的启动按钮**；
    #   ② OptiScaler 的自动移走也从来没执行过。
    # 现在统一给本函数一个局部 logger。
    def _log(message: str) -> None:
        _state._append_log(config, message)

    # 让 XXMI 知道游戏装在哪 —— 否则它界面里不会出现终末地的启动按钮（2026-09-29 空环境实测）
    try:
        game_folder_state = _xxmi_config.ensure_xxmi_game_folder(config, log=_log)
        if game_folder_state.get("changed"):
            actions.append(str(game_folder_state.get("message") or "已让 XXMI 指向游戏目录"))
        elif not game_folder_state.get("ok"):
            # 2026-10-01：失败**不再静默** —— 以前这条 message 谁都不记，于是
            # "XXMI 里没有终末地启动按钮"只能靠猜（诊断包里 active_importer=None）。
            warnings.append(str(game_folder_state.get("message") or "XXMI 未能指向游戏目录"))
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"写入 XXMI 游戏目录失败: {exc}")

    # 第三方 NGX 注入器（OptiScaler）会截走进程里**所有** NGX 调用 —— 连游戏自带的 DLSS
    # 一起 —— 而它自己的 `[DlssNr] Enabled` 默认是 false（只做超分），于是 DLSS5 的神经
    # 渲染一帧都出不来（面板 `成功NR帧 0` / `0xBAD00001`）。用户 2026-10-01 明确要求
    # 「**不是提示的问题，正常用户不会看日志，需要自动检测处理**」→ 这里在**注入之前**
    # 就把它备份移走（`game_clean.quarantine_injector`：先备份、proxy 补回系统原版、可还原）。
    try:
        from .. import game_clean

        conflict_state = game_clean.quarantine_injector(config, log=_log)
        if conflict_state.get("changed"):
            actions.append(str(conflict_state.get("message")
                               or "已移走第三方 NGX 注入器（OptiScaler）"))
        elif not conflict_state.get("ok"):
            warnings.append(str(conflict_state.get("message")
                                or "处理第三方 NGX 注入器失败"))
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"处理第三方 NGX 注入器失败: {exc}")

    # 先按两个开关同步 addon 的启停（同一底座下的 DLSS5 / 第一人称各自独立）
    # Lite 跳过整段：这些 addon 是 ReShade 插件，本版本一个都不铺。
    if not lite:
        status = _addons.component_addon_status(config)
        for component, key, label in (
            ("dlss5", "dlss5_addon_enabled", "DLSS5 神经渲染"),
            ("firstperson", "firstperson_addon_enabled", "第一人称 Endfield Enhancer"),
        ):
            want = bool(getattr(config, key, True))
            if bool(status[component]["on"]) != want:
                try:
                    moved = _addons.set_component_addons(config, component, want)
                    detail = ", ".join(moved["moved"]) or "(已一致)"
                    actions.append(f"{label} {'启用' if want else '停用'}: {detail}")
                except Exception as exc:  # noqa: BLE001
                    warnings.append(f"切换 {label} 失败: {exc}")

    # ⓪e 乳摇（sbm.dll）的部署已收进**唯一入口** `secondary_motion.ensure_injection` /
    #      自检里的 `check_secondary_motion`（2026-12-12 卡 #37）。这里不再单独部署：
    #      它既不进注入库（注入库只列 ReShade 底座与 EFMI loader），注入也由控制器
    #      在拉起 XXMI 之后直接做。

    # ⓪d **写注入库之前，先把 EFMI 的 loader 部署到位**（2026-10-06 现场）：
    #     否则 `active_efmi_loader()` 会回退到 XXMI 包目录那份，注入库里就写到**另一条路径**
    #     ⇒ XXMI 去重不掉 ⇒ `Inject('d3d11.dll, d3d12.dll, d3d11.dll')` ⇒ 第二次注入失败
    #     并且**中断整个启动**（"自检无缺失却打不开"就是这么来的）。
    try:
        deployed = _efmi_layout.ensure_efmi_loader_deployed(config, log=_log)
        if deployed:
            actions.append(deployed)
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"提前部署 EFMI loader 失败: {exc}")

    if lite:
        # Lite 只要 EFMI loader（服装 Mod 的必需品）；且 persist=False ⇒ 不写
        # config.dlss5_injection / reshade_injection（两版共用同一数据根）。
        try:
            injection = _dlss5_targets.configure_dlss5_injection(config, enabled=True, persist=False)
            folder_state = injection.get("importer_folder") or {}
            if folder_state.get("changed"):
                actions.append(str(folder_state.get("message")))
            elif folder_state and not folder_state.get("ok"):
                warnings.append(str(folder_state.get("message")))
            actions.append("XXMI 注入库: " + " + ".join(injection["extra_libraries"]))
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"写入 XXMI 注入库失败: {exc}")
    elif config.dlss5_injection:
        try:
            injection = _dlss5_targets.configure_dlss5_injection(config, enabled=True)
            # ★ 纠正 `importer_folder` 的结果要**报出来**（自检里是一条"已修好"，
            #   不是"请你自己去改"）：它直接决定 XXMI 去注入哪份 loader。
            folder_state = injection.get("importer_folder") or {}
            if folder_state.get("changed"):
                actions.append(str(folder_state.get("message")))
            elif folder_state and not folder_state.get("ok"):
                warnings.append(str(folder_state.get("message")))
            actions.append("XXMI 注入库: " + " + ".join(injection["extra_libraries"]))
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"写入 XXMI 注入库失败: {exc}")
    else:
        # 关闭时必须主动清空，否则会保留上一次写进去的 DLL（滑块看着关了、实际还在注入）
        try:
            cleared = _dlss5_targets.configure_dlss5_injection(config, enabled=False)
            if (cleared.get("importer_folder") or {}).get("changed"):
                actions.append(str(cleared["importer_folder"].get("message")))
            actions.append("XXMI 注入库已清空（注入底座关闭）")
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"清空 XXMI 注入库失败: {exc}")

    from .. import initialize

    report = initialize.ensure_all(config, log=lambda message: _state._append_log(config, message))
    actions.extend(report.get("actions", []))
    warnings.extend(report.get("warnings", []))

    # 初始化自检会把乳摇进程内桥 / EFF 部署到游戏目录 plugin/；
    # 现在再同步一次 XXMI 注入库，保证刚铺回的插件会被列入，同时绝不写入不存在的路径。
    if lite or config.dlss5_injection:
        try:
            synced = _dlss5_targets.configure_dlss5_injection(
                config, enabled=True, persist=not lite)
            actions.append("XXMI 注入库已按实际在位文件同步: " + " + ".join(synced["extra_libraries"]))
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"同步 XXMI 注入库失败: {exc}")

    # ★★ **Streamline 运行库要写进游戏目录**（2026-10-06 用户拍板）。
    #    为什么：多帧生成解锁的 6x 依赖 `nvngx_dlssg.dll` 310.9.x + Streamline 2.14.1
    #    （上游 README：`Exact DLSS-G 310.9.0/310.9.1 provider and payload validation`），
    #    而终末地自带的是 310.5.2 / 2.10.3 ⇒ 面板只会显示「Dynamic MFG requires …」。
    #    ⚠️ **写游戏目录前先备份原版**，且备份走管理器统一的备份区（`game_backup\<时间戳>\`）
    #       ⇒ 依赖页/还原入口能列出它、**一键还原能直接还原**（用户明确要求）。
    #    幂等：内容一致就不动；没下载时整段跳过。
    #    ⚠️⚠️ **2026-10-07 修：部署不能再挂在"开了多帧生成"这一个条件上** ——
    #       MFG 已被定案禁用（`deviceinfo.MFG_UNLOCK_DISABLED_FOR_THIS_GAME`），
    #       于是这段**永远不会执行**；而"游戏自带的 Streamline 太旧 ⇒ 启动几十秒就退
    #       （`0xC0000135`）"恰恰要靠它来修。实测后果（两位反馈者的诊断包对照）：
    #       依赖页**下载好了 263 MB**、游戏目录里却还是 660 KB 的旧 `sl.common.dll`
    #       ⇒ 判据每次都命中、每次都没救到。（判断依据：旧版 674,432 B / 新版 843,392 B）
    #    ⇒ **判据命中也算部署理由**：那是在**修故障**，与用不用多帧生成无关。
    # 2026-12-26：不再无条件自动覆盖游戏目录的 9 个官方 DLSS/Streamline 运行库。
    # 之前只要 server manifest 缓存读不懂就自动调用 deploy_streamline_libs()，
    # 会把官方修复刚补回来的原版再次覆盖成新版，导致 Lite/未开 DLSS5 用户陷入
    # “补回 10 个官方文件 → 7 秒后又被自己覆盖 → 下次再补 10 个”的死循环。
    # 坏掉的 server manifest 缓存仍由上方/独立步骤正常清空（备份移走）。
    # 手动/显式升级运行库仍可通过 runtime_deps.deploy_streamline_libs() 调用。
    if False and _streamline_repair_needed(config):
        try:
            deployed = runtime_deps.deploy_streamline_libs(
                config, log=lambda message: _state._append_log(config, message))
            if deployed.get("deployed"):
                actions.append(f"Streamline 运行库: {deployed.get('message')}")
                _state._append_log(config, f"Streamline 运行库: {deployed.get('message')}"
                                    f"（备份 {deployed.get('backup_stamp')}）")
            elif not deployed.get("ok"):
                warnings.append(f"Streamline 运行库未部署: {deployed.get('message')}")
        except Exception as exc:  # noqa: BLE001 - 部署失败不该拦住启动
            warnings.append(f"Streamline 运行库部署失败: {exc}")
            _state._append_log(config, f"Streamline 运行库部署失败（忽略）: {exc}")

    # ★★ **展开随包资产之后必须再对齐一次插件位置**（2026-10-06，用户现场定案）——
    #    上面的组件循环做的是"按配置把 addon 留在根目录 / 搬进 `_disabled\`"，
    #    而 `ensure_all()` 展开资产时**只判断"根目录有没有这个文件"**：发现缺，
    #    就**又解压一份回去** ⇒ 刚按配置禁用的插件被自己的展开动作撤销。
    #    实测现场（50 系那台）：`mfg_unlock_enabled = False`，可根目录里
    #    `renodx-mfgunlock.addon64`（1,191,424 B）**还在**、`_disabled\` 是空的
    #    ⇒ ReShade 照样加载它 ⇒ 用户报的就是「**关了为什么还是注入了**」。
    #    ⚠️ 受影响的不止 DLSS4：`dlss5` / `firstperson` 走的是同一条路。
    #    ⚠️⚠️ **2026-10-07 收口**：这段原来只在本函数里（另一份在 `initialize.ensure_all`
    #       末尾、而且只管 DLSS5）⇒ 走"初始化自检"那条路时不生效。现在统一走
    #       `realign_component_addons()`，两个入口共用同一份判据。
    # Lite 跳过：它归位的是 DLSS5 / 第一人称 / 面板这些 ReShade addon，本版本没有它们。
    if not lite:
        try:
            realigned = realign_component_addons(config, log=_log)
            if realigned["moved"]:
                actions.append("按开关归位插件: " + "、".join(realigned["moved"]))
            for error in realigned["errors"]:
                warnings.append(f"按开关归位插件失败（{error}）")
        except Exception as exc:  # noqa: BLE001 - 对齐失败不该拦住启动
            warnings.append(f"按开关归位插件失败: {exc}")

    for action in actions:
        _state._append_log(config, f"注入自检: {action}")
    # ⚠ **失败原因也必须落进日志文件**（rules：批处理失败原因不能只写在内存里）。
    #   2026-10-01 现场：「XXMI 里没有终末地启动按钮」在 launch.log 里**一个字都没有** ——
    #   因为 warnings 只回给前端日志窗、没写盘，事后完全查不出是哪一步没写成功。
    for warning in warnings:
        _state._append_log(config, f"WARN 注入自检: {warning}")
    return {
        "ok": not warnings,
        "actions": actions,
        "warnings": warnings,
        "initialize": report,
        # 供 UI 判断"要不要提示用户再启动一次"（第一次启动才为 True）
        "xxmi_bootstrapped": xxmi_bootstrapped,
    }


def bootstrap_xxmi_config(config: AppConfig, *, wait_seconds: int = 40,
                          log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """XXMI 的配置是**它首次运行时生成**的；刚从包里解压出来时并不存在。

    不存在时我们写的 `game_folder` / `active_importer` / `enabled_importers` /
    `extra_libraries` / 签名**全都无处落地** —— 这正是空环境「注入失败」的最后一环
    （2026-09-29 端到端实测：`写入 XXMI 注入库失败: 找不到 XXMI Launcher Config.json`）。

    做法：**先用 runas 把它拉起来一次**（XXMI 的 exe 要求管理员），等它把配置写出来
    （通常几秒），再把进程收掉；随后 `ensure_injections()` 才写我们的字段。
    本机 `ConsentPromptBehaviorAdmin=0`（直接提升、不弹 UAC），所以这一步无人值守也能过。
    """
    launcher_path = config.xxmi_launcher_path
    if launcher_path is None or not Path(launcher_path).is_file():
        return {"ok": False, "created": False, "message": msg("common.xxmi_not_configured")}
    cfg_path = reshade_integration.xxmi_config_path(launcher_path)
    if cfg_path is not None and cfg_path.is_file():
        return {"ok": True, "created": False, "message": msg("launch.xxmi_config_exists")}
    if log:
        log("XXMI 还没有配置文件（它首次运行才会生成），先启动一次让它生成…")
    image_name = Path(str(launcher_path)).name
    pids_before = _procs._image_pids(image_name)
    try:
        _spawn._spawn_elevated(config, str(launcher_path), str(Path(launcher_path).parent), show_window=0)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "created": False, "message": msg("launch.xxmi_start_failed", error=exc)}
    # ★ 注入现场时间线·**时机 2／5：XXMI 拉起后**（用户 2026-10-05 要求）。
    #   此刻 XXMI 已经在跑，而**它自己也会补写配置** —— 这正是"我们写好的注入库被第三方
    #   改掉"的窗口，所以这一张照片是后面所有点里最不能省的一张。
    try:
        from .. import injecttrace

        injecttrace.record(config, phase="xxmi-started", note="拉起 XXMI 生成配置",
                           log=log or (lambda message: None))
    except Exception as exc:  # noqa: BLE001 —— 取证失败绝不能影响启动
        if log:
            log(f"注入时间线: 记录失败（忽略）: {exc}")
    deadline = time.time() + max(5, int(wait_seconds))
    created_path: Path | None = None
    while time.time() < deadline:
        # ⚠️ 必须**每轮重新计算**路径：`xxmi_config_path()` 只在文件存在时才返回路径，
        #    一开始它必然返回 None —— 只算一次就永远等不到（第一次实测"等了 40s 没等到"
        #    就是这个原因，而配置其实早在第 ~20 秒就写好了）。
        created_path = reshade_integration.xxmi_config_path(launcher_path)
        if created_path is not None and created_path.is_file():
            break
        time.sleep(1.0)
    # 收掉这次"只为生成配置"而拉起的 XXMI。它是**提权进程**，普通权限的 taskkill 杀不掉
    # （实测：进程一直留着），所以同样走 runas。
    #
    # 但**只能杀我们自己拉起的那一个**：原先用 `taskkill /IM <映像名>`，会把用户
    # 自己刚打开的 XXMI 一起杀掉（可能丢它还没落盘的配置）。这里改成 PID 差分
    # （2026-10-01 修 ⑨）。
    try:
        import ctypes

        cwd = str(Path(launcher_path).parent)
        started: set[int] = set()
        # XXMI 是**提权启动**的，进程可能要几秒才出现在列表里 —— 先给它一点时间再下结论
        for _ in range(6):                     # 最多约 3 秒
            started = _procs._image_pids(image_name) - pids_before
            if started:
                break
            time.sleep(0.5)
        if started:
            for pid in sorted(started):
                ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", "taskkill", f"/PID {pid} /F", cwd, 0,
                )
        else:
            # ⚠️⚠️ **绝不回退到 `taskkill /IM <映像名>`**（2026-10-04 修的 U2）。
            # 那个写法会把**用户自己刚打开的** XXMI 一起杀掉（可能丢掉它还没落盘的配置），
            # 而这里的注释一直写着"只杀我们自己拉起的那一个" —— 实现与承诺正好相反。
            # 抓不到就如实说明、让用户自己关：误杀别人的进程比"多开着一个窗口"严重得多。
            if log:
                log(f"没能抓到自己拉起的 {image_name}（可能启动较慢）—— "
                    f"若 XXMI 窗口还开着，请手动关掉它，配置已经写好了。")
        time.sleep(2.0)
    except Exception:  # noqa: BLE001
        pass
    if created_path is not None and created_path.is_file():
        return {"ok": True, "created": True,
                "message": msg("launch.xxmi_first_run_hint")}
    return {"ok": False, "created": False,
            "message": msg("launch.xxmi_config_timeout", seconds=wait_seconds)}


def needs_streamline_repair(manifest_broken: bool | None) -> bool:
    """纯判定：Streamline 清单被判"坏"时才需要修（判不出来按不修处理）。"""
    return bool(manifest_broken)


def _streamline_repair_needed(config: AppConfig) -> bool:
    """游戏自带的 Streamline 是不是"太旧到会拖垮启动"。

    判据与 `runtime_deps.ensure_streamline` 里用的**是同一个**
    （`crashwatch.streamline_manifest_broken`）—— 那边用它决定"**要不要下载**"，
    这里用它决定"**要不要部署**"。**两处必须同源**，否则就会出现"下载了却不装"：
    2026-10-07 两位反馈者的现场正是如此（依赖页下好了 263 MB，游戏目录里
    还是 674,432 B 的旧 `sl.common.dll`，新版是 843,392 B）。

    壳：取数与异常处理在这里，判定在纯函数 `needs_streamline_repair`。
    """
    try:
        from .. import crashwatch

        return needs_streamline_repair(crashwatch.streamline_manifest_broken(config))
    except Exception:  # noqa: BLE001 —— 判据异常不该拦住启动
        return False
