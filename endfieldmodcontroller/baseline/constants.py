# SPDX-License-Identifier: AGPL-3.0-only
"""原版基线的**常量**（受管模块 / 目录名 / 锚点文件名 / 官方接口 / 候选清单）—— 纯数据，零 IO。

用例层只允许 import 本模块（见 `tests/architecture/test_baseline_module_layout.py`）：
它不读文件、不发请求，改一个目录名或一个 URL 不会牵连任何判断。
"""
from __future__ import annotations

#: 我们会往游戏目录里写/替换的系统模块（模块名 → 允许放在游戏根目录的相对路径）。
#: 只列**我们真的会动**的：两个 loader 底座；`nvngx_dlss.dll` 仅当用户打开了
#: "部署新版 DLSS 运行库"（`deploy_new_nvngx`）时才算 —— 否则那不是我们的战场。
BASE_PROXY_MODULES = ("d3dcompiler_47.dll", "vulkan-1.dll")
NVNGX_MODULE = "nvngx_dlss.dll"

#: 基线目录名（在**数据根**下，不在 `runtime\` 里 —— 依赖清空只清 runtime/assets）。
BASE_DIR_NAME = "game_original"
MANIFEST_NAME = "manifest.json"
OFFICIAL_NAME = "official.json"
FILES_DIR_NAME = "files"
PREV_DIR_NAME = "_prev"

#: 游戏版本锚点：启动器更新时与游戏文件同批写入，**md5 与启动器口径一致**。
ANCHOR_FILES = ("game_files", "verify_files")

# ---------------------------------------------------------------------------
# 官方接口（2026-12-04 实测；取证见 docs/dev/官方接口-20261204.md）
# ---------------------------------------------------------------------------
#: 官方版本接口。**参数名是 appcode** —— 写成 app_code 会得到
#: 404 "app not patchExist"（踩过：那个错误码是"参数名不对"，不是"资源不存在"）。
OFFICIAL_BASE = "https://launcher.hypergryph.com"
OFFICIAL_APPCODE = "6LL0KJuqHBVz33WK"
OFFICIAL_CHANNEL = "1"
OFFICIAL_SUB_CHANNEL = "1"
OFFICIAL_TIMEOUT = 20

#: 原版**应该有**、且我们（或 Mod）可能替换掉的文件（相对游戏目录，POSIX 分隔）。
#: 核对方式：对官方 CDN 发 HEAD 拿 Content-Length，与本地比大小（**不下载内容**）。
#: 大小对不上 / 本地缺失 ⇒ 需要从官方 CDN 下载补回。
CANDIDATE_FILES = (
    "d3dcompiler_47.dll",
    "vulkan-1.dll",
    "nvngx_dlss.dll",
    "nvngx_dlssg.dll",
    "nvngx_dlssd.dll",
    "nvngx_deepdvc.dll",
    "sl.common.dll",
    "sl.deepdvc.dll",
    "sl.dlss.dll",
    "sl.dlss_d.dll",
    "sl.dlss_g.dll",
    "sl.interposer.dll",
    "sl.pcl.dll",
    "sl.reflex.dll",
    "CefView/d3dcompiler_47.dll",
    "CefView/vulkan-1.dll",
)

# ---------------------------------------------------------------------------
# 随包官方候选快照（official_candidates.json，2026-12-06）
# ---------------------------------------------------------------------------
#: 每个候选路径在**官方 CDN 上是否存在、多大**的随包快照。
#: 与 `component_versions.json` 同一套打法：运行时只读它、绝不联网；发版前由
#: `scripts/check_official_candidates.py` 联网核对一遍，不一致就中止发版。
#: 它解决两件事：
#:   ① 净化能判定「CefView/d3dcompiler_47.dll 就是官方原版」（大小对得上），不再误移；
#:   ② 官方新增/删除候选文件时，清单不会悄悄过期（过期清单会让补文件补错/补不回来）。
OFFICIAL_CANDIDATES_NAME = "official_candidates.json"
