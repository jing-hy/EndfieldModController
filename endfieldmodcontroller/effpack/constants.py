# SPDX-License-Identifier: AGPL-3.0-only
"""EFF（Endfield Framework）常量（纯数据，零 IO）。"""
from __future__ import annotations

REPO = "ssice-a/EFF"
UPSTREAM_URL = f"https://github.com/{REPO}"
ASSET_PATTERN = "_dll.zip"
LICENSE_ID = "AGPL-3.0"
LICENSE_NOTE = (
    "上游 ssice-a/EFF（Endfield Framework，AGPL-3.0）。"
    "本程序只下载官方 Release 安装包，不随包内嵌其二进制、不修改其内容；"
    "使用 EFF 请遵守其开源协议与游戏创作规范。"
)

PLUGIN_DIR_NAME = "plugin"
PLUGIN_DLL = "eff.dll"
CONFIG_INI = "eff.ini"
PROTOCOL_JSON = "package-protocol.json"
LICENSE_FILES = ("LICENSE", "THIRD_PARTY_NOTICES")
MODS_DIR_NAME = "mods"
LOG_NAME = "eff_log.txt"
LOG_LOCK_NAME = "eff_log.lock"
PARKED_SUFFIX = ".endfieldmodcontroller.disabled"
MARKER_NAME = ".endfieldmodcontroller_builtin.json"

#: 随部署同步到游戏 plugin/ 目录的受控文件（每次更新若内容变化会备份后覆盖）。
MANAGED_FILES = (PLUGIN_DLL, PROTOCOL_JSON, *LICENSE_FILES)

__all__ = [
    "ASSET_PATTERN",
    "CONFIG_INI",
    "LICENSE_FILES",
    "LICENSE_ID",
    "LICENSE_NOTE",
    "LOG_LOCK_NAME",
    "LOG_NAME",
    "MANAGED_FILES",
    "MARKER_NAME",
    "MODS_DIR_NAME",
    "PARKED_SUFFIX",
    "PLUGIN_DIR_NAME",
    "PLUGIN_DLL",
    "PROTOCOL_JSON",
    "REPO",
    "UPSTREAM_URL",
]
