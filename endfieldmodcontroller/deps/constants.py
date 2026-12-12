# SPDX-License-Identifier: AGPL-3.0-only
"""依赖清单与下载的**纯常量**（零 IO：没有文件、没有网络、没有环境变量）。"""
from __future__ import annotations

#: HTTP 超时（秒）。全项目依赖下载与 JSON 查询共用这一个口径。
DEFAULT_TIMEOUT = 60

#: 抓取清单 / 查询上游时的 User-Agent。
USER_AGENT = "EndfieldModController/0.1 (+https://github.com/)"

#: 清单文件名（配置里留空时的兜底）。
MANIFEST_FILE_NAME = "dependencies.json"

#: 落位来源标记文件名（写在安装目录里，记录「这份是谁、什么时候、哪个版本装的」）。
SOURCE_MARKER_NAME = ".endfieldmodcontroller_source.json"

#: 「这个文件不是本体」的描述词：Main File 的描述是
#: `Main File, if unsure which to download get this one`；
#: 同页面上的 `examples.zip`（示例包）、`cnmodfixer…zip`（工具 exe）、实验版都带这些词。
GB_NON_MOD_WORDS = ("example", "demo", "tool", "fixer", "experimental")
