# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇的常量（**纯数据，零 IO**）。

用例层只允许 import 本模块：它不读文件、不起进程，改一个名字不会牵连任何判断。
`PLUGIN_NAME` / 载荷布局原语仍由顶层 `sbm_sources` 提供（配置侧与本层共用同一份对象，
`secondary_motion.PLUGIN_NAME is sbm_sources.PLUGIN_NAME` 这条身份关系不能断）。
"""
from __future__ import annotations

from ..sbm_sources import PLUGIN_NAME

#: 游戏进程名（IL2CPP 插件的注入目标）。
GAME_PROCESS = "Endfield.exe"
#: IL2CPP 运行时模块：**必须等它出现再注入**，否则插件解析不到符号会自我禁用且不重试。
IL2CPP_MODULE = "GameAssembly.dll"
#: 插件数据目录名（`<游戏目录>/SecondaryMotion`）。
DATA_DIR_NAME = "SecondaryMotion"
#: 插件本体相对落点：`<游戏目录>/plugin/sbm.dll`（上游按自身路径上溯两级推出数据根）。
PLUGIN_DIR = "plugin"
#: 插件自己的运行时状态与日志（外部程序写，读取一律容错）。
RUNTIME_STATUS_REL = ("runtime", "runtime_status.json")
LOG_NAME = "sbm_log.txt"
#: 注入结果落盘（我们自己的状态，不是插件的）。
STATE_DIR = "_state"
STATE_NAME = "sbm_injection.json"
#: 插件自报的三种状态值。
PLUGIN_STATUS_HOOKS = "HOOKS_INSTALLED"
PLUGIN_STATUS_CONFIG = "CONFIG_LOADED"
PLUGIN_STATUS_DISABLED = "DISABLED_SAFE"

#: 历史 loader proxy 的文件名（仅用于识别/还原，不再部署）。
PROXY_NAMES = ("d3dcompiler_47.dll", "vulkan-1.dll")
#: 正版系统 DLL 都是几 MB，proxy 只有十几~几十 KB。
PROXY_MAX_SIZE = 200_000
#: 插件被"开关"停用时的后缀（Poser 用它把 poser.dll 改名，而不是删除）。
DISABLED_SUFFIXES = (".endfieldmodcontroller.disabled", ".mc_disabled")

#: 版本号文件（工具目录里那份，更新后必须写它，否则"更新完还提示有新版本"）。
VERSION_FILE = "version.txt"
#: 管理器本体 exe 名（工具目录 = 它所在那层）。
MANAGER_EXE = "SecondaryMotion.Manager.exe"

__all__ = [
    "DATA_DIR_NAME", "DISABLED_SUFFIXES", "GAME_PROCESS", "IL2CPP_MODULE", "LOG_NAME",
    "MANAGER_EXE", "PLUGIN_DIR", "PLUGIN_NAME", "PLUGIN_STATUS_CONFIG",
    "PLUGIN_STATUS_DISABLED", "PLUGIN_STATUS_HOOKS", "PROXY_MAX_SIZE", "PROXY_NAMES",
    "RUNTIME_STATUS_REL", "STATE_DIR", "STATE_NAME", "VERSION_FILE",
]
