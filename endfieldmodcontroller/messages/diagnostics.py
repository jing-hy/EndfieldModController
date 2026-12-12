# SPDX-License-Identifier: AGPL-3.0-only
"""文案片段：诊断包 / 崩溃判定与取证 / 自检。

键是 `域.语义`（点分小写）；`{名字}` 是 `msg()` 的占位符。加条目时写一句注释说明用在哪。
"""
from __future__ import annotations

MESSAGES: dict[str, str] = {
    # ── crash：面板 addon / ReShade.log 的退出形态判据（crash/addon_log.py）
    "crash.addon_log.exit": "自己退出（面板 addon 收到了 `DllMain detach` ⇒ 走到了正常卸载）",
    "crash.addon_log.unknown": "判不出（没找到面板 addon 的日志）",
    "crash.addon_log.killed": "被强杀 / 中途消失（面板 addon **没有** `DllMain detach` ⇒ 不是正常退出）",
    "crash.reshade_log.absent": "没有 ReShade 日志（没进过游戏？）",
    "crash.reshade_log.unreadable": "读不到 ReShade 日志：{error}",
    "crash.reshade_log.size_lines": "{size:,} B / 本次运行 {lines} 行",
    "crash.reshade_log.trailing": "；最后一行：`{tail}`",
    "crash.reshade_log.no_registered": "；**没有一条 `Registered add-on`** ⇒ 要么崩在 addon 加载之前，要么崩溃时日志缓冲还没落盘（这两者要靠转储区分）",
    "crash.reshade_log.registered": "；已注册 {count} 个 add-on（崩在 addon 加载之后）",
    "crash.reshade_log.too_short": "；日志极短（疑似启动早期就中断）",

    # ── crash：卡在 CRT `Runtime Error!` 弹窗上（crash/crt_dialog.py）
    "crash.crt_dialog.stuck": "**卡在 CRT 弹窗上**：窗口「{title}」（PID {pid}，类 {klass}）—— 这是 `abort()` / 未捕获 C++ 异常弹的模态框。**进程还活着**，事件日志与 WER 都不会有记录，所以别按「闪退」去找；先关掉这个弹窗。",

    # ── crash：NR 引擎 × 驱动矩阵 / provider 冲突 / evaluate 崩溃 / 开关抖动（crash/nr.py）
    "crash.nr.engine_driver_mismatch": "**NR 引擎 {engine_major}.{engine_minor} × 驱动 {driver_major}.{driver_minor} 是已知会崩的组合**—— DLSS5-Feeder 官方矩阵里该组合为 **0/300**，失败形态是 evaluate 崩在 `nvngx_dlssnr.dll`（issue #54）。请把随包的 NR 引擎换成 **7.0.0-rc8 或更新**（v6.1+ 起在 617.14 上是 300/300）",
    "crash.nr.provider_conflict": "**两个 NR provider 同时在场**：{rivals} 与 {reno}（{detail}）—— 二者互相顶替，**同装时两个都不工作**（Feeder 的原话：neural rendering will come from RenoDX or from nothing）⇒ NR 会停在「未匹配NR功能 / 成功NR帧 0」，evaluate 还可能直接崩在 `nvngx_dlssnr.dll` 里。处理：**二选一**（只留一个），然后完全重启游戏。",
    "crash.nr.evaluate_crash_head": "**NR 的 evaluate 崩了**（DLSS5-Feeder 在进程内捕获，带故障模块）",
    "crash.nr.evaluate_address": "读地址 `0x{address}`",
    "crash.nr.evaluate_stack": "故障栈（内→外）`{stack}`",
    "crash.nr.evaluate_crash_tail": "⇒ 这是 NR 运行库里的崩溃，不是游戏自身逻辑",
    "crash.nr.toggle_flap": "**NR 被打开后 {seconds:.1f} 秒又被关掉**（`NR toggled ON via …` 紧跟 `NR toggled OFF via …`）—— 用户感受就是「打不开」。看当时是不是有自动按键/重复触发（旧版的`auto_enable_nr_after_camera_hook` 会替用户按一次 NR 键）",

    # ── crash：Streamline / NGX server manifest 损坏（crash/streamline.py）
    "crash.streamline.broken.empty": "空文件",
    "crash.streamline.broken.nul": "含 NUL 字节（不是文本清单）",
    "crash.streamline.broken.json": "JSON 解析失败（{kind}）",
    "crash.streamline.broken.unprintable": "大量不可打印字节（不是文本清单）",
    "crash.streamline.manifest_unreadable": "**Streamline 的 server manifest 读不懂**（`Player.log` 里 {hits} 条 `parseServerManifest Unexpected line in manifest file`）—— 这类失败表现为**内存暴涨 + 启动后很快自己退出**，没有 WER、也不像崩溃",

    # ── crash：崩溃后的下一步建议（usecases/crash/advice.py）
    "crash.advice.gpu_driver_title": "这次崩溃在显卡驱动的 Vulkan 初始化，不是注入或组件的问题",
    "crash.advice.gpu_driver_message": "{hint}\n\n游戏是 `-force-d3d11` 起来的（走 EFMI 必定 DX11），**正常不该出现 Vulkan 初始化**，所以这不是缺 DLL、也不是组件配套坏了 —— 清空依赖、重装管理器都不会修好它。\n\n可以按这个顺序试：\n① 关掉 NVIDIA App 里的「游戏内叠加层 / 游戏滤镜」（它会挂 present hook 并尝试 Vulkan）；\n② 更新或回滚一版显卡驱动；\n③ 用官方启动器「校验 / 修复游戏文件」，把游戏目录里被换过的系统模块（通常是 `d3dcompiler_47.dll`）恢复成游戏自带版本。",
    "crash.advice.rebuild_title": "建议：清空依赖并重新下载",
    "crash.advice.rebuild_message": "这次是崩在 **{modules}**（图形 / 注入链那一层），不是游戏自己的逻辑。\n\n这种情况最常见的原因是组件配套坏了、或者注入链被别的工具改过一遍。建议**清空依赖并重新下载**之后重试：它会重装整套组件、重新展开随包资产，**你的 Mod 库、Mod 备份与路径设置都会保留**。",

    # ── crash：退出归因（usecases/crash/classify.py）
    "crash.classify.gpu_compiler_title": "这次崩溃发生在显卡着色器编译器（nvgpucomp64），不是 Mod 冲突",
    "crash.classify.gpu_compiler_detail": "DLSS5 插件记录的崩溃：{line}",
    "crash.classify.gpu_compiler_conflicts": "（另外自检还检出过 {count} 组资源相交，但那只是静态推测）",
    "crash.classify.mod_conflict_title": "这次崩溃很可能由 Mod 资源冲突引起",
    "crash.classify.crash_title": "检测到终末地异常退出",
    "crash.classify.exit_title": "终末地已退出（未检测到崩溃）",

    # ── crash：一键启动前的风险检查（usecases/crash/risks.py）
    "crash.risks.no_staging": "当前没有生效的 Mod（staging 为空），跳过冲突检查",

    # ── diag：退出码 → 人话（usecases/diag/exit_codes.py）
    "diag.exit_code.no_code": "（拿不到退出码 —— 进程句柄没打开，或进程已被 TerminateProcess 结束）",
    "diag.exit_code.not_int": "（退出码不是整数：{code!r}）",
    "diag.exit_code.ok": "0x00000000 正常退出",
    "diag.exit_code.plain": "{text} 普通非零退出码，含义由程序自己决定",
    "diag.exit_code.unknown": "{text} 不是已知的 NTSTATUS —— 需要对照该程序自己的文档",

    # ── diag：图形栈事实（usecases/diag/graphics.py）
    "diag.graphics.missing": "不在",
    "diag.graphics.unreadable": "读取失败: {error}",

    # ── diag：进程监视里「拿不到退出码」的说明（usecases/diag/monitor.py）
    "diag.monitor.exit_code_missing_note": "句柄不可用或进程仍在退出中，只能按「进程名消失」判定 —— 退出码缺失",

    # ── diag：打开路径的放行判定（usecases/diag/reveal.py）
    "diag.reveal.resolve_failed": "路径无法解析: {error}",
    "diag.reveal.not_found": "路径不存在: {target}",
    "diag.reveal.outside_allowed": "拒绝打开程序目录之外的路径: {target}",
    "diag.reveal.open_failed": "打开失败: {error}",

    # ── selfcheck：VC++ 运行库在位情况（usecases/selfcheck/runtime_libs.py）
    "selfcheck.vc_runtime.summary_missing": "缺少 {missing}；现有：{detail}",
}
