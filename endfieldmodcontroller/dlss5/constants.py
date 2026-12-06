# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 组件的常量与异常（**纯数据，零 IO**）。

用例层只允许 import 本模块（见 `tests/architecture/test_dlss5_module_layout.py`）：
它不读文件、不发请求，改一个 URL 不会牵连任何判断。
"""
from __future__ import annotations

USER_AGENT = "EndfieldModController/0.1"

RESHADE_HOMEPAGE = "https://reshade.me/"
RESHADE_ASSET_URL = "https://reshade.me/downloads/ReShade_Setup_{version}_Addon.exe"
# 首页抓不到版本号时的兜底（2026-10-05 加）：这是**随包那份 `d3d12.dll` 的版本**，
# 实测该 URL 直接下载 → 解包 `ReShade64.dll` = 5,592,064 B，与现网一致。
RESHADE_FALLBACK_VERSION = "6.8.0"

FEEDER_REPO = "jlrouzies-fr/DLSS5-Feeder"
IMMERSE_REPO = "martymcmodding/iMMERSE"
IMMERSE_BRANCH = "main"

MARKER_NAME = ".endfieldmodcontroller_components.json"

# 按显卡架构的**可选**运行库变体（2026-10-05 接入社区镜像）。
# 该镜像的 release **tag 不是版本号语义**（`dlssnr-310.8.0-RTX40` 这种），
# 所以只能按 tag **精确匹配**，不能走 `releases/latest`（那个指向最后发布的任一组件）。
RHI_REPO = "RankFTW/rhi-repo"
DLSSNR_VARIANT_TAGS: dict[str, str] = {
    "official": "dlssnr-310.8.0",
    "rtx40": "dlssnr-310.8.0-RTX40",
    "sf": "dlssnr-310.8.SF-v2",
}
# 每个变体**必须**内含的架构（装错文件时当场拒绝，而不是等进游戏看到 NR 帧恒为 0）
DLSSNR_VARIANT_ARCH: dict[str, int] = {"official": 120, "rtx40": 89, "sf": 86}
# 哪个变体给哪个架构用（依赖页按本机显卡决定显示与 needed）
DLSSNR_VARIANT_FOR_SM: dict[int, str] = {120: "official", 89: "rtx40", 86: "sf", 75: "sf"}


class ArchiveError(OSError):
    """压缩包不是合法 zip / 解不开。

    为什么要有这个类：用例层**不许 import `zipfile`**（那是接口层的活），
    所以由接口层把 `zipfile.BadZipFile` 翻译成 `OSError` 的子类 ——
    用例层的 `except OSError` 既能接住它，也仍然接得住原来的 `URLError`。
    """
