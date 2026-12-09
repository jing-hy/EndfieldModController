# SPDX-License-Identifier: AGPL-3.0-only
r"""DLSS5 的**运行前提**：显卡支不支持、落地那份运行库有没有本机架构、
有没有第三方在截获 NGX、上次进游戏时 NR 到底绑上没有。

这一族全是"**先判断能不能用**"的性质：判错一次，用户就会为了一个硬件限制
反复重装组件（2026-10-05 的 40/30/20 系「NR 帧恒为 0」就是这么来的）。
"""
from __future__ import annotations

import re
from typing import Any, Callable

from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def check_dlss5_gpu_support(ports: _ports.Ports, config: Any, report: Report,
                            log: Callable[[str], None] | None = None) -> None:
    r"""**按显卡支持范围决定 DLSS5 能不能用**（不支持的机器 → 自动关掉，也不给手动开）。

    判据的唯一实现是 `deviceinfo.dlss5_supported()`：**NVIDIA + 型号名含 RTX
    （= 有 tensor core）⇒ RTX 20 系及以上都支持**。

    支持范围两度变更，这里跟着走、不自己判代次：
    * 2026-10-01：「开启时检测机器，如果不是 50 系就默认关 dlss5，开启 dlss5 的时候
      弹窗说明拒绝」—— 当时 DLSS5 首发只有 50 系运行库；
    * **2026-10-05**：「去掉所有对非 50 系的锁，换成对 a 卡和 10 系及以下和核显」——
      社区的架构重定向运行库到位后，40/30/20 系不再需要被挡（见 `runtime_assets` 的变体表）。

    这里**永远判 ok=True**：不支持的机器不是用户的故障（硬件不支持），不需要"待处理"；
    真发现开关还开着就顺手关掉（`fixed` 语义），并在消息里说清为什么。
    """
    components = ports.components
    files = ports.files
    try:
        supported, gpu, reason = components.dlss5_supported()
    except Exception as exc:  # noqa: BLE001
        report.add("dlss5:gpu_support", True, f"读不到设备信息（{exc}）—— 跳过显卡代次检查")
        return
    if supported:
        # ⚠️ **把 `reason` 也带上**（2026-10-05）：支持范围扩大后，"本机该用哪一份运行库
        # 变体"是排查"NR 不出帧"的第一判据，诊断包里必须有它。
        report.add("dlss5:gpu_support", True, f"满足 DLSS5 硬件前提：{gpu}｜{reason}")
        return
    turned_off = False
    if getattr(config, "dlss5_addon_enabled", True):
        config.dlss5_addon_enabled = False
        try:
            files.save_config(config)
        except (OSError, ValueError):
            # ValueError = 这份 config 还没落过盘（没有 _config_path）——
            # 自检不能因为"存不下去"就崩，内存里已经改掉了，行为是对的。
            pass
        try:
            components.set_component_addons(config, "dlss5", False)
            components.configure_dlss5_injection(config, enabled=True)
        except Exception:  # noqa: BLE001 - 关不掉文件不影响判词
            pass
        turned_off = True
        _log(log, f"DLSS5 已自动关闭：{gpu} —— {reason}")
    report.add(
        "dlss5:gpu_support",
        True,
        (f"{reason}　" + ("已自动关闭 DLSS5 开关。" if turned_off else "DLSS5 开关保持关闭。")),
    )


def check_dlssnr_arch(ports: _ports.Ports, config: Any, report: Report,
                      log: Callable[[str], None] | None = None) -> None:
    r"""**运行库架构自检**：`nvngx_dlssnr.dll` 里有没有本机显卡的 CUDA 内核？

    为什么必须有（2026-10-05 换方案的配套）：DLSS5 的运行库是**按架构分别编译**的 ——
    NVIDIA 官方那份只带 sm_120（Blackwell），社区重定向版才带 sm_89 / sm_86 / sm_75。
    换显卡、被整合包替换文件、双卡机器换了主卡，只要落地的文件与本机架构不符，游戏里就是
    `feature 18 create failed with 0xBAD00001`，而用户完全看不出原因（本项目此前实测到的
    40 系失败，根因正是"随包那份只有 sm_120"）。

    判据（实测三份文件得出）：文件 fatbin 里含本机 sm ⇒ 正常；不含/读不出 ⇒ **自动换成
    `select_dlssnr_variant()` 选出的那一份**（旧文件留 `.bak`，可回退）。

    * 不支持的机器（A 卡 / 核显 / GTX）整项跳过 —— 不制造噪音；
    * 快路径先看 marker（不碰 165 MB），只有对不上才真扫 fatbin（实测 0.1 秒）。
    """
    components = ports.components
    try:
        choice = components.select_dlssnr_variant(config)
    except Exception as exc:  # noqa: BLE001
        report.add("dlss5:nr_arch", True, f"读取运行库变体失败（不影响使用）: {exc}")
        return
    if choice.sm is None:
        report.add("dlss5:nr_arch", True, "本机显卡不使用 DLSS5 神经渲染（跳过运行库架构检查）")
        return
    if choice.source_kind == "installed":
        report.add("dlss5:nr_arch", True,
                   f"运行库架构与本机显卡匹配（{components.dlssnr_target()} = 变体 "
                   f"`{choice.effective}`，本机 sm_{choice.sm}）")
        return
    # 快路径说"不确定/不匹配" → 慢路径真扫一次（换卡、被替换、marker 丢失都会走到这里）
    try:
        choice = components.select_dlssnr_variant(config, rescan=True)
    except Exception as exc:  # noqa: BLE001
        report.add("dlss5:nr_arch", True, f"扫描运行库架构失败（不影响使用）: {exc}")
        return
    if choice.source_kind == "installed":
        report.add("dlss5:nr_arch", True,
                   f"运行库架构已确认匹配（变体 `{choice.effective}`，本机 sm_{choice.sm}）")
        return
    if not choice.ok:
        report.add("dlss5:nr_arch", False,
                   f"找不到含本机架构（sm_{choice.sm}）的 DLSS5 运行库：{choice.reason}",
                   manual=True)
        return
    try:
        result = components.ensure_dlssnr(config, log=log, force=True, rescan=True)
    except Exception as exc:  # noqa: BLE001
        report.add("dlss5:nr_arch", False, f"按显卡架构切换运行库失败: {exc}", manual=True)
        return
    if result.ok:
        report.add("dlss5:nr_arch", True,
                   f"已按你的显卡架构切换运行库：{result.message}", fixed=True)
    else:
        report.add("dlss5:nr_arch", False,
                   f"按显卡架构切换运行库没成功：{result.message}", manual=True)


def check_dlss5_ngx_consumer(ports: _ports.Ports, config: Any, report: Report,
                             log: Callable[[str], None] | None = None) -> None:
    r"""有没有第三方在**截获 NGX**（目前已知的是 OptiScaler）—— **有就自动处理掉**。

    2026-10-01 加，起因是一份真实诊断包 + 用户发的三张面板截图：`ReShade.log` 报
    `Failed to find NVSDK_NGX_D3D12_EvaluateFeature_C`，面板 `成功NR帧 ≈ 0`、
    `最新NR NGX结果 0xBAD00001`，用户说「未启动 DLSS5 / NR 也是 0」。根因是那台机器装了
    **OptiScaler DLSS-NR（`WINHTTP.dll` 注入）**：它把进程里**所有** NGX 调用截走
    （连游戏自带的 DLSS 一起），而它自己的 `[DlssNr] Enabled` 默认是 `false`、只做超分 ——
    于是 DLSS5 的神经渲染一帧都出不来。

    ⚠️ 我第一版把这里写成"给用户一句说明（这都属正常）"，方向是错的：
    ① OptiScaler 接管并**不是"正常"**，它让功能真的不工作；② 用户 2026-10-01 明确说
    「**不是提示的问题，正常用户不会看日志，需要自动检测处理**」。
    现在改成：**检测到就备份移走**（`game_clean.quarantine_injector`，proxy 补回系统原版、
    备份区可还原），并只报一项 `dlss5:ngx_conflict`（`fixed=True`）。
    """
    files = ports.files
    components = ports.components
    if not getattr(config, "dlss5_addon_enabled", True):
        report.add("dlss5:ngx_consumer", True, "DLSS5 已在启动页关闭（跳过 NGX 消费者检查）")
        return
    game_dir = files.game_dir(config, allow_scan=False)
    if game_dir is None:
        game_dir = files.game_dir(config)
    try:
        info = components.optiscaler_present(game_dir)
    except Exception as exc:  # noqa: BLE001
        report.add("dlss5:ngx_consumer", True, f"检查 NGX 消费者时出错（不影响使用）: {exc}")
        return
    if info.get("present"):
        hits = "、".join(info.get("files") or [])
        result = components.quarantine_injector(config, log=log)
        if result.get("changed"):
            report.add(
                "dlss5:ngx_conflict", True,
                f"检测到 OptiScaler（第三方 NGX 注入器：{hits}）会截走 NGX 调用，"
                f"导致 DLSS5 的神经渲染一帧都出不来（面板会显示「成功NR帧 0」与 "
                f"「最新NR NGX结果 0xBAD00001」）——**已自动备份并移走** → "
                f"{result.get('backup_dir')}（要恢复就把里面的文件放回游戏目录）。"
                f"请重新进游戏，确认面板的「成功 NR 帧」开始增长、`NGX Hook 创建` > 0。",
                fixed=True,
            )
            _log(log, f"DLSS5 NGX 冲突: 已自动移走 OptiScaler（{hits}）→ {result.get('backup_dir')}")
        else:
            report.add(
                "dlss5:ngx_conflict", False,
                f"检测到 OptiScaler（{hits}），但自动移走失败：{result.get('message')}",
                manual=True,
            )
        return
    report.add("dlss5:ngx_consumer", True, "未检测到第三方 NGX 接管（走 ReShade 自己的 NGX hook 路线）")


def check_dlss5_nr_binding(ports: _ports.Ports, config: Any, report: Report,
                           log: Callable[[str], None] | None = None) -> None:
    r"""**上次进游戏时 DLSS5 的 NR 到底绑上没有？**没绑上就说清是哪一类原因。

    2026-10-01 一份真实反馈（v0.8.0）：「dlss5 也启动不了」——面板 `成功NR帧 0`、
    `超分: 请求ON | 活动OFF | 比例1.00`、`最新NR NGX结果 0xBAD00001`。查 `ReShade.log`
    看到真正的原因（原文）：

        DLSS5 Generic: NR upscaling is not applicable: the game's DLSS already renders at
        output resolution (2560x1440 vs output 2560x1440 (native)) format=28

    也就是**游戏内超分档位选在"原生/DLAA"**：DLSS5 的神经渲染是"重建更高的分辨率"，
    游戏已经按 2560x1440 原生输出，NR 没有放大任务 → NGX 直接拒绝创建 feature
    （`0xBAD00001`）。**这不是装坏了**，但用户不可能从那个码看出来，所以在这里如实报出
    并给出**具体动作**（游戏画面设置里把超分档位改成质量/平衡/性能）。

    判据只认**最近一次运行**的日志（以最后一个 `Initializing crosire's ReShade` 为界），
    没证据就不报 —— 不许拿上一次运行的结果吓人。

    ⚠️ **判据修正（2026-10-01 当天我在这里判错过一次，别再犯）**：`NR upscaling is not
    applicable: the game's DLSS already renders at output resolution` **只是一条 INFO**，
    DLAA / 原生档位下必然出现 —— 而 DLSS5 在那种情况下**照样正常工作**（用户原话：
    「我用的 dlaa 也能正常使用」；本机日志里 `created inline NR resources 3840x2160 ->
    3840x2160 (native)` 与 `inline feature 18 evaluation succeeded` 同时成立）。
    所以这句**绝不能**当失败判据；真正的失败信号是 `feature 18 create failed`。
    """
    files = ports.files
    components = ports.components
    if not getattr(config, "dlss5_addon_enabled", True):
        report.add("dlss5:nr_binding", True, "DLSS5 已在启动页关闭（跳过 NR 绑定检查）")
        return
    # ── 读**生效那份** `ReShade.log`（2026-10-06 修）─────────────────────────────
    # ⚠️ 以前这里读 `runtime\dlss5\ReShade.log` —— 那样本判据**在正常配置下永远空转**：
    #    ReShade 的基准目录是 `runtime\reshade`（`RESHADE_BASE_PATH_OVERRIDE`），日志只写
    #    在那里；反馈者诊断包里 `dlss5/ReShade.log` 一直是「按当前配置不存在」⇒ 每次都走
    #    「还没有 ReShade.log（没进过游戏，跳过）」。**判据读错文件 = 判据不存在**。
    log_path: Any = None
    try:
        candidate = components.reshade_log_path(config)
        if files.is_file(candidate):
            log_path = candidate
    except Exception:  # noqa: BLE001 - 取不到就退回旧位置，不能让自检本身崩掉
        log_path = None
    if log_path is None:
        legacy = config.dlss5_path / "ReShade.log"
        log_path = legacy if files.is_file(legacy) else None
    if log_path is None:
        report.add("dlss5:nr_binding", True, "还没有 ReShade.log（没进过游戏，跳过）")
        return
    try:
        text = files.read_text(log_path, encoding="utf-8", errors="replace")
    except OSError as exc:
        report.add("dlss5:nr_binding", True, f"读不到 ReShade.log（{exc}）")
        return
    # 只看最后一次运行：日志是追加的，老结果不能拿来判断现在
    marker = "Initializing crosire's ReShade"
    last = text.rfind(marker)
    recent = text[last:] if last >= 0 else text
    # ★ **"正常出帧"必须是"帧数真的在涨"**（2026-10-06 修）：以前只要日志里出现
    #   `evaluation succeeded` 就算正常 —— 而引擎**第一帧**就会打
    #   `inline feature 18 evaluation succeeded (count=1, ...)`，紧接着
    #   `NR workset pool exhausted; preserving game output for this evaluation`。
    #   于是"建了特征却一帧没出"被这条判据判成了"正常出帧"（反馈者机器上的实况：
    #   面板「成功NR帧 4」永远不动，自检却说一切正常）。
    counts = [int(value) for value in re.findall(r"evaluation succeeded \(count=(\d+)", recent)]
    best = max(counts) if counts else 0
    if best > 1:
        report.add("dlss5:nr_binding", True,
                   f"上次进游戏时 DLSS5 的 NR 正常出帧（日志里评估到第 {best} 帧）")
        return
    # ★ **建了 feature 18 却一帧没出**：引擎的 workset 池 fail closed —— 4 代 scratch
    #   workset 用满后，它认为那批 GPU 提交始终没完成（队列围栏没回来），于是**每一帧都
    #   把游戏自己的画面原样放行**（`preserving game output for this evaluation`）。
    #   2026-10-06 定案"与设置无关"：本机（同显卡、同驱动、同 NR 参数、同注入栈）
    #   复刻后照样出帧到 count=60；反馈者那台换版本、换打开时机（启动即开 / 中途手动开）
    #   结果都一样 ⇒ 改设置、重装组件都不可能修好它，别让用户白折腾。
    if ("workset pool exhausted" in recent
            or "NR workset completion fence could not be signaled" in recent):
        report.add(
            "dlss5:nr_frames", False,
            "上次进游戏时 DLSS5 的神经渲染**建立了特征、但一帧都没产出**：日志里 "
            "`feature 18 created` 之后紧跟 `NR workset pool exhausted` —— 引擎的 workset 池"
            "「fail closed」了（它认为那批 GPU 提交始终没完成，于是每帧都把游戏自己的画面"
            "原样放行）。**这不是设置问题**：改 NR 风格 / 强度 / 超分档位、重装组件、换版本"
            "都改变不了它 —— 请直接导出诊断包反馈，不必再折腾设置。",
            manual=True,
        )
        return
    if "feature 18 create failed" in recent or "NR feature create failed" in recent:
        # 这个码（`0xBAD00001` = NGX 回「不支持该特性」）有**两种完全不同的成因**，必须分开说：
        #   ① 卡本来就跑不了（A 卡 / Intel / 核显 / GTX：没有 tensor core）→ 硬件不支持，别折腾；
        #   ② 卡跑得了，但**落地的那份运行库不含本机架构** —— 2026-10-05 实测定案的根因
        #      （随包那份只有 sm_120，所以 40/30/20 系必然失败）。这种要给出可执行方向。
        sm = None
        gpu = ""
        try:
            info = components.device_info()
            names = " / ".join(str(a.get("name") or "") for a in (info.get("adapters") or []))
            gpu = "、".join(
                str(a.get("name")) for a in (info.get("adapters") or [])
                if "nvidia" in str(a.get("name", "")).lower()
            ) or names
            sm = components.best_rtx_sm()
        except Exception:  # noqa: BLE001
            sm = None
        if sm is None:
            report.add(
                "dlss5:nr_binding", True,
                f"上次进游戏时 DLSS5 的 NR 没建起来（`feature 18 create failed with 0xbad00001`）——"
                f"你的显卡是 **{gpu or '未检测到 NVIDIA RTX 显卡'}**。DLSS5 神经渲染需要 NVIDIA 的 "
                f"tensor core（RTX 20 系及以上才有），**这属于硬件不支持、不是装坏了**，"
                f"不用再折腾任何设置。",
            )
            return
        archs: set[int] = set()
        try:
            target = config.dlss5_path / components.dlssnr_target()
            if files.is_file(target):
                archs = components.dll_architectures(target)
        except Exception:  # noqa: BLE001
            archs = set()
        if archs and sm not in archs:
            report.add(
                "dlss5:nr_binding", False,
                f"上次进游戏时 DLSS5 的 NR 没建起来：**落地的那份运行库不含你显卡的架构**"
                f"（本机需要 sm_{sm}，而文件里只有 "
                f"{'、'.join('sm_' + str(item) for item in sorted(archs))}）—— 这正是 40/30/20 系"
                f"「NR 帧恒为 0」的根因。自检会按架构重新切换一份，切完进游戏再开一次 NR。",
                manual=True,
            )
            return
        report.add(
            "dlss5:nr_binding", False,
            f"上次进游戏时 DLSS5 的 NR 没建起来（`feature 18 create failed with 0xbad00001`），"
            f"而本机显卡（sm_{sm}）与运行库架构是**匹配**的 —— 那就要看驱动与 addon 版本的组合："
            f"`renodx-dlss5` 在驱动 ≥616.64 上有已知的 evaluate 失败（上游实测 4.55 通过 300/300、"
            f"4.7 通过 0/300）。请把显卡型号、驱动版本，以及 `ReShade.log` 里 "
            f"`feature 18 create failed` 前后 20 行发出来。",
            manual=True,
        )
        return
    report.add("dlss5:nr_binding", True, "上次运行的日志里没有 NR 失败记录")
