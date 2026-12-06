# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃取证用到的常量与正则：阈值、文件位置、标记集合。写在**一处**，别的模块只引用。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import re

from pathlib import Path


GAME_PROCESS = "Endfield.exe"


_THIRD_PARTY_HINT = re.compile(
    r"(zmdmod|EFMI|sbm\.dll|plugin\\|d3dcompiler_47|vulkan-1|reshade|renodx|nvngx|sl\.|EndfieldBase)",
    re.I,
)




# ---------------------------------------------------------------------------
# 崩溃归因：Mod 冲突 vs 其它（用户要求弹窗要区分）
# ---------------------------------------------------------------------------
_CRASH_RECORD_RE = re.compile(r"###\s*CRASH RECORDED\s*###\s*(?P<rest>.+?)\s*$", re.I | re.M)


# DLSS5 的 NR 风格档里被作者标记"启动就崩"的那个值（预发布字段 DLSSNR.Style 选「模型 C」）。
# 现在**只用于记录**（崩溃记忆里会带上"当时 NRStyle 是多少"），**不再用于任何归因或改动** ——
# 2026-10-02 定案：它既不是本项目的崩因（真正原因是 RabbitFX 进了 staging），
# "NRStyle=2 引起这次崩溃"那条因果归因已按用户要求**整段删除**。
_NRSTYLE_BAD_VALUE = "2"




# ---------------------------------------------------------------------------
# 崩溃取证：把"怎么崩的 / 崩在哪一层"解析成能读的结论（2026-10-06 加）
# ---------------------------------------------------------------------------
# 用户原话：「**你加判据，多加一点**」。起因是那份反馈包（勾选 DLSS5 神经渲染就闪退）：
# 手里明明有 WER 的"异常代码 + 异常数据"和一份**戛然而止**的 ReShade 日志，要回答的问题却
# 全靠人肉翻 —— ① 是不是空指针？② 自己退还是被强杀？③ 崩在 addon 加载之前还是之后？
# ④ 故障模块到底有没有被定位到？这些数据现场都有，这里一次解析成结论。
#
# ⚠️ 本段**只如实陈述证据，不做任何因果归因** —— 尤其不碰 `NRStyle`
#    （2026-10-02 已定案它不是本项目的崩因，见上面 `_NRSTYLE_BAD_VALUE` 的说明）。
# 面板 addon 日志的文件名（与 `diagnostics.ADDON_LOG_NAME` 同一个值）
_ADDON_LOG_NAME = "modecontroller.addon.log"


_EXCEPTION_NAMES = {
    "c0000005": "访问违例（ACCESS_VIOLATION）—— 读写了非法地址",
    "c0000409": "栈保护 / CRT fail-fast（STATUS_STACK_BUFFER_OVERRUN）",
    "c000001d": "非法指令（ILLEGAL_INSTRUCTION）",
    "c00000fd": "栈溢出（STACK_OVERFLOW）",
    "c0000374": "堆损坏（HEAP_CORRUPTION）",
    "c0000135": "找不到依赖 DLL（STATUS_DLL_NOT_FOUND）",
    "80000003": "断点（BREAKPOINT）",
}


_WER_PAIR_RE = re.compile(r"^(?:Dynamic)?Sig\[(\d+)\]\.(Name|Value)=(.*)$")




# Windows 标准对话框的窗口类名（`#32770` = Dialog）
_DIALOG_CLASS = "#32770"


_CRT_DIALOG_HINTS = ("microsoft visual c++ runtime library", "runtime error")




# 已知的"**替代 NR provider**"addon：与 `renodx-dlss5*.addon64` 抢同一个 provider 位。
# 来源 = DLSS5-Feeder 自己的警告（2026-10-06 反馈包实测原文）：
#   "Deep Fried Chicken 1.4.8-alpha and renodx-dlss5.addon64 are BOTH next to this add-on.
#    Chicken replaces the RenoDX neural provider and stays inert for the whole process while
#    both are loaded, so neural rendering will come from RenoDX or from nothing."
_RIVAL_NR_PROVIDERS = {
    "deep-fried-chicken.addon64":
        "Deep Fried Chicken（自带 neural provider，与 RenoDX 抢同一个位置）",
}




# NR 引擎 × 驱动的**已知坏组合**（DLSS5-Feeder 官方矩阵 / issue #54，2026-10-06）。
# 官方矩阵：renodx-dlss5 v4.70 在 616.56 上 300/300，但 616.64 与 617.14 上 **0/300**；
# v6.1.0 / v7.0.0-rc8 / v8.0.1 在 617.14 上 300/300。
_NR_ENGINE_BAD_MAX = (4, 70)


_NR_DRIVER_BAD_MIN = (616, 64)




# ── Streamline / NGX 的 server manifest 损坏（2026-10-06）───────────────────────
# 现场：游戏启动后 15 毫秒连打 10 条
#   `[streamline][error] ota.cpp:329 [parseServerManifest] Unexpected line in manifest file: <乱码>`
# 随后内存从 627 MB 涨到 1694 MB、进程自己退出（无 WER、ReShade 卸载都没走完）。
# 包内 `%LOCALAPPDATA%\NVIDIA\NGX\models\config\versions\2\files\nvngx_server_config.txt`
# **是 0 字节** —— 与报错的 `parseServerManifest` 直接对应。
_STREAMLINE_MANIFEST_MARKERS = (
    "parseServerManifest",
    "Unexpected line in manifest file",
    "[streamline][error]",
)




# ---------------------------------------------------------------------------
# 崩溃记忆：记住"哪套 Mod 组合崩过"，供一键启动前预警（用户 2026-09-30 要求）
# ---------------------------------------------------------------------------
CRASH_MEMORY_NAME = Path("_state") / "crash_memory.json"


CRASH_MEMORY_LIMIT = 20


_CONTROLLER_DIRS = frozenset({
    "MC_Controller", "MC_Probe.ini", "DISABLED",
    "EndfieldModControllerManaged", "ModeControllerManaged",
    # EndfieldJiggle（触摸形变 Mod，2026-10-13 接入）：它是控制器自己铺的 EFMI Mod。
    # 不排掉它 ⇒ 崩一次就会被写进"崩溃组合记忆"，之后每次启动前都拿它参与比对。
    "EndfieldJiggleEFMI",
})




# 「这套组合这次**真的跑通了**」的判据（用户 2026-10-02 要求：成功启动没崩就从崩溃记忆里移出）。
#
# 两条任一满足即可，**共同前提都是"没有崩溃转储"**（`is_crash` 为假）：
#   ① `normal_exit`：Player.log 里有卸载统计 = 走了正常退出流程；
#   ② **存活 ≥ 120 秒**：很多人玩完直接 Alt+F4，Player.log 不会留下卸载统计，
#      但"跑满两分钟还没崩"已足够说明这套组合没问题 —— 实测里那些"必崩"的组合
#      （删了 `endif` 的 RabbitFX / 湿润效果修复、庄方宜旗袍）都是启动后几十秒内就崩。
# ⚠️ 不能拿"没检测到崩溃"直接当成功：「无卸载统计、无 uploadCrash」那档也可能是一次静默闪退。
COMBO_SUCCESS_ALIVE_SECONDS = 120




# ── 「连续启动失败」计数 → 界面弹「强力修复」（2026-10-05 用户要求）──────────────
# 用户原话：「**如果连续启动三次失败，加个弹窗，做个强力修复功能，一键还原终末地，
#            然后清空依赖并重新下载**，注意：**还原终末地需要把其他第三方的也还原掉**」。
#
# 判据刻意与 `combo_succeeded` **共用同一套**（`record_launch_result` 直接调它）：
# **崩了**、或**没活过 120 秒且没有正常退出卸载统计**（静默闪退）都算一次失败 ——
# 这样"启动即退"和"真崩溃"能累加到同一个计数里。这一条很关键：2026-10-05 那位反馈者
# 就是典型的"静默闪退"（每次活 20 秒、一条 WER 都没有），只数崩溃的话他永远等不到弹窗。
LAUNCH_FAILURE_NAME = Path("_state") / "launch_failures.json"


STRONG_REPAIR_THRESHOLD = 3


_LAUNCH_FAILURE_HISTORY = 10




# 「这套组合已经**成功跑通过**」的台账（用户 2026-10-02 的两条要求，一体两面）：
#   ① 「**如果某一组之前报崩溃的，后面终末地成功启动没崩就从记忆里移出**」
#      → 清 `crash_memory.json` 里匹配的条目（见 `forget_crashes_for_combo`）；
#   ② 「**报了独享标识可能冲突的，只要能进，都记忆不再报**」
#      → 靠这个台账：**整套组合一起跑通过 ⇒ 这套里任何"独享标识相交"的静态推测都不再报到界面上**
#        （静态推测本来就只是"可能冲突"；用户实测能进，就等于把那一条否掉了）。
PROVEN_COMBOS_NAME = Path("_state") / "proven_combos.json"


PROVEN_COMBOS_LIMIT = 50




# ---------------------------------------------------------------------------
# 崩溃后的**下一步建议**（只给建议，绝不擅自改用户的功能开关）
# ---------------------------------------------------------------------------
# 用户 2026-10-05 定调（先说"我需要能自动处理，不像就直接不加载"，随即纠正为）：
# 「**崩溃不要卸掉功能，应该弹窗建议清空依赖并重新下载重试**」。
# ⇒ 崩溃之后我们**不动任何插件开关**，只做两件事：
#   ① 把"这次崩在哪一层"用实测证据说清楚（WER 故障模块 / DLSS5 插件自己的 CRASH RECORDED）；
#   ② 判据指向"图形/注入链"时，在弹窗里给出**「清空依赖并重新下载」**这个现成动作
#      （`api.reset_dependencies_and_redownload`，设置页那个红按钮同一条路），由用户点。
# 为什么不自动关插件：那是**卸功能** —— 用户少了一样他本来要用的东西，而且多半治不到根因
# （组件配套坏了的时候，关掉插件游戏照样起不来，只是白白少了个功能）。
GRAPHICS_FAULT_MODULES = frozenset({
    "dxgi.dll", "d3d11.dll", "d3d12.dll", "d3d12core.dll", "d3dcompiler_47.dll",
    "vulkan-1.dll", "nvngx.dll", "nvngx_dlss.dll", "nvngx_dlssnr.dll",
    "nvngx_dlssd.dll", "nvngx_dlssg.dll", "nvngx_deepdvc.dll", "nvapi64.dll",
    "sl.interposer.dll", "sl.common.dll", "nvgpucomp64.dll",
})




_GPU_DRIVER_VULKAN_MARKERS = ("nvoglv64", "NVP_Init_Vulkan", "vkResetEvent")




_GAME_ERR_RE = re.compile(r"^\s*\[(Error|Exception|Warning)\]\s*(.*)$", re.I)




# ---------------------------------------------------------------------------
# 崩溃包：把终末地自己的日志也拉进来，整包打成 zip
# ---------------------------------------------------------------------------
BUNDLE_DIR_NAME = "bundles"
