# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录净化的**纯数据**：原版不会有那些名字、分类的中文标签、备份目录名。

判据（什么算第三方、什么时候保留）不在本文件里 —— 那是 `usecases/gameclean/rules.py`
的职责；这里只放"名字与标签"这类改一次要跟着改一遍的事实。
"""
from __future__ import annotations

BACKUP_DIR_NAME = "game_backup"
MANIFEST_NAME = "manifest.json"
# 插件在游戏目录里写的东西（原版不可能有）
PLUGIN_DATA_DIRS = ("SecondaryMotion",)
# Endfield Poser 在游戏目录里写的东西（原版同样不可能有）。2026-10-01 补：它的
# `plugin/poser.dll` 会被上面的 plugin_payload 规则移走，但**安装记录、姿态库、
# 表情校准、它自己的备份**都不是 .dll/.txt —— 不补这一段就会留下"记录说装了、
# 文件却不在"的半状态，而且还原时也回不来。
POSER_DATA_PATHS = (
    "plugin/poser-install.json",
    "plugin/poser-backups",
    "plugin/poses",
    "plugin/mmd",
    "plugin/screenshots",
    "plugin/recordings",
    # ⚠️ **`plugin/poser_layout.ini` 已从这里移除**（2026-10-12）：Poser 自带文档写明
    #    「设置、快捷键 / 窗口布局 → `plugin/poser_config.txt` / `plugin/poser_layout.ini`」
    #    —— 它是**用户配置**，不是注入物。原先净化把它搬走、重铺时写回默认，
    #    用户那边就是「Poser 的快捷键被复写」。详见下面的 `USER_CONFIG_PATHS`。
)
# Poser 的用户协议记录与界面配置：启动前自动净化不动它；手动「还原游戏本体」才一并备份移出。
POSER_USER_DATA_PATHS = (
    "plugin/poser_agreement.txt",
    "plugin/poser_config.txt",
    "plugin/poser_layout.ini",
)
# EFF（Endfield Framework）在游戏目录里写的非 DLL 附属文件
EFF_DATA_PATHS = (
    "plugin/package-protocol.json",
    "plugin/eff_log.lock",
    "plugin/LICENSE",
    "plugin/THIRD_PARTY_NOTICES",
    "plugin/.eff-cache",
)
# EFF 的用户配置与独立 Mod 目录：启动前自动净化不动它；手动「还原游戏本体」才一并备份移出。
EFF_USER_DATA_PATHS = (
    "plugin/eff.ini",
    "plugin/eff_ui.ini",
    "plugin/mods",
)
EFF_BACKUP_BASES = (
    "eff.dll",
    "package-protocol.json",
    "LICENSE",
    "THIRD_PARTY_NOTICES",
)
#: **用户可改的设置/配置 —— 净化绝不搬走**（2026-10-12 修，来自"Poser 的快捷键被复写"）。
#: 上游自带文档原文：`| 设置、快捷键 / 窗口布局 | plugin/poser_config.txt / plugin/poser_layout.ini |`。
#: 原先这两份分别被 `plugin_log` 的 `.txt` 规则与 `POSER_DATA_PATHS` 扫走 ⇒ 每次"启动前净化"
#: 都把用户的改键搬走，重新铺设时写回默认。判据仍是"原版有没有"，但**用户数据不得因净化而
#: 丢失** —— 这与"Mod 库只读"是同一条红线。
USER_CONFIG_PATHS = (
    "plugin/poser_agreement.txt",
    "plugin/poser_config.txt",
    "plugin/poser_layout.ini",
    "plugin/eff.ini",
    "plugin/eff_ui.ini",
)
USER_CONFIG_PATHS_LOWER = frozenset(item.lower() for item in USER_CONFIG_PATHS)
# 各插件自己产生的运行日志（若本次启动启用该插件，启动前自动净化不再搬走，避免清掉当次状态/日志）。
POSER_GENERATED_LOGS = (
    "plugin/poser_log.txt",
    "plugin/poser_bones.txt",
)
SBM_GENERATED_LOGS = (
    "plugin/sbm_log.txt",
    "plugin/sbm_bootstrap.log",
    "plugin/breast_probe_log.txt",
)
EFF_GENERATED_LOGS = (
    "plugin/eff_log.txt",
    "plugin/eff_log.previous.txt",
)
_POSER_GENERATED_LOGS_LOWER = frozenset(item.lower() for item in POSER_GENERATED_LOGS)
_SBM_GENERATED_LOGS_LOWER = frozenset(item.lower() for item in SBM_GENERATED_LOGS)
_EFF_GENERATED_LOGS_LOWER = frozenset(item.lower() for item in EFF_GENERATED_LOGS)
#: 这几种「位置 + 名字」在**游戏原版本体**里本来就有（Unity 运行时 / CefView 自带）。
#: 没有可信基线时，`is_third_party_proxy()` 的第 ③ 条判据（「与 System32 不同」）对它们
#: **分不出「原版」与「被顶替」** —— 2026-12-05 实测事故：新装环境（还没有官方基线）
#: 点一次一键启动，净化把 4,524,496 B 的游戏原版 `d3dcompiler_47.dll` 当第三方移走
#:（`CefView` 下两份同样被移走），之后每次启动都「缺系统模块」，必须联网下 4.5 MB 才补回。
#: 所以这几个位置**在没有基线时只认内容标记**（sbm / poser / OptiScaler 特征自证是第三方），
#: 没有标记的一律保留 —— 漏移只是体检少报一项，误移会让游戏当场起不来。
#: ⚠️ 根目录 `vulkan-1.dll` **不**在这个名单里：官方清单里没有它，出现即第三方。
GAME_BUNDLED_SYSTEM_MODULES = (
    "d3dcompiler_47.dll",
    "CefView/d3dcompiler_47.dll",
    "CefView/vulkan-1.dll",
)
_GAME_BUNDLED_LOWER = frozenset(item.lower() for item in GAME_BUNDLED_SYSTEM_MODULES)
# ReShade 的痕迹（本方案承诺不写游戏目录，出现就是残留）。
# ⚠️ **2026-10-05 补 `dxgi.dll`**（用户批准）：反馈者那台游戏目录里就躺着一份
# `dxgi.dll`(1,294,864 B) + `d3d12.dll`(146,152 B)（同为 9-14 生成），而这份名单里**只有
# `d3d12.dll`** —— 于是 `dxgi.dll` 从来没人管（诊断包里它的归属一直是"未知"）。
# 补进来是安全的：`.dll` 一律走 `_looks_like_reshade_payload()` 的**内容级**判定
# （loader 标记 / OptiScaler 特征 / 与 System32 原版不同 / 正文里有 `ReShade`/`crosire`），
# **同名但是官方原版的模块一个都不会动** —— 这正是"同名的官方文件一律不动"那条承诺。
RESHADE_MARKERS = ("d3d12.dll", "dxgi.dll", "ReShade.ini", "ReShade.log", "ReShadePreset.ini", "reshade-shaders")
# DLSS5 专属运行库：游戏原版**没有**这个文件
DLSS5_ONLY_LIBS = ("nvngx_dlssnr.dll",)
# 方案里的"新版"nvngx（出现即说明游戏原版被替换过）
NEW_NVNGX_SIZES = {"nvngx_dlss.dll": 58977904}

CATEGORY_LABELS = {
    "loader_proxy": "第三方加载器 DLL（proxy，会注入 plugin/*.dll）",
    "injector_data": "第三方注入器的配置/日志（如 OptiScaler）",
    "plugin_payload": "plugin/ 下会被注入的插件 DLL",
    "plugin_log": "插件日志 / 探针输出",
    "plugin_data": "插件在游戏目录写的数据目录",
    "poser_data": "Endfield Poser 的数据（安装记录 / 姿态库 / 表情校准 / 它的备份）",
    "eff_data": "EFF（Endfield Framework）的数据与配置",
    "reshade": "ReShade 注入痕迹",
    "dlss5_lib": "DLSS5 专属运行库（游戏原版没有）",
    "nvngx_overridden": "被替换过的 NVIDIA 运行库",
    "injector_backup": "注入器/加载器遗留的备份文件（原版游戏目录不会有）",
}

#: 加载器 proxy 的血统 → 写给用户看的说法（`is_third_party_proxy()` 的返回值）。
PROXY_ORIGIN_LABELS = {
    "sbm": "乳摇 loader",
    "poser": "Poser loader",
    "optiscaler": "OptiScaler（DLSS-NR 注入器）",
    "third-party": "第三方 proxy（顶替了系统模块）",
}

#: 备份清单里的 `kind`：只有这两种是"能一键还原"的备份。
RESTORABLE_KINDS = ("clean", "libs")
#: 注入器隔离备份的目录名前缀（`quarantine_injector` 的产物，**不是**还原源）。
NGX_CONFLICT_PREFIX = "ngx-conflict-"
NGX_CONFLICT_KIND = "ngx_conflict"
#: 游戏目录里遗留的备份文件：`<名字>` + 这些后缀即"注入过程的副产品"。
BACKUP_VARIANT_SUFFIXES = (".bak*", ".game_original", ".mc.bak*")
#: 去重 / 备份变体扫描时不必带路径的判定：带分隔符的条目不是根目录文件名。
_PATH_SEPARATORS = ("/", "\\")
