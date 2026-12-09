# SPDX-License-Identifier: AGPL-3.0-only
"""环境报告：游戏**之外**的现场 —— 事件日志 / 反作弊 / 安全软件 / 驱动 / 转储 / 版本 / 进程。

一次 PowerShell 调用把"游戏之外"的现场抓齐，返回 `(文本, 失败原因)`；
**失败也会返回一行说明**（"抓不到"本身是判据：比如"没有 WER 记录"能证明进程不是自己崩的，
而"采集失败"什么也证明不了）。

结果按 45 秒缓存 —— 一次崩溃会连着走"退出后取证"与"诊断包"两条路，
不能为此跑两遍 PowerShell（那是几十秒的等待）。

⚠️ 本模块只放**脚本与段落编排**；真正跑 PowerShell 的是 `shell` 端口。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from . import clocks, state
from .ports import Ports

def collect_environment_report(ports: Ports, config: Any,
                               game_dir: Path | None = None) -> tuple[str, str]:
    """抓一份环境报告；返回 `(文本, 失败原因)`。"""
    cached = state.cached_env_report()
    now = time.time()
    if cached is not None and now - cached[0] < state.ENV_REPORT_TTL:
        return cached[1], ""

    lines: list[str] = []
    notes: list[str] = []
    # ★★ **设备 / 显卡 / 驱动**（2026-10-07 补 —— 这条缺口让一条关键差异一直没露出来）：
    #    两个入口的 environment.txt 内容原本**不一样** —— 崩溃包那份带"设备与显卡"段，
    #    而**手动诊断包**这份**没有**。现场代价：反馈者用**手动导出**的包报"启动即退出"，
    #    我们手里就**没有他的显卡驱动版本**；而把各家的包对起来看，
    #    "驱动 596.49 崩 / 616.92 能进 / 573.01 崩"是一条很干净的剂量-反应链 ——
    #    这条线因为缺字段，一直没能被摆到台面上。
    #    ⚠️ 读注册表、毫秒级、无子进程，放在最前面不影响耗时的判断。
    try:
        # ⚠️ 设备摘要**自带** `-- 设备与显卡 … --` 标题行，这里不要再加一条，
        #    否则报告里会出现两个几乎一样的标题（实测踩到过）。
        lines.extend(line for line in ports.observe.device_summary_lines() if line)
    except Exception as exc:  # noqa: BLE001
        lines.append(f"（设备信息读取失败：{exc}）")

    # ── **机器侧稳定性**（2026-10-07 加）─────────────────────────────────────────
    # 为什么单开一段：本程序查"是不是外部把游戏干掉了"一直只看 Application 日志，
    # 而"这台机器自己稳不稳"（内核蓝屏 / 非正常关机 / WHEA / 谁发起的关机）
    # **一条都采不到**。实测证据：一份 283 项的包里，windows-events-*.log 的
    # Provider 只有 Windows Error Reporting 与 RestartManager 两类，System 侧 0 条 ——
    # 现有窗口只有"崩溃前 5 分钟"，30 天的回溯窗口根本不存在。
    # ⚠️ **只作背景判据，不下结论**：不改崩溃归因的任何优先级（蓝屏是整机事件，
    #    相关不等于因果）；采集失败如实写"没查到"，**绝不**渲染成"机器是稳的"。
    lines.append("")
    try:
        lines.extend(ports.observe.kernel_instability_lines())
        lines.append("")
    except Exception as exc:  # noqa: BLE001 —— 取证失败不能反噬报告本身
        lines.append("-- 机器侧稳定性（System 日志）--")
        lines.append(f"  （采集失败：{exc}）")
        lines.append("  ⚠️「没查到」**不等于**「机器是稳的」。")

    lines.append("-- Windows 事件（Application：错误/挂起/WER，近 60 分钟；含任何提到 Endfield 的事件）--")
    events, err = ports.shell.powershell(
        "Get-WinEvent -FilterHashtable @{LogName='Application';StartTime=(Get-Date).AddMinutes(-60)} "
        "-ErrorAction SilentlyContinue | "
        "Where-Object { $_.ProviderName -in @('Application Error','Application Hang','Windows Error Reporting') "
        "-or $_.Message -match 'Endfield' } | Select-Object -First 12 | "
        "Format-List TimeCreated,Id,ProviderName,LevelDisplayName,Message"
    )
    if err:
        notes.append(f"事件日志抓取失败：{err}")
        lines.append(f"（抓取失败：{err}）")
    elif not events:
        lines.append("（近 60 分钟内没有任何 Application Error / Hang / WER 事件。**⚠️ 这条判据"
                     "不完整**：① 被 TerminateProcess 结束不会留事件；② **CRT 的「Runtime Error!」"
                     "对话框会把进程卡在弹窗上 —— 既不写事件、也不退出**，所以「没有事件」≠「没出过事」。"
                     "要分清请看游戏进程退出码（0xC0000409 / 0x40000015 = CRT fail-fast / abort）"
                     "以及面板 addon 自己的日志（见 summary 的 addon 段））")
    else:
        lines.append(events)

    # ── "有 DLL 没加载起来"的**直接记录点**（2026-10-04 加）────────────────────
    # 为什么单开一段：反馈者报的 0xC0000135 STATUS_DLL_NOT_FOUND 直译就是"某个 DLL 没加载
    # 起来"，而这类失败**不一定**进 Application 日志 —— 它常只落在 SideBySide（WinSxS
    # 激活失败）与 AppModel-Runtime 里。原来只看 Application Error/Hang/WER，
    # 等于把这条线上唯一的直接证据漏掉了。
    lines.append("")
    lines.append("-- DLL 加载 / 映像相关性（**STATUS_DLL_NOT_FOUND 的经典记录点**）--")
    sxs, err = ports.shell.powershell(
        "Get-WinEvent -FilterHashtable @{LogName='Application';ProviderName='SideBySide';"
        "StartTime=(Get-Date).AddDays(-2)} -ErrorAction SilentlyContinue | "
        "Select-Object -First 10 | Format-List TimeCreated,Id,LevelDisplayName,Message"
    )
    if err:
        lines.append(f"SideBySide：（抓取失败：{err}）")
    else:
        lines.append("SideBySide：" + (sxs.strip() or "（近 2 天没有事件）"))
    appmodel, err2 = ports.shell.powershell(
        "Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-AppModel-Runtime/Admin';"
        "StartTime=(Get-Date).AddDays(-2)} -ErrorAction SilentlyContinue | "
        "Select-Object -First 10 | Format-List TimeCreated,Id,LevelDisplayName,Message"
    )
    if not err2:
        lines.append("AppModel-Runtime/Admin：")
        lines.append(appmodel.strip() or "（近 2 天没有事件）")

    # ── 近 60 分钟 Application 里的**全部**错误（不限那几个 Provider）────────────
    # 原来是白名单式筛选（Application Error / Hang / WER + 提到 Endfield），
    # 于是"游戏自己注册的事件源报的错"永远看不到。用户要的是"尽量多塞、别老是判据不够"。
    lines.append("")
    lines.append("-- 近 60 分钟 Application 日志里的全部错误/严重（不限 Provider）--")
    all_errors, err3 = ports.shell.powershell(
        "Get-WinEvent -FilterHashtable @{LogName='Application';Level=@(1,2);"
        "StartTime=(Get-Date).AddMinutes(-60)} -ErrorAction SilentlyContinue | "
        "Select-Object -First 20 | "
        "Format-List TimeCreated,Id,ProviderName,LevelDisplayName,Message"
    )
    if err3:
        lines.append(f"（抓取失败：{err3}）")
    else:
        lines.append(all_errors.strip() or "（近 60 分钟一条错误都没有）")

    lines.append("")
    lines.append("-- 反作弊 / 安全相关服务（判断「是不是被反作弊结束」看这里）--")
    # ⚠️ 2026-10-04 扩正则：PassGuard 是 EisPassGuardXInputService（反馈者机器上 Running、
    # 本机没有）—— 它靠 SGuard 这条**误打误撞**匹配进来的（PassGuard 里含 sGuard），
    # 说明原来的正则既漏（Eis / Defender / 国产杀毒全不在）又歪（靠子串撞进来）。
    # 这里按"反作弊 + 安全软件"两类补齐，并**保留 XInput**：那个服务名带 XInput，
    # 而反馈者的 Player.log 恰好断在 Using XInput 之后，需要它出现在同一份报告里。
    services, err = ports.shell.powershell(
        "Get-Service -ErrorAction SilentlyContinue | "
        "Where-Object { $_.Name -match 'AntiCheat|ACE|SGuard|PassGuard|XInput|TenSafe|Hypergryph|Gryphline|BEDaisy|EasyAntiCheat|WinDefend|WdNisSvc|Sense|MBAMService|Avast|Avira|ekrn|Kaspersky|ESET|Huorong|火绒|QQPCMgr|Kingsoft|ZhuDongFangYu|360' } | "
        "Format-Table -AutoSize Name,DisplayName,Status,StartType"
    )
    if err:
        notes.append(f"服务查询失败：{err}")
        lines.append(f"（抓取失败：{err}）")
    else:
        lines.append(services or "（没有匹配到反作弊/官方服务）")

    # ── 安全软件与它的"吃文件"记录（2026-10-04 加）─────────────────────────────
    # 为什么：反馈者报的退出码是 0xC0000135 STATUS_DLL_NOT_FOUND —— "某个 DLL 加载失败"。
    # 而杀毒隔离文件是这个项目已知的问题类，排查"缺哪个 DLL"必须先看一眼安全软件最近干了什么。
    lines.append("")
    lines.append("-- 已注册的安全软件（判断「这台机器上谁在拦文件」）--")
    av, err = ports.shell.powershell(
        "Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct "
        "-ErrorAction SilentlyContinue | "
        "Select-Object displayName,productState,pathToSignedProductExe | Format-List"
    )
    if err:
        notes.append(f"杀毒产品查询失败：{err}")
        lines.append(f"（抓取失败：{err}）")
    else:
        lines.append(av.strip() or
                     "（SecurityCenter2 里没有注册任何杀毒产品 —— 要么真没装，"
                     "要么系统把这块裁剪掉了；本机就是这种空结果）")
    excludes, err = ports.shell.powershell(
        "(Get-MpPreference -ErrorAction SilentlyContinue).ExclusionPath -join ', '"
    )
    if not err:
        lines.append("Defender 排除项：" + (excludes.strip() or "（无 —— 游戏/运行目录都没加白名单）"))

    lines.append("")
    lines.append("-- 安全软件的检测/隔离记录（近 7 天；**怀疑文件被吃掉时先看这里**）--")
    defender, err = ports.shell.powershell(
        "Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Windows Defender/Operational';"
        "StartTime=(Get-Date).AddDays(-7)} -ErrorAction SilentlyContinue | "
        "Where-Object { $_.Id -in 1006,1007,1008,1009,1010,1011,1012,1013,1015,1116,1117,1118,1119 } | "
        "Select-Object -First 15 | Format-List TimeCreated,Id,Message"
    )
    if err:
        notes.append(f"Defender 事件抓取失败：{err}")
        lines.append(f"（抓取失败：{err}）")
    else:
        lines.append(defender.strip() or
                     "（近 7 天没有 Defender 的检测/处置事件 —— 至少 Defender 没动过手）")
    # **最直接的一条**：Defender 到底动过哪些文件（Resources 里就是被隔离/删除的路径）。
    # 原来只能靠翻事件日志的 Message 去猜，而这条直接给出路径 ——
    # "某个 DLL 加载失败"的答案常常就在这份清单里。
    threats, err = ports.shell.powershell(
        "Get-MpThreatDetection -ErrorAction SilentlyContinue | "
        "Sort-Object InitialDetectionTime -Descending | Select-Object -First 10 | "
        "Format-List InitialDetectionTime,ThreatID,ActionSuccess,Resources"
    )
    if err:
        lines.append(f"（Defender 威胁清单抓取失败：{err}）")
    else:
        lines.append("Defender 处理过的文件（Recent detections）：")
        lines.append(threats.strip() or
                     "（没有 —— Defender 没隔离/删过任何文件；注意这一项需要管理员权限）")

    lines.append("")
    lines.append("-- 崩溃转储（%LOCALAPPDATA%\\CrashDumps，只列清单不收本体）--")
    dumps = ports.files.crash_dump_candidates()
    if not dumps:
        lines.append("（目录不存在或没有 .dmp —— 没有本地转储）")
    for path, size, mtime in dumps:
        lines.append(f"{clocks.iso(mtime)}  {size:>14,} B  {path.name}")

    lines.append("")
    lines.append("-- 游戏与启动器文件版本 --")
    targets = []
    if game_dir is not None:
        targets.append(Path(game_dir) / "Endfield.exe")
    exe = getattr(config, "game_exe_path", None)
    if exe:
        targets.append(Path(exe))
    seen: set[str] = set()
    for target in targets:
        key = str(target).lower()
        if key in seen or not ports.files.is_file(target):
            continue
        seen.add(key)
        info, err = ports.shell.powershell(
            f"(Get-Item -LiteralPath '{str(target).replace("'", "''")}').VersionInfo | "
            "Format-List FileVersion,ProductVersion,FileDescription,CompanyName"
        )
        lines.append(f"{target}")
        lines.append(info if not err else f"（读取失败：{err}）")

    # ── 关键运行时模块的**存在性**（2026-10-04 加）─────────────────────────────
    # 0xC0000135 直译就是"某个 DLL 没加载起来"。而我们的 loader proxy 是**转发到
    # System32** 的（字符串表里写死 C:\Windows\System32\d3dcompiler_47.D3DCompile
    # 这种"路径.导出名"），所以 **System32 里那几个文件在不在**直接决定 proxy 能不能把
    # 调用转出去。以前整份包里没有这份清单 —— 真出这种事时，连"文件是不是被杀毒吃掉"
    # 都答不上来（本机对照：vulkan-1.dll 1,730,096 B / d3dcompiler_47.dll 4,669,440 B）。
    lines.append("")
    lines.append("-- 关键运行时模块（System32：proxy 的转发目标 + VC 运行库）--")
    modules, err = ports.shell.powershell(
        "$names = @('vulkan-1.dll','d3dcompiler_47.dll','nvngx_dlss.dll','nvngx_dlssg.dll',"
        "'nvngx_dlssd.dll','dxgi.dll','d3d11.dll','d3d12.dll','msvcp140.dll','vcruntime140.dll',"
        "'vcruntime140_1.dll','nvapi64.dll');"
        "foreach ($n in $names) { $p = Join-Path $env:SystemRoot ('System32\\' + $n);"
        " if (Test-Path -LiteralPath $p) { $i = Get-Item -LiteralPath $p;"
        " '{0,-22} {1,12:N0} B  {2:yyyy-MM-dd HH:mm}  v{3}' -f $n, $i.Length, $i.LastWriteTime, $i.VersionInfo.FileVersion }"
        " else { '{0,-22} **缺失**' -f $n } }"
    )
    lines.append(modules if not err else f"（抓取失败：{err}）")

    lines.append("")
    lines.append("-- 相关进程（注入框架 / 插件 / 启动器，判断谁在同时跑）--")
    # ⚠️ 2026-10-04 扩正则：原来的清单只看我们自己的组件与注入框架，于是**覆盖层 /
    # 加速 / 远程桌面**这类"会改渲染与输入行为"的常驻软件一律看不见。反馈者机器上就
    # 有 Todesk Virtual Display Adapter（虚拟显示器），而它的 Player.log 恰好断在
    # Using XInput 之后 —— 这类软件必须出现在同一份报告里才可能被关联上。
    procs, err = ports.shell.powershell(
        "Get-Process -ErrorAction SilentlyContinue | "
        "Where-Object { $_.ProcessName -match 'XXMI|loader|migoto|d3dx|Endfield|SecondaryMotion|Poser|webview|EndfieldModController|OptiScaler|Lossless|SpecialK|RTSS|RivaTuner|Afterburner|Nahimic|Todesk|Sunlogin|AnyDesk|TeamViewer|Fraps|Bandicam|obs' } | "
        "Select-Object Id,ProcessName,@{n='StartTime';e={try{$_.StartTime}catch{''}}} | Format-Table -AutoSize"
    )
    lines.append(procs if not err else f"（抓取失败：{err}）")

    # ── 系统级注入点（2026-10-04 加）─────────────────────────────────────────────
    # 为什么："游戏进程里多了一个不认识的东西"是闪退的常见成因，而它**不一定**来自游戏
    # 目录 —— AppInit_DLLs（全局注入）与 IFEO（映像劫持 / 调试器、VerifierDlls）
    # 都能在游戏启动瞬间把 DLL 塞进去。两处都很短，值得常备在包里。
    lines.append("")
    lines.append("-- 系统级注入点（全局注入 / 映像劫持）--")
    injections, err = ports.shell.powershell(
        "$k = 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Windows';"
        "$v = Get-ItemProperty -Path $k -ErrorAction SilentlyContinue;"
        "'AppInit_DLLs     = ' + [string]$v.AppInit_DLLs;"
        "'LoadAppInit_DLLs = ' + [string]$v.LoadAppInit_DLLs;"
        "$ifeo = 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Image File Execution Options';"
        "Get-ChildItem $ifeo -ErrorAction SilentlyContinue | ForEach-Object {"
        " $p = Get-ItemProperty -Path $_.PSPath -ErrorAction SilentlyContinue;"
        " foreach ($n in @('Debugger','AppInit_DLLs','VerifierDlls')) {"
        "  if ($p.$n) { '{0} -> {1} = {2}' -f $_.PSChildName, $n, $p.$n } } }"
    )
    lines.append(injections.strip() if not err else f"（抓取失败：{err}）")

    text = "\n".join(lines) + "\n"
    reason = "；".join(notes)
    if not reason:
        state.store_env_report(now, text)
    return text, reason
