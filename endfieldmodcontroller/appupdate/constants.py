# SPDX-License-Identifier: AGPL-3.0-only
"""自更新的**纯数据**：目录名、缓存有效期、通道表、载荷命名。

这一层零 IO、零判断，用例层可以直接 import（结构守护允许 appupdate.constants）。
"""
from __future__ import annotations

#: 更新工作目录名（在 runtime 下）：缓存、待安装载荷、安装记录都放这里。
UPDATE_DIR_NAME = "_update"

#: 检查结果缓存的有效期（秒）。6 小时 —— 用户主动点的入口必须绕过它（见 check_update）。
CHECK_CACHE_SECONDS = 6 * 3600

#: 更新通道：stable = releases/latest（只含正式版，默认）；preview = 预发布与 latest 按版本取更高者。
CHANNELS = ("stable", "preview")

#: 安装记录的清单名（上一次点重启安装时到底装了哪一份）。
APPLIED_NAME = "applied.json"

#: 检查缓存名。
CACHE_NAME = "last_check.json"

#: _update 里属于本程序的载荷文件名前缀。
PAYLOAD_NAME_PREFIX = "EndfieldModController"

#: 能当载荷用的扩展名。
PAYLOAD_SUFFIXES = (".exe", ".zip")

#: 替换前先写出来的副本后缀（target.new，rename 进位，避免半截文件）。
NEW_SUFFIX = ".new"

#: 替换失败时 VBS 写下的通知文件名。
FAILED_NOTICE_NAME = "update-failed.txt"

#: 残留物（exe 旁边上次替换没清掉的东西）。
STALE_SUFFIXES = (".old", ".new")
