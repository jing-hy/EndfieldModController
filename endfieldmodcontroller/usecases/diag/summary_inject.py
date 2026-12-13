# SPDX-License-Identifier: AGPL-3.0-only
"""证据摘要·注入侧：游戏目录注入了什么、NGX 消费者是谁、缺哪个 DLL、注入时间线。

⚠️ 与崩溃域的边界：**"崩没崩 / 是哪一类"的判定在崩溃域**；
这里回答的是"现场长什么样"（谁铺进来的、缺哪一份、时间线几张照片）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .ports import Ports


def game_injection_summary(ports: Ports, config: Any, game_dir: Path | None) -> list[str]:
    """summary 里那段"游戏目录注入了什么"的精简版（完整清单在 `game-inventory.txt`）。"""
    lines = ["", "-- 游戏目录注入（游戏起不来 / 缺 DLL 时先看这里）--"]
    if game_dir is None or not ports.files.is_dir(game_dir):
        lines.append(f"（没有游戏目录：{game_dir}）")
        return lines
    game = Path(game_dir)
    # ⚠️ 扫 **游戏根 + 含 exe 的子目录**（2026-10-09）：只扫根目录时，
    #    `<game>\AntiCheatExpert\` 里躺着一整套 ReShade 也**一份包都报不出来**
    #    （实测 13 份诊断包的这一段全写着"没有检测到第三方注入 proxy"）。
    for root in ports.observe.injection_scan_roots(game):
        for name in ports.observe.loader_proxy_modules():
            path = root / name
            if not ports.files.is_file(path):
                continue
            try:
                if not ports.observe.looks_like_loader_proxy(path):
                    continue
                kind = ports.observe.loader_kind(path) or "未知"
                size = ports.files.size(path)
            except (OSError, AttributeError):
                continue
            label = name if root == game else f"{root.name}/{name}"
            backup = path.with_name(name + ".bak")
            lines.append(f"{label}: loader proxy（归属={kind}）{size:,} B；"
                         f"原版备份 {backup.name}：{'在' if ports.files.is_file(backup) else '**缺失 —— 无法安全还原**'}")
    # ★ 2026-10-07 加：**proxy 顶替系统模块这件事本身要连同后果一起写出来**，
    #   不能只留 "loader proxy（归属=poser）" 这种中性描述。
    #   （实测：这种状态下游戏每次启动都在 25–33 秒后以 0xC0000135 退出，
    #     而自检当时全部就绪、用户从界面上看不出来。）
    try:
        hijacked: list[str] = []
        for name in ports.observe.proxy_names():
            path = game / name
            try:
                if ports.files.is_file(path) and ports.observe.looks_like_loader_proxy(path):
                    hijacked.append(name)
            except OSError:
                continue
        if hijacked:
            owners: list[str] = []
            if bool(getattr(config, "poser_injection", False)):
                owners.append("Poser")
            if bool(getattr(config, "secondary_motion_injection", False)):
                owners.append("乳摇")
            if owners:
                who = f"对应注入开关开着：{'、'.join(owners)}"
            else:
                who = "对应注入开关都已关闭 ⇒ 属于净化后没清干净的残留"
            lines.append(
                "⚠ **系统模块被 loader proxy 顶替**：" + "、".join(hijacked) + f"（{who}）"
                "—— 可用配方要求这两个文件是游戏原版；实测这种状态游戏会在启动十几秒后"
                "崩在 Vulkan 交换链创建处（`Player.log` 末行是 `HGSwapchain Adjust ...`，"
                "退出码 `0xC0000005`）。注意：`Could not load symbol HGSetupCustomVulkan`"
                "在**能正常进游戏的机器上也会出现**，它不是判据（2026-12-02 本机对照）。"
                "要让游戏能进：先把游戏目录那两份换回游戏自带版本（官方启动器的"
                "「校验 / 修复游戏文件」），再在设置页「备份游戏原版系统模块」采集基线；"
                "之后一键启动会按基线核对。"
            )
    except Exception:  # noqa: BLE001 —— 诊断包不能因为多一段判定就整包失败
        pass
    plugin = game / ports.observe.plugin_dir_name()
    if ports.files.is_dir(plugin):
        try:
            for entry in ports.files.entries(plugin):
                if not entry.get("is_dir"):
                    lines.append(f"plugin\\{entry['name']}: {int(entry['size']):,} B")
        except OSError:
            pass
    if len(lines) == 2:
        lines.append("（游戏目录里没有检测到第三方注入 proxy）")
    # ★ 2026-12-02：原版基线（我们到底有没有那两份**可信的**原版副本）
    try:
        lines.append("")
        lines.append("-- 游戏原版基线（game_original）--")
        lines.extend(ports.observe.game_original_summary_lines(config))
    except Exception as exc:  # noqa: BLE001 —— 诊断包不能因为多一段就整包失败
        lines.append(f"（基线摘要读取失败: {exc}）")
    return lines


def ngx_consumer_summary(ports: Ports, game_dir: Path | None) -> list[str]:
    """「NGX 消费者」是谁 —— 决定"面板的 NGX Hook 计数算不算数"（2026-10-01 加）。

    为什么必须有这一段：一份真实诊断包里 `ReShade.log` 报
    `Failed to find NVSDK_NGX_D3D12_EvaluateFeature_C`、面板 `NGX Hook 创建: 0`，
    看包的人（包括我）第一反应都是"DLSS5 没起来" —— 而它其实一直出帧，因为那台机器用
    **OptiScaler DLSS-NR（`WINHTTP.dll`）** 当神经消费者，NGX 调用被接管、不走 ReShade 的 hook。
    这段把"是不是这种共存方式"直接写在包的开头部分，避免同类误判再发生。
    """
    lines = ["", "-- NGX 消费者（判断面板「NGX Hook 创建: 0」算不算问题先看这里）--"]
    try:
        info = ports.observe.optiscaler_present(game_dir)
    except Exception as exc:  # noqa: BLE001
        lines.append(f"（检查失败: {exc}）")
        return lines
    if not info.get("present"):
        lines.append("未检测到第三方 NGX 接管 → DLSS5 走 ReShade 自己的 NGX hook 路线，"
                     "面板的「NGX Hook 创建」应当 > 0；若为 0 才需要按 NGX/运行库方向排查。")
        return lines
    files = "、".join(info.get("files") or [])
    lines.append(f"检测到 **OptiScaler**（{files}）在接管 NGX —— 这是一种正常共存方式：")
    lines.append("  · 面板「NGX Hook 创建」**必然是 0**、ReShade.log 会报 "
                 "`Failed to find NVSDK_NGX_D3D12_EvaluateFeature_C`，**均属正常**；")
    lines.append("  · 判断 DLSS5 是否生效请看：面板的「成功 NR 帧」是否增长，以及本包里 "
                 "`dlss5\\dlss5-feed.log` 是否出现 `feature ready` 与持续的帧统计。")
    return lines


def pe_deps_summary(ports: Ports, config: Any, game_path: Any) -> list[str]:
    """**注入 DLL 的依赖预检** —— 把"缺哪个 DLL"变成诊断包里能直接读到的结论。

    为什么要它（2026-10-05，用户明确要求「**自动取证做一下**」）：那份诊断包的机器上，
    游戏以 `0xC0000135 STATUS_DLL_NOT_FOUND` **极早期**退出（现象是"滴滴两声、
    任务栏只闪一下终末地图标、没有窗口"），而诊断包只能看出"它死得很早"——
    **看不出缺的是哪一个 DLL**。反馈者自称"电脑小白"，让他去装 Process Monitor、
    开 loader snaps 不现实。

    做法：把「我们要注入的 DLL + 游戏 exe + 游戏目录里已有的 proxy」的 **PE 静态导入表**
    逐个读出来，查每个依赖能否在「游戏目录 → System32 → SysWOW64」里解析到。

    ⚠️ **限制会一并写进 summary**（免得被当成"全量体检"）：只覆盖**静态导入表**；
    延迟加载与运行期 `LoadLibrary` 拉起的 DLL 不在其中 ⇒「没报缺」≠「运行期不缺」。
    """
    candidates: list[Path] = []
    game_dir = Path(game_path) if game_path else None
    if game_dir and ports.files.is_dir(game_dir):
        exe = game_dir / "Endfield.exe"
        if ports.files.is_file(exe):
            candidates.append(exe)
        for folder in (game_dir, game_dir / "plugin"):
            if not ports.files.is_dir(folder):
                continue
            candidates.extend(sorted(ports.files.glob_files(folder, "*.dll")))
    dlss5 = Path(config.dlss5_path)
    for name in ("d3d12.dll", "dxgi.dll", "d3d11.dll", "nvngx_dlss.dll", "nvngx_dlssnr.dll"):
        path = dlss5 / name
        if ports.files.is_file(path):
            candidates.append(path)
    if not candidates:
        return []
    try:
        result = ports.observe.check_pe_deps(candidates, game_dir=game_dir)
    except Exception as exc:  # noqa: BLE001 - 取证失败绝不能拖垮整个诊断包
        return ["", "-- 注入 DLL 依赖检查 --", f"（扫描失败: {exc}）"]
    return [""] + ports.observe.pe_report_lines(result, limit=20)


def injection_trace_summary(ports: Ports, config: Any) -> list[str]:
    """「注入现场时间线」段（2026-10-06 加）。

    崩溃 / 启动链在**五个时机**各记一张注入列表（一键启动最开始 / XXMI 拉起后 /
    终末地启动后 / 终末地关闭 / 崩溃后），写进 `runtime\\_state\\injection-trace.jsonl`。
    这一段把它渲染进 `summary.txt` —— 排查时第一眼看的就是 summary，jsonl 埋在
    `runtime-state/_state/` 下容易被漏掉（反馈者 1.0.15 的包里就是**有 jsonl、
    summary 里却没这一段**，属于接线遗漏，实测抓到后补上）。

    ⚠️ **读到几张就是几张**：崩得太快时「终末地关闭 / 崩溃」那两张赶不上自动包
    （退出后要等 6 秒收现场），这属正常，照实写明即可。
    """
    try:
        entries = ports.observe.read_injection_trace(config)
    except Exception as exc:  # noqa: BLE001 —— 取证不能反噬打包
        return ["-- 注入现场时间线 --", f"   读取失败: {exc}", ""]
    lines = ["-- 注入现场时间线（五个时机各一张；缺的那张多半是崩得太快没赶上）--"]
    if not entries:
        lines += ["   没有记录（runtime\\_state\\injection-trace.jsonl 不存在或为空）", ""]
        return lines
    for entry in entries:
        inj = entry.get("injection") or {}
        proc = entry.get("process") or {}
        note = f"  {entry.get('note')}" if entry.get("note") else ""
        lines.append(f"   [{entry.get('at')}] {entry.get('phase_label')}{note}")
        libs = inj.get("extra_libraries") or []
        lines.append(f"      注入库 {len(libs)} 条（enabled={inj.get('enabled')}，"
                     f"签名长度={inj.get('signature_len')}）")
        for lib in libs:
            lines.append(f"         {lib}")
        if proc:
            missing = proc.get("expect_missing") or []
            # 模块一个都枚举不到时不能判"缺 loader"（2026-12-13 现场就这样误报过）。
            verdict = ("模块读不到（权限 / 反作弊），不判注入" if proc.get("modules_unreadable")
                       else "该进进程的两条都在" if not missing
                       else f"**缺 {', '.join(missing)}**（注入报告成功、进程里却没有）")
            lines.append(f"      进程 pid={proc.get('pid')} 模块={proc.get('module_count')} "
                         f"第三方={proc.get('third_party_count')} → {verdict}")
        game_injections = entry.get("game_injections") or []
        if game_injections:
            lines.append(f"      游戏目录注入物：{', '.join(list(game_injections)[:10])}")
    lines.append("")
    return lines
