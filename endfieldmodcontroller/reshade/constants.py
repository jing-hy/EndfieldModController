# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade 部署与探测的**常量**：文件名、要认的名单、内容标记。

零 IO、零判断 —— 只有数据。用例层唯一允许认识的接口层模块就是本文件
（与 `usecases/dlss5` 只认识 `dlss5.constants` 同一个道理）：这些名字是
"外部世界长什么样"的事实，不是"这次要不要动手"的决定。
"""
from __future__ import annotations

import re

MANIFEST_NAME = "existing_reshade_files.json"
ADDON_NAME = "endfieldmodcontroller.addon64"
# 我们自己写过的历史文件名（清理旧部署时用；不会碰别人的 addon）
LEGACY_ADDON_NAMES = ("endfieldmodcontroller.addon", "EndfieldModController.addon")

CONFLICTING_ADDON_NAMES = ("renodx-dlss.addon64", "renodx-dlss.addon", "renodx-dlss.addon64.disabled")

GAME_EXE_PATH_RE = re.compile(r"([A-Za-z]:[\\/][^\r\n'\"<>|]*?[\\/]Endfield\.exe)", re.IGNORECASE)

# 我们自己装进游戏目录的文件都带这个标记（addon 的版本资源、面板 ini 的注释头…）。
# 用在 manifest 丢失时**别把我们自己的文件当成"用户原件"备份**（那会让还原把我们的
# addon 当原版放回去）。只读文件头，开销可忽略。
_OUR_MARKER = b"EndfieldModController"

SAFE_MODE_MANIFEST_NAME = "anti_cheat_safe_mode.json"

D3D12_SWAP_MANIFEST_NAME = "dxgi_to_d3d12.json"

GLOBAL_RESHADE_MANIFEST_NAME = "global_reshade_apps.json"

# ---------------------------------------------------------------------------
# 游戏目录注入审计：要认的 proxy 名 / 注入痕迹 / 停用后缀
# ---------------------------------------------------------------------------
LOADER_PROXY_MODULES = (
    "dxgi.dll",
    "d3d12.dll",
    "d3d11.dll",
    "d3dcompiler_47.dll",
    "vulkan-1.dll",
    "nvapi64.dll",
    "winmm.dll",
    "version.dll",
    # 2026-10-01 补：注入器常用、原先**完全没纳入审计**的 proxy 名。
    # 起因是一份诊断包：那台机器装着 **OptiScaler DLSS-NR**（以 `WINHTTP.dll` 形式注入、
    # 接管 NGX 调用），而我们的名单里没有 winhttp → 「一键还原游戏本体」**根本不知道
    # 它在**，用户以为已经还原干净。用户明确要求「**一键还原游戏本体要全部移走**」。
    "winhttp.dll",
    "wininet.dll",
    "dbghelp.dll",
    "dinput8.dll",
    "d3d9.dll",
    "opengl32.dll",
    "nvngx.dll",
    # 2026-10-04 补：用户要求「一键还原终末地**清除所有第三方注入**，不管是不是
    # 管理器注入的，都要去掉（要备份）」—— 上面那份名单只覆盖了我们/XXMI 生态
    # 与 OptiScaler 常用的名字。下面这批是**注入器同样常用、原版终末地不会有**的
    # proxy 名（手柄 / 音频 / 主题 / 显示相关），补进来才能真的做到"全部移走"。
    # 判定仍走 `is_third_party_proxy()`（内容标记 / OptiScaler 特征 / 与 System32
    # 原版不同三条任一命中），所以**不会**误伤游戏自带的同名文件。
    "xinput1_3.dll",
    "xinput1_4.dll",
    "xinput9_1_0.dll",
    "dwmapi.dll",
    "uxtheme.dll",
    "msacm32.dll",
    "d3d8.dll",
    "dsound.dll",
    "winspool.drv",
    "cryptbase.dll",
)
# 第三方注入器/加载器留在游戏目录里的**非 DLL 痕迹**（原版绝不会有）：
# 3DMigoto 的 `d3dx.ini` / `d3dx_user.ini` / `ShaderFixes\`、自造 loader 的
# `loader_debug.log` / `inject_order.txt` / `mc_bootstrap.*`。
# 用途：`game_clean.audit()` 会把它们一并**备份移走**（用户 2026-10-04：
# 「不管是不是管理器注入的，都要去掉」）。
GAME_INJECTION_ARTIFACTS = (
    "d3dx.ini",
    "d3dx_user.ini",
    "d3dx.ini.bak",
    "d3dx_user.ini.bak",
    "loader_debug.log",
    "inject_order.txt",
    "mc_bootstrap.dll",
    "mc_bootstrap.log",
    "ShaderFixes",
)

LOADER_PROXY_DISABLED_SUFFIX = ".loader.endfieldmodcontroller.disabled"
PLUGIN_DISABLED_SUFFIX = ".endfieldmodcontroller.disabled"
GAME_INJECTION_MANIFEST = "game_dir_injections.json"
PLUGIN_DIR_NAME = "plugin"

_SBM_PROXY_MARKERS = (b"[LOADER] started", b"no plugin dlls found", b"[LOADER] loading")
_POSER_PROXY_MARKER = b"[PROXY] plugins loaded via "
_BOOTSTRAP_MARKERS = _SBM_PROXY_MARKERS + (_POSER_PROXY_MARKER,)

_OPTISCALER_MARKERS = (
    b"OptiScaler",
    b"OptiScaler.ini",
    b"OptiScaler.log",
    b"dlss-nr",
    b"DLSS-NR",
    b"OptiScaler-DLSSNR",
)

# 第三方注入器留在游戏目录里的**配置/日志**（原版绝不会有）：proxy 移走了它们还留着，
# 用户会以为"没弄干净"。净化时会一并备份移走（用户 2026-10-01：「一键还原游戏本体要全部移走」）。
INJECTOR_DATA_NAMES = ("OptiScaler.ini", "OptiScaler.log", "OptiScaler.dll")

NATIVE_DLSS_FILES = ("sl.interposer.dll", "nvngx_dlss.dll")

#: 除游戏根之外，还需要检查"注入物"的**含可执行文件**的子目录（**有界、不递归** ——
#: 游戏目录里还有上百 GB 的 VFS 分卷，整树扫描不可接受）。
#:
#: 为什么需要（2026-10-07 实测）：Windows 解析非 KnownDLL 时**先找"应用程序所在目录"**，
#: 所以游戏目录下任何一个**含 exe 的子目录**都是有效的劫持位。第三方一键工具
#: `dlss5oneclick 0.13.20` 把反作弊的服务程序认成了游戏主程序（它自己的报告里写着
#: `wrong exe picked, or a launcher starts a different one`），于是把整套 ReShade
#: （`dxgi.dll` 5,592,064 B + `ReShade.ini` + `reshade-shaders\`）装进了
#: `<game>\AntiCheatExpert\`；而审计只扫游戏根目录 ⇒ **13 份诊断包一份都没报过它**
#: （每份的「游戏目录注入」段都写着"没有检测到第三方注入 proxy"）。
GAME_INJECTION_SCAN_DIRS = ("AntiCheatExpert", "CefView", "plugins", "plugin")
