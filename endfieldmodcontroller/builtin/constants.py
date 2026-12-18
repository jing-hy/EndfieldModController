# SPDX-License-Identifier: AGPL-3.0-only
"""内置组件的常量（**纯数据，零 IO**）。

用例层只允许 import 本模块（见 `tests/architecture/test_builtin_module_layout.py`）：
它不读文件、不发请求，改一个仓库名不会牵连任何判断。
"""
from __future__ import annotations

XXMI_REPO = "SpectrumQT/XXMI-Launcher"
XXMI_LIBS_REPO = "SpectrumQT/XXMI-Libs-Package"
EFMI_REPO = "SpectrumQT/EFMI-Package"
XXMI_ASSET_PATTERN = "Portable"
XXMI_LIBS_ASSET_PATTERN = "XXMI-PACKAGE"
EFMI_ASSET_PATTERN = "EFMI-PACKAGE"
# Endfield Poser（摆姿 / MMD 播放插件）：上游**只发预发布版**，所以取 release 时
# 必须走列表接口 include_prerelease（/releases/latest 会跳过预发布 —— 见 github.releases_list）。
# 它不随包分发（AGPL-3.0），下载到这里之后由 poser.py 调它自己的安装向导写游戏目录。
POSER_REPO = "OedoSoldier/Endfield-Poser"
POSER_ASSET_PATTERN = "win64.zip"
EFF_REPO = "ssice-a/EFF"
EFF_ASSET_PATTERN = "_dll.zip"
# ★★ **Streamline 运行库（多帧生成解锁要用）**（2026-10-06 用户要求接进依赖页）。
#
# 为什么需要它：`DLSS4 多帧生成` 这个 addon 的**真正技术闸门在 NGX 运行库层** ——
# 上游 README 原话是 `Exact DLSS-G 310.9.0/310.9.1 provider and payload validation`，
# 而终末地自带的是 **`nvngx_dlssg.dll 310.5.2` + Streamline `2.10.3`** ⇒ 面板因此显示
# 「Dynamic MFG requires DLSS-G 310.9.1 + Streamline 2.14.1」，固定倍率也上不去。
# 用户拍板走「全套替换」（只换一个会因版本不匹配出问题，上游有明确警告）。
#
# ⚠️ **上游的 zip 是完整 SDK（约 263 MB）**，我们只要 `bin\x64` 里那几个运行库
#    ⇒ 只挑文件、**绝不落地整个 SDK**（用户明确要求：「你不用自己下载，直接把下载接进依赖列表」）。
STREAMLINE_REPO = "NVIDIA-RTX/Streamline"
STREAMLINE_ASSET_PATTERN = "streamline-sdk-v"
# 要从 SDK 的 `bin\x64` 取的文件（与终末地游戏目录里那套一一对应，见 MEMORY 里那份清单）
STREAMLINE_WANTED = (
    "nvngx_dlssg.dll",       # ★ 核心：帧生成的 NGX 运行库（6x 的闸门就在这里）
    "sl.common.dll",
    "sl.dlss.dll",
    "sl.dlss_d.dll",
    "sl.dlss_g.dll",         # ★ 帧生成插件
    "sl.deepdvc.dll",
    "sl.interposer.dll",     # ★ Streamline 的入口（游戏加载的就是它）
    "sl.pcl.dll",
    "sl.reflex.dll",
)
MARKER_NAME = ".endfieldmodcontroller_builtin.json"

# XXMI-Libs 除了 zip 之外还要上游那份清单（离线包里也是单独一个文件）
XXMI_LIBS_MANIFEST = "Manifest.json"

# 更新 XXMI 时**必须原样保留**的用户文件（都在 XXMI 根目录下）
XXMI_USER_FILES = ("XXMI Launcher Config.json",)

# Streamline 这条组件在依赖页 / 结果里的键（与其它四个同一套写法）
STREAMLINE_KEY = "Streamline"
# VC++ 运行库不是我们的组件（得跑微软官方安装器），但结果里要有一条
VC_RUNTIME_KEY = "VC++ 运行库"
