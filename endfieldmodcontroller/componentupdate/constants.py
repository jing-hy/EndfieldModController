# SPDX-License-Identifier: AGPL-3.0-only
"""组件更新与修复备份的常量（**纯数据，零 IO**）。

用例层只允许 import 本模块（见 `tests/architecture/test_componentupdate_module_layout.py`）：
它不读文件、不发请求，改一个仓库名或 URL 不会牵连任何判断。
"""
from __future__ import annotations

USER_AGENT = "EndfieldModController/0.1"

RESHADE_SETUP_URL = "https://reshade.me/downloads/ReShade_Setup_{version}_Addon.exe"
RESHADE_HOMEPAGE = "https://reshade.me/"

#: 乳摇插件（SecondaryMotion）的上游仓库：release 里带
#: `ShakingBreastManager-v*-ZH-win-x64.zip`。
SBM_REPO = "Sp1cHless/Arknights-Endfield-Plugin-Secondary-bodyphysics"
#: EndfieldJiggle（触摸形变 Mod）：**不是**注入型插件，而是一个 EFMI Mod 包。
JIGGLE_REPO = "woakato/EndfieldJiggle-EFMI"

GITHUB_API = "https://api.github.com"

#: `component_versions()` 里**只有 ReShade 链路才用**的键（Lite 下从返回里剔掉）。
#: 底座 / DLSS5 插件 / 第一人称插件 / 喂帧组件 / shader 资产 / DLSS 运行库 —— 全在 ReShade 里。
RESHADE_VERSION_KEYS = ("reshade", "dlss5_addon", "enhancer", "feed", "shaders", "nvngx")


class ArchiveError(OSError):
    """安装器不是合法 zip / 解不开。

    为什么要有这个类：用例层**不许 import `zipfile`**（那是接口层的活），
    所以由接口层把 `zipfile.BadZipFile` 翻译成 `OSError` 的子类 ——
    用例层的 `except OSError` 既能接住它，也仍然接得住原来的 `urllib.error.URLError`。
    """
