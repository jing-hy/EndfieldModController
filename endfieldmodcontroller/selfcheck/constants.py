# SPDX-License-Identifier: AGPL-3.0-only
"""自检用到的**纯数据**：文件清单、段名、技术名、忽略名单、内置底稿。

为什么单独一个模块（与 `net/constants.py` 同一判据）：这些是**第三方布局与官方文案**
的既成事实（ReShade 的段名、DLSS5 要哪些 addon、微软下载地址…），既不是"怎么动手"，
也不是"这次要不要做"。把它们放在纯数据模块里，用例层可以只 import 这一份，
不必为此认识任何具有 IO 能力的模块。

⚠️ 改这里的任何常量 = 改变对第三方的假设，**先看它旁边那条证据注释**。
"""
from __future__ import annotations

import re

# DLSS5 目录里必须具备的最小文件集（缺一不可，否则三件套跑不起来）
DLSS5_REQUIRED_FILES = (
    "d3d12.dll",
    "dlss5-feed.addon64",
    "renodx-endfield-enhancer.addon64",
    "trans-zh.addon64",
)
DLSS5_PLUGIN_GLOBS = ("renodx-dlss5*.addon64",)
# 游戏目录里必须有的 DLSS 运行库（从内置副本补齐）
GAME_LIBS = ("nvngx_dlss.dll", "nvngx_dlssnr.dll")
# 其中游戏原版**并不存在**、属于 DLSS5 专属的文件：只在 deploy_new_nvngx=True 时部署
GAME_LIBS_OPTIONAL = ("nvngx_dlssnr.dll",)
ENHANCER_SECTION = "[endfield-enhancer]"

# ── 语言：第一人称插件与 ReShade 面板都配成中文 ──────────────────────────────
# 用户 2026-10-01：「我进去之后发现第一人称 mod 有个开关，跳（勾）了之后才能把
# 语言变成中文，你看一下配置在哪里，我要初始化的时候就配置成中文」。
#
# 取证（2026-10-01，直接读 `renodx-endfield-enhancer.addon64` 的字符串表）：
#   * 开关的 ini 键就是 `[endfield-enhancer] Language` —— 菜单里的搜索索引串是
#     `EndfieldEnhancerMenu / ##search / Pages / Language / EN / ZH`，即它的选项
#     只有两个：EN / ZH；
#   * 缺中文字体时它自己的报错原文是
#     "Chinese font missing: in ReShade Settings, select Chinese as the overlay
#      language or choose a Chinese-capable Global font (for example
#      Windows/Fonts/msyh.ttc)" → 说明**ReShade 面板语言也要设成中文**；
#   * 它内嵌的 ReShade 语言表是 `en` = English、`zh-CN` = 简体中文 (Simplified
#     Chinese)，所以 `[OVERLAY] Language` 要写 `zh-CN`。
#
# 数值映射（2026-09-29 由**用户手动切换后的文件**定案）：**`1` = 中文（ZH），`2` = 英文（EN）**。
# 决定性证据（唯一一种真正携带用户意图的证据）：用户手动在面板里把语言切到中文后，
# addon 把配置写进 `D:\zmdmod\modtest\runtime\dlss5\ReShade.ini`（18:57:22，清空重建后的
# 环境），里面 `[endfield-enhancer] Language=1`。闭环验证：初始化曾写 2 → 用户看到英文
# （「第一人称mod还是英语」）→ 他手动切中文 → 写回 1。
# ⚠️ 这个值我反复错过两次，教训写在记忆里：① **出厂默认值 = 1 并不能说明它代表哪个选项**
#    （addon 首次运行写出的全是出厂值，其中 Language=1 恰好就是中文）；
#    ② 一度拿"用户实机那份 ini 里是 1"当依据 —— 但那份里 Language 从未被他改过，无效；
#    ③ 只有"**用户亲手改过的那个键**"（对照出厂快照能看出变更）才能定值。
FIRSTPERSON_LANGUAGE_ZH = "1"
FIRSTPERSON_LANGUAGE_EN = "2"

# 重建 ini 时给 `[endfield-enhancer]` 的**可用默认段**。
# ⚠️ 只写 `Language` 是错的（2026-09-29 踩过）：其余键会由 addon 按它自己的默认补成 0 ——
# 其中 `ShortcutFirstPerson=0` 意味着**根本没有切换第一人称的快捷键**，用户按什么键都没
# 反应，表现就是「第一人称没效果」；`CameraEFMICompatibility=0` 还会让它与 EFMI 服装 Mod
# 共存不了。这里按**主环境（已验证可用）**的取值给一套能直接用的默认，符合用户
# "零配置启动即用"的准则。
FIRSTPERSON_DEFAULT_SECTION = (
    "[endfield-enhancer]\n"
    "CameraEFMICompatibility=1\n"            # 与 EFMI 服装 Mod 共存所必需
    # ⚠️ **默认开着**（2026-10-05 改；用户实测要求：「**相机 hook 好像要等我开第一人称才创建**，
    #    你试一下**一开始就开上**」）：
    #    它是 `0`（出厂默认"不常开、用快捷键切换"）时，enhancer **不会去装相机 hook** ⇒
    #    日志里永远不会出现 `Camera controls installed.` ⇒ `nr_autostart` 只能一直等 ⇒
    #    用户看到的现象正是「**又测了一次，就是没自动开 nr**」（实测现场：ReShade.log 里
    #    enhancer 只打了 `Registered add-on` 一行，`installed` / `failed` 都没有）。
    #    用户随时按 F1（`ShortcutFirstPerson=112`）即可切回，不影响他自己的选择。
    "CameraFirstPerson=1\n"
    "CameraFirstPersonDialogue=1\n"
    "CameraFirstPersonFOV=60\n"
    "CameraFirstPersonFOVOverride=0\n"
    "CameraFirstPersonMovement=1\n"
    "CameraMeshHeadHiding=1\n"
    "CameraSmoothPerspectiveTransition=1\n"
    f"Language={FIRSTPERSON_LANGUAGE_ZH}\n"  # 界面语言：中文
    "ShortcutFirstPerson=112\n"              # F1 切换第一人称
)

# DLSS5 的 ReShade preset 必须启用的 technique。
# **顺序有意义** —— DLSS5_Feed.fx 明确要求 MartysMods_Launchpad 启用且排在它上面。
#
# 运动矢量来源（`DLSS5_MV_PROVIDER` 预处理宏）也必须指定，否则 DLSS5_Feed 会报
# 「motion vectors will be zero (still images only)」—— 表现就是"不生成帧 / 只有静止
# 画面有效"（用户 2026-09-29 反馈「dlss5 还是没生成帧」）。取值见 DLSS5_Feed.fx 头部：
#   0 texMotionVectors（qUINT_motionvectors / DRME / dh_uber_motion，**需要另装 provider**）
#   1 Launchpad（iMMERSE Deferred::MotionVectorsTex）← 我们本来就随包带了它，选这个
#   2 VORT    3 LumeniteFX Kernel    4 LumeniteFX QuantMotion
DLSS5_MV_PROVIDER_LAUNCHPAD = 1
# preset 里 `EffectSorting` 的顺序：provider 的效果文件必须排在 DLSS5_Feed 之前，
# 否则 addon 会报「provider is installed but DISABLED: enable it above DLSS 5 Feed.」。
DLSS5_PRESET_EFFECT_ORDER = "MartysMods_LAUNCHPAD.fx,DLSS5_Feed.fx"
DLSS5_PROVIDER_EFFECT = "MartysMods_LAUNCHPAD.fx"
DLSS5_FEED_EFFECT = "DLSS5_Feed.fx"
DLSS5_PRESET_TECHNIQUES = (
    "MartysMods_Launchpad@MartysMods_LAUNCHPAD.fx",
    "DLSS5_Feed@DLSS5_Feed.fx",
)

# DLSS5 的 shader 编译依赖（**缺一个整条链就废**）。
# 2026-09-29 用户报「reshade 提示编译出错」，`ReShade.log` 原文：
#     ERROR | Failed to compile '...\reshade-shaders\Shaders\DLSS5_Feed.fx':
#     DLSS5_Feed.fx(60, 1): preprocessor error: could not open included file 'ReShade.fxh'
# 原因：从零环境只展开了 `DLSS5_Feed.fx` 与 `iMMERSE\`，**没有 ReShade 的 6 个标准头**，
# 也没有 `Textures\` 目录（`AreaLUT.png` 等找不到，ReShade 另报 WARN）。
# 这里按需补齐；源优先用随包 `assets\dlss5\`，其次用 dlss5 目录自身（开发机是全量的）。
DLSS5_SHADER_FILES: tuple[tuple[str, ...], ...] = (
    ("Shaders", "ReShade.fxh"),
    ("Shaders", "ReShadeUI.fxh"),
    ("Shaders", "Blending.fxh"),
    ("Shaders", "DrawText.fxh"),
    ("Shaders", "Macros.fxh"),
    ("Shaders", "TriDither.fxh"),
    ("Shaders", "DLSS5_Feed.fx"),
    ("Shaders", "iMMERSE", "MartysMods_LAUNCHPAD.fx"),
)

# ── NR 必须等「第一人称插件的相机 hook」装好之后再开（2026-10-05 定案）────────────
# 生效那份 ini 的段/键名（ReShade 读的是 `RESHADE_BASE_PATH_OVERRIDE` 指向的那份）。
NR_SECTION = "RenoDX.DLSS5"
NR_KEY = "NeuralUplift"

# RenoDX DLSS5 addon 自己的配置段。它在日志里写死过一句：
#   "RenoDX.DLSS5 NRStyle=2 is set -- this crashed at startup on the reference machine
#    (null read on the present path, blamed on whichever module presents next).
#    If this game crashes on launch, set NRStyle=0 in ReShade.ini's [RenoDX.DLSS5] section."
# `NRStyle=2` = 预发布字段 `DLSSNR.Style` 选「神经渲染模型 C」（0/1/2 = 模型 A/B/C，
# 见 addon 自带汉化 translations.txt）—— **不是"电影风格"**。
#
# ⚠️ **2026-10-02 起：只如实报告、绝不改动**。
#    曾经写过"命中崩溃记忆就把 2 改回 0"的自动修复 → 先按用户要求降级成死代码
#    （原话「你先把那个整段变成死代码，**先保留判断机制**，等后面结果出来了说不定还能用」），
#    结果出来后他说「**先把之前那个 nr 风格的死代码删掉**」→ **整段已删除**。
#    依据：实测把它改成 0 之后**照样崩在同一处**；而且当天更晚定案的真正崩因是
#    **RabbitFX 进了 staging**（见 topic 记忆），与 NRStyle 无关。
NRSTYLE_SECTION = "RenoDX.DLSS5"
NRSTYLE_BAD_VALUE = "2"

# ---------------------------------------------------------------- VC++ 运行库
# 为什么加这一项（2026-10-05，issue #16）：反馈者现场的游戏退出码是
# `0xC0000135 = STATUS_DLL_NOT_FOUND`，而他的开关对照把范围缩到了
# 「只要注入 ReShade 底座（DLSS5 神经渲染 / 第一人称视角任一开启）就崩、
# 不注入就能进」。那条注入链上**唯一依赖 VC++ 运行库**的组件是
# `dlss5-feed.addon64`（它的导入表里写着 MSVCP140 / VCRUNTIME140 / VCRUNTIME140_1），
# 而他那台机器上的运行库是 14.42.34438、开发机是 14.51.36247。
#
# ⚠️ **这不是定案**：这一项的作用是**把判据采下来**（版本号会进自检、也会进诊断包），
# 让"他那台"和"我们这台"能一眼对照；低于下限时**只提示、不当故障** ——
# 运行库"版本旧"并不必然导致加载失败，把它报成故障会误导排查。
VC_RUNTIME_DLLS = ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")
VC_RUNTIME_MIN = (14, 40, 0)          # 保守下限（VS2022 17.10 那一档），不是硬判据
# 微软官方短链（2026-10-05 实测：302 → download.visualstudio.microsoft.com，
# 国内可直连、首字节 0.6s、支持 Range）。**不是第三方站点，也不是 GitHub。**
VC_RUNTIME_URL = "https://aka.ms/vs/17/release/vc_redist.x64.exe"

# `Mods` 里"控制器自己的东西" —— 冲突自检不把它们当"用户手动放的 Mod"。
# ⚠️ 它与 `activation.CONTROLLER_OWNED_NAMES`、`crashwatch._CONTROLLER_DIRS` 是
#    **三份平行白名单**（历史原因各写一份）：往 staging 里加一个"控制器自有目录"时，
#    三处**都要同步**，否则会出现"一边认它、另一边把它报成手工 Mod / 收编进库"。
#    EndfieldJiggle（2026-10-13 接入）就是按这个清单加进去的。
MOD_CONFLICT_IGNORE_NAMES = frozenset({
    "EndfieldModControllerManaged", "ModeControllerManaged", "DISABLED",
    "EndfieldJiggleEFMI",
})

#: Mod 实际覆盖的游戏资源标识（终末地 Mod 的三种写法，见 `mods.resource_ids`）。
_RES_ID_PATTERNS = (
    re.compile(r"TextureOverride_([0-9a-fA-F]{8})"),          # 节名里的资源 hash
    re.compile(r"^\s*hash\s*=\s*([0-9a-fA-F]{8})\s*$", re.M),  # 行内 hash = xxxxxxxx
    re.compile(r"object_guid\s*=\s*(\d+)"),                    # EFMI ALPHA-1 的对象 id
    re.compile(r"mesh_vertex_count\s*=\s*(\d+)"),              # EFMI 的网格顶点数（辅助）
)

# ── 内置的 ReShade.ini 底稿（官方 DLSS5 模板的等价内容）────────────────────────
# 为什么必须内置：从零环境（用户只下 exe + 资产包）里 `ReShade.ini.dlss5-template`
# **不存在**，重建于是返回 None → **ReShade.ini 从未被正确生成**，
# 最终只剩各个 addon 运行时自己写进去的段（`[endfield-enhancer]` / `[INSTALL]` /
# `[RenoDX.DLSS5]`）——**没有 `[GENERAL]`** ⇒ ReShade 拿不到 `EffectSearchPaths`
# （不知道去哪找 shader）与 `PresetPath`（没有 preset）⇒ **DLSS5 整条链不工作**。
# 用户 2026-09-29 报「dlss5 还是没启动」，`dlss5-feed.log` 原文就是：
#     DLSS5_Feed.fx is not loaded (technique/textures missing) -- install it into
#     reshade-shaders\Shaders.
# 路径故意写成 `.\` 相对形式，随后由重建流程统一替换成本机绝对路径。
BUILTIN_RESHADE_INI_BASE = (
    "[GENERAL]\n"
    r"EffectSearchPaths=.\reshade-shaders\Shaders\**" "\n"
    r"IntermediateCachePath=.\Temp\ReShade" "\n"
    "NoDebugInfo=1\n"
    "NoEffectCache=0\n"
    "NoReloadOnInit=0\n"
    "PerformanceMode=0\n"
    "PreprocessorDefinitions=RESHADE_DEPTH_INPUT_IS_UPSIDE_DOWN=1,RESHADE_DEPTH_INPUT_IS_REVERSED=1\n"
    r"PresetPath=.\ReShadePreset.ini" "\n"
    "PresetShortcutKeys=\n"
    "PresetShortcutPaths=\n"
    "PresetTransitionDuration=1000\n"
    "SkipLoadingDisabledEffects=0\n"
    "StartupPresetPath=\n"
    r"TextureSearchPaths=.\reshade-shaders\Textures\**" "\n"
    "\n"
    "[INPUT]\n"
    "ForceShortcutModifiers=1\n"
    "InputProcessing=2\n"
    "KeyEffects=0,0,0,0\n"
    "KeyFPS=0,0,0,0\n"
    "KeyFrametime=0,0,0,0\n"
    "KeyNextPreset=0,0,0,0\n"
    "KeyOverlay=36,0,0,0\n"
    "KeyPerformanceMode=0,0,0,0\n"
    "KeyPreviousPreset=0,0,0,0\n"
    "KeyReload=0,0,0,0\n"
    "KeyScreenshot=44,0,0,0\n"
    "\n"
    "[OVERLAY]\n"
    # ⚠️⚠️ **必须是 0**（2026-10-06 从两份 40 系对照包定案）：ReShade 在游戏退出时会把
    # 面板状态**回写 preset**，而我们增补进去的 `PreprocessorDefinitions=DLSS5_MV_PROVIDER=1`
    # 会随之被抹掉 ⇒ 下次启动 DLSS5_Feed 按默认值 0（texMotionVectors）编译 ⇒
    # 找不到运动矢量 provider ⇒ `motion vectors will be zero` ⇒ NGX 建不出 feature ⇒
    # 面板 `成功NR帧 0` + `0xBAD00007`。
    # 代价：面板里调的效果参数不再保存（那是可选调优）；换来的是"能不能出帧"的前提不被破坏。
    "AutoSavePreset=0\n"
    "ClockFormat=0\n"
    "FPSPosition=1\n"
    "Language=\n"
    "ShowClock=0\n"
    "ShowForceLoadEffectsButton=1\n"
    "ShowFPS=2\n"
    "ShowFrameTime=0\n"
    "ShowPresetName=0\n"
    "ShowPresetTransitionMessage=1\n"
    "ShowScreenshotMessage=1\n"
    "TutorialProgress=4\n"
    "VariableListHeight=200.000000\n"
    "VariableListUseTabs=0\n"
    "\n"
    "[SCREENSHOT]\n"
    "ClearAlpha=1\n"
    "FileFormat=1\n"
    "FileNaming=%AppName% %Date% %Time%\n"
    "JPEGQuality=90\n"
    "PostSaveCommand=\n"
    'PostSaveCommandArguments="%TargetPath%"\n'
    "PostSaveCommandHideWindow=0\n"
    "PostSaveCommandWorkingDirectory=." + "\\" + "\n"
    "SaveBeforeShot=0\n"
    "SaveOverlayShot=0\n"
    "SavePath=." + "\\" + "\n"
    "SavePresetFile=0\n"
    "SoundPath=\n"
    "\n"
    "[STYLE]\n"
    "Alpha=1.000000\n"
    "ChildRounding=0.000000\n"
    "ColFPSText=1.000000,1.000000,0.784314,1.000000\n"
    "EditorFont=\n"
    "EditorFontSize=20\n"
    "EditorStyleIndex=0\n"
    "Font=\n"
    "FontSize=20\n"
    "FPSScale=1.000000\n"
    "FrameRounding=0.000000\n"
    "GrabRounding=0.000000\n"
    "HdrOverlayBrightness=203.000000\n"
    "HdrOverlayOverwriteColorSpaceTo=0\n"
    "LatinFont=\n"
    "PopupRounding=0.000000\n"
    "ScrollbarRounding=0.000000\n"
    "StyleIndex=2\n"
    "TabRounding=4.000000\n"
    "WindowRounding=0.000000\n"
)
