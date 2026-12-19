# SPDX-License-Identifier: AGPL-3.0-only
r"""自检编排：**唯一的一份顺序**。

⚠️⚠️ 这个顺序不是随便排的，每一条"必须排在 X 之后"都有现场事故出处（写在下面）。
**改顺序之前先把那段注释读完** —— 排错会复现「面板能开、按键全不生效」或
「插件被展开放回底座目录、ReShade 照样加载已停用的 addon」。

分层：本模块只按顺序调领域模块（判定在各自模块里），不碰磁盘、不碰注册表。
"""
from __future__ import annotations

from typing import Any, Callable

from . import assets as _assets
from . import components as _components
from . import dlss5_feed as _feed
from . import dlss5_files as _dlss5_files
from . import dlss5_preset as _preset
from . import dlss5_runtime as _dlss5_runtime
from . import game_dir as _game_dir
from . import mods as _mods
from . import panel as _panel
from . import ports as _ports
from . import reshade_ini as _reshade_ini
from . import runtime_libs as _runtime_libs
from . import staging as _staging
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def ensure_all(ports: _ports.Ports, config: Any,
               log: Callable[[str], None] | None = None) -> dict[str, Any]:
    r"""逐项校验 + 补齐，返回完整报告。"""
    report = Report()
    # Lite 不含 ReShade：下面这一整段（随包资产展开 + DLSS5/ReShade 的十几项自检）
    # 全都会展开资产或写 ReShade 文件 ⇒ 一项都不跑。保留的检查与 ReShade 无关，见各自注释。
    lite = ports.components.is_lite()
    if not lite:
        # 先把随包资产展开（DLSS5 底座与游戏目录补齐都要用到它们）
        _assets.check_bundled_assets(ports, config, report, log)
    else:
        # Lite 不含 ReShade/DLSS5，但 RabbitFX 随包前置与 ReShade 无关
        _assets.check_rabbitfx_bundled(ports, config, report, log)
    # ★ 游戏本体路径自愈（2026-10-13）：必须排在**任何会写游戏目录的动作之前** ——
    #   否则下面那些"补 proxy / 部署运行库 / 净化还原"全打在一个已不存在的旧目录上，
    #   界面还全绿（用户原话：「机器问题需要管理器能自己修，比如 exe 不存在自动寻找」）。
    _game_dir.check_game_path(ports, config, report, log)
    # 官方文件**不在本地留副本**（用户 2026-12-12 口径）：老机器上残留的
    # `<数据根>/game_original/files/` 在这里清掉；还原一律走官方网络取回。
    _game_dir.check_official_backup_residue(ports, config, report, log)
    if not lite:
        _dlss5_files.check_dlss5_dir(ports, config, report, log)
        _reshade_ini.check_reshade_ini(ports, config, report, log)
        # NR 必须等「第一人称插件的相机 hook」装好之后再开（2026-10-05 定案）——
        # 放在 ini 处理**之后**：这一步直接改生效那份 `ReShade.ini` 的 `[RenoDX.DLSS5]`。
        _reshade_ini.check_defer_nr_until_camera_hook(ports, config, report, log)
        # shader 依赖要先补齐，否则 preset 里启用的 technique 编不过（"编译出错"）
        _dlss5_files.check_dlss5_shaders(ports, config, report, log)
        _preset.check_dlss5_preset(ports, config, report, log)
        # NGX 消费者检查：检测到第三方截获（OptiScaler）就**自动移走**（用户要求"自动检测处理"，
        # 不是写一句说明让用户自己看日志）
        # 显卡支持范围决定 DLSS5 能否使用（不支持 → 自动关掉开关）
        _dlss5_runtime.check_dlss5_gpu_support(ports, config, report, log)
        # 运行库架构自检：这份 `nvngx_dlssnr.dll` 含不含**本机显卡的内核**（不含就自动换一份）
        _dlss5_runtime.check_dlssnr_arch(ports, config, report, log)
        _arch_just_fixed = any(
            item.get("key") == "dlss5:nr_arch" and item.get("fixed")
            for item in (getattr(report, "items", None) or [])
        )
        _dlss5_runtime.check_dlss5_ngx_consumer(ports, config, report, log)
        # 面板合成键有没有和别的 addon 快捷键撞车（F6/F7 撞车事故的兜底检查）
        _panel.check_panel_hotkey_conflicts(ports, config, report, log)
        # 面板协议的**语法**体检（生成 controller.ini 时同时产出的 controller.lint.txt）
        _panel.check_panel_protocol_lint(ports, config, report, log)
        # DLSS5 的 NR 上次到底绑上没有（刚自动换完运行库架构时跳过旧日志误报）
        if not _arch_just_fixed:
            _dlss5_runtime.check_dlss5_nr_binding(ports, config, report, log)
        # 游戏自带 DLSS → 自动停用「喂帧组件」（设置页有开关，默认开启）
        _feed.check_dlss5_feed_redundant(ports, config, report, log)
        # ⚠️ `NRStyle` **只报告、不改动**（2026-10-07 更正：这条注释原来写着"→ 自动改回 0"，
        #    而那个自动改动的动作早就按用户要求删掉了 ⇒ 注释与实际行为相反，会误导排查）。
        #    现在只把当前值如实写进自检；`NRStyle=2` 与崩溃的因果归因已定案不成立。
        _feed.check_dlss5_nrstyle(ports, config, report, log)
        # 游戏目录的 DLSS 运行库（会把 nvngx_* 写进游戏目录）—— Lite 不写游戏目录的 DLSS 资产。
        _runtime_libs.check_game_libs(ports, config, report, log)
        _assets.check_bundled_versions(ports, config, report, log)
        # VC++ 运行库版本（2026-10-05 加）：issue #16 的退出码是 STATUS_DLL_NOT_FOUND，
        # 而注入链上唯一依赖它的组件是 dlss5-feed.addon64 ⇒ 先把版本号这条判据采下来。
        _runtime_libs.check_vc_runtime(ports, config, report, log)
    else:
        _runtime_libs.check_game_dir_mismatch(ports, config, report, log)
    _components.check_controller(ports, config, report, log)
    # 统一面板（覆盖层两版通用；ReShade 插件模式仅完整版）。必须在控制器生成之后。
    if not lite or str(getattr(config, "panel_backend", "overlay") or "overlay").strip().lower() == "overlay":
        _panel.check_hotkey_panel(ports, config, report, log)
    _staging.check_staging(ports, config, report, log)
    _mods.check_mod_conflicts(ports, config, report, log)
    # Endfield Poser 必须在乳摇**之前**：它的 proxy 会加载 plugin 下所有 dll（含
    # sbm.dll），而乳摇的 ensure_injection 看到"proxy 已经在位"就会跳过 —— 顺序反了
    # 会先生成 sbm 版 loader，白多一次覆盖（两个 loader 都能加载对方的插件，但统一
    # 用 Poser 那份更省事，它还带身份标记可自证）。
    _components.check_poser(ports, config, report, log)
    _components.check_eff(ports, config, report, log)
    _components.check_secondary_motion(ports, config, report, log)
    # EndfieldJiggle（触摸形变 Mod）：与上面两个**没有 loader 归属纠缠**（它不写游戏目录、
    # 不用 proxy），放在最后只是让"游戏目录侧"的三项连在一起；2026-12-12 起这一项只做
    # **只读识别**（不下载、不安装）。
    _components.check_jiggle_efmi(ports, config, report, log)
    # 2026-12-11 下线：不再要求「proxy 有 .bak 原版备份」，也不再报「系统模块被顶替」——
    # 原版游戏文件走官方启动器的「校验 / 修复」（联网）获取，本地 .bak 不是前置条件。

    # ⚠️⚠️ **本函数展开过资产 ⇒ 最后必须按开关把所有 addon 与面板归位一次**（必须放最后）。
    # 为什么非要在最后：本函数**第 1 步** `check_bundled_assets` 会把随包 addon
    # **无条件展开到 `runtime\dlss5\` 顶层**（它不认识开关），而 `launcher` 按开关做的
    # 停用**发生在本函数之前** ⇒ 展开动作把刚停用的 `renodx-dlss5*.addon64` /
    # `trans-zh.addon64` **又放回了顶层**，ReShade 下次启动照样加载它们。
    # 现场（2026-10-05 反馈者，Intel Arc、无 N 卡）：配置 `dlss5_addon_enabled=False`，
    # launch.log 里却是「停用 → 展开内置资产」的顺序，ReShade 最终实载 5 个 addon。
    # 放在最后还有一个好处：它同时兜住「别的步骤、以后的改动」又把 addon 放回的情况。
    #
    # ⚠️⚠️ **2026-10-07 收口（用户报「dlss4 还是能开」）**：这段原来**只处理 DLSS5**
    #   （`if not dlss5_addon_enabled: set_component_addons(config,"dlss5",False)`），
    #   于是只要走"初始化自检"这条不经过一键启动的路，`renodx-mfgunlock.addon64`
    #   就会被展开放回顶层、没人再管它。实测现场（lzh18，v1.1.0）：
    #   `mfg_unlock_enabled=False`、`_disabled\` 不存在，而根目录里
    #   `renodx-mfgunlock.addon64`（1,191,424 B）**在**、mtime 正是他点"初始化自检"
    #   的那一秒 ⇒ ReShade 照样加载它。现在与 `ensure_injections()` 共用
    #   `launcher.realign_component_addons()`（三个组件 + 面板），不再两处各写一套。
    # Lite 跳过整段：它按开关搬的是 DLSS5 / 第一人称 / 面板这些 ReShade addon（本版本没有）。
    if not lite:
        try:
            realigned = ports.components.realign_component_addons(config, log=log)
            moved = realigned.get("moved") or []
            if moved:
                report.add("addons:realigned", True,
                           "已按启动页的开关把插件归位（展开资产会把停用的插件放回底座目录，"
                           "所以每次展开之后都要再来一次）：" + "、".join(moved),
                           fixed=True)
            else:
                report.add("addons:realigned", True, "插件位置与启动页开关一致")
            for error in realigned.get("errors") or []:
                report.add("addons:realigned", False,
                           f"按开关归位插件失败（{error}）—— ReShade 可能仍会加载已停用的插件",
                           manual=True)
        except Exception as exc:  # noqa: BLE001
            report.add("addons:realigned", False,
                       f"按开关归位插件失败（ReShade 可能仍会加载已停用的插件）: {exc}",
                       manual=True)

    # ★★ **最后再清一次「已退役的旧 NR 引擎」**（2026-10-07 实测抓到，与上面那条同源）。
    #
    #    现场（本机）：`runtime\dlss5\` 里同时躺着
    #      `renodx-dlss5-4.7_汉化.addon64`（旧，已退役）与 `renodx-dlss5.addon64`（新版 7.0.0-rc8）。
    #    两者注册名**完全相同**（"DLSS 5 Neural Rendering"）⇒ ReShade 日志：
    #      `ERROR | Failed to register add-on … already registered!`
    #      `ERROR | Failed to load add-on … with error code 1114!`
    #      `ERROR | vtable::Hook(Failed to find NVSDK_NGX_D3D12_EvaluateFeature_C)`
    #    ⇒ **NR 实际没生效**。这正是上游警告的「Never install two neural add-ons …
    #    it does nothing at all for the whole session」。
    #
    #    根因：本函数**第 1 步** `check_bundled_assets` 会把随包 addon 无条件展开到顶层
    #    （`retire_stale_nr_addons()` 跑在它**之前** ⇒ 展开又把退役那份铺了回来；旧数据根的
    #    `assets\dlss5\manifest.json` 里还列着它）。**与上面"按开关归位"是同一个病**：
    #    展开会撤销前面的动作，所以兜底必须放在最后一步。
    # Lite 跳过：退役的 NR 引擎是 ReShade addon，本版本不碰 dlss5 目录。
    if not lite:
        try:
            parked = ports.components.retire_stale_nr_addons(config, log=log)
            if parked:
                report.add("dlss5:retired_nr_parked", True,
                           "已把退役的旧 NR 引擎移出底座目录（两个同名 neural addon 同装会让"
                           "**两个都不工作**）：" + "、".join(parked),
                           fixed=True)
        except Exception as exc:  # noqa: BLE001
            report.add("dlss5:retired_nr_parked", False,
                       f"清理退役 NR 引擎失败（ReShade 可能同时加载新旧两份，NR 会失效）: {exc}",
                       manual=True)

    payload = report.to_dict()
    for action in payload["actions"]:
        _log(log, f"初始化补齐: {action}")
    for warning in payload["warnings"]:
        _log(log, f"WARN 初始化: {warning}")
    ok_count = sum(1 for c in payload["checks"] if c["ok"])
    _log(
        log,
        f"初始化自检: {ok_count}/{len(payload['checks'])} 项就绪"
        + (f"，已补齐 {len(payload['actions'])} 项" if payload["actions"] else "")
        + (f"，待人工处理 {len(payload['pending'])} 项" if payload["pending"] else ""),
    )
    return payload
