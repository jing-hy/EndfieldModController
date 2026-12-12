# SPDX-License-Identifier: AGPL-3.0-only
"""组件版本检查与更新 —— **门面**（只做 re-export + 组合根注入，≤200 行）。

覆盖两类组件：

* **DLSS5 / ReShade 底座** —— 本机是 ReShade 6.8.0 Addon 版（`runtime\\dlss5\\d3d12.dll`）。
  官方源 reshade.me 可下载最新 Addon 版；下载后改名成 `d3d12.dll` 并备份旧版。
* **乳摇插件 SecondaryMotion** —— GitHub 仓库
  `Sp1cHless/Arknights-Endfield-Plugin-Secondary-bodyphysics` 的 release 里带
  `ShakingBreastManager-v*-ZH-win-x64.zip`，按版本号比较后可直接更新。

所有下载都写到临时目录，确认无误后再替换，旧文件一律备份。

分层（2026-12-12 v2 重构 · 卡 #42）：
* 顺序与判断 —— `usecases/componentupdate/`（`versions` 汇总口径、`check` 每题一段、
  `install` 执行更新、`batch` 一键更新的四态）；
* 「怎么动手」—— `componentupdate/`（PE 版本 / 下载与缓存 / 安装器解包 / 上游通道 / 文件与本地版本）；
* 端口与组合根 —— `usecases/componentupdate/ports.py` + `adapters/componentupdate_ports.py`，本文件注入。

为什么这里还是按旧名 re-export：这是 5 个生产模块、`scripts/build_deps_bundle.py` 与
10 组测试按名字取用的**旧入口**，名字漂移会变成运行时 AttributeError。
"""
from __future__ import annotations

from typing import Any, Callable

from .adapters.componentupdate_ports import build_ports as _build_ports
from .componentupdate import archives as _archives
from .componentupdate import constants as _kd
from .componentupdate import download as _download
from .componentupdate import files as _files
from .componentupdate import pe as _pe
from .componentupdate import upstream as _upstream
from .componentupdate.constants import (  # noqa: F401
    GITHUB_API,
    JIGGLE_REPO,
    RESHADE_HOMEPAGE,
    RESHADE_SETUP_URL,
    SBM_REPO,
    USER_AGENT,
)
from .usecases.componentupdate import batch as _batch
from .usecases.componentupdate import check as _check
from .usecases.componentupdate import install as _install
from .usecases.componentupdate import versions as _versions

#: `component_versions()` 里**只有 ReShade 链路才用**的键（Lite 下从返回里剔掉）。
_RESHADE_VERSION_KEYS = _kd.RESHADE_VERSION_KEYS

# 接口层原语（名字沿用拆包前，测试与调用方按旧名取用）
file_version = _pe.file_version
download_file = _download.download_file
_cache_dir = _download._cache_dir
_cache_target = _download._cache_target
_find_7z = _archives.find_7z
_fetch_json = _upstream._fetch_json
_sbm_local_version = _files.sbm_local_version
_poser_local_version = _files.poser_local_version
_jiggle_local_version = _files.jiggle_local_version
_jiggle_mod_dir = _files.jiggle_mod_dir
_builtin_local_version = _files.builtin_local_version
_rabbitfx_local_version = _files.rabbitfx_local_version
_rabbitfx_install_dir = _files.rabbitfx_install_dir
_version_from_filename = _files.version_from_filename
_xxmi_versions = _files.xxmi_versions
_dlssnr_variant_tag = _files.dlssnr_variant_tag
_stamp = _files.stamp


class _FacadeSources:
    """组合根注入：把**本门面这一层**的下载原语接到端口上。

    为什么这么绕：`download_file` / `_find_7z` 是门面的**旧公开名**，既有测试
    （`tests/reshade-dlss/test_reshade_download.py`）与调用方按 `updates.download_file`
    打桩/取用。经这一层转发，patch 门面属性依然生效，而顺序与判断仍在用例层。
    零判断：只转发。
    """

    def download_file(self, url: str, dest: Any, log: Callable[[str], None] | None = None,
                      timeout: int = 300, *, expected_sha256: str = "") -> Any:
        return download_file(url, dest, log=log, timeout=timeout,
                             expected_sha256=expected_sha256)

    def find_7z(self) -> str | None:
        return _find_7z()


def _ports() -> Any:
    """组合根：造一组端口，并把门面层的下载原语注入进去（见 `_FacadeSources`）。"""
    ports = _build_ports()
    ports.sources = _FacadeSources()
    return ports


# ── 编排 wrapper：**组合根**在这里注入端口（顺序与判断在 usecases/componentupdate，不在这）
def component_versions(config: Any) -> dict[str, Any]:
    """当前各组件的版本 / 存在性，供 UI 显示。"""
    return _versions.component_versions(_ports(), config)


def check_updates(config: Any, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """查询各组件的最新可用版本（联网）。"""
    return _check.check_updates(_ports(), config, log)


def update_reshade_base(config: Any, version: str = "",
                        log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """下载官方 ReShade Addon 并替换 DLSS5 目录里的 d3d12.dll（旧版备份）。"""
    return _install.update_reshade_base(_ports(), config, version, log)


def update_secondary_motion(config: Any, url: str = "",
                            log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """下载乳摇插件最新 release 并替换工具目录（保留 logs/presets/data/settings）。"""
    return _install.update_secondary_motion(_ports(), config, url=url, log=log)


def update_poser(config: Any, url: str = "",
                 log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """下载 Endfield Poser 安装包并更新到数据目录，再补齐游戏目录里的文件。"""
    return _install.update_poser(_ports(), config, url=url, log=log)


def update_jiggle_efmi(config: Any, url: str = "",
                       log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """下载 EndfieldJiggle 的**纯 Mod 包**并铺进 Mod 库（不碰游戏目录）。"""
    return _install.update_jiggle_efmi(_ports(), config, url=url, log=log)


def run_component_updates(config: Any, report: dict[str, Any], *, dry_run: bool = False,
                          log: Callable[[str], None] | None = None) -> list[dict[str, Any]]:
    """一键更新里的**乳摇 / Poser 四态判断与执行**（判断已搬进 `usecases/componentupdate/batch.py`）。"""
    return _batch.run_component_updates(_ports(), config, report, dry_run=dry_run, log=log)


#: 单项四态判断（纯函数：输入就是一份 `check_updates` 报告）—— **同一个对象**，
#: 所以测试与调用方按门面名打桩/取用都不会失真。
secondary_motion_update_intent = _batch.secondary_motion_intent
poser_update_intent = _batch.poser_intent


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


__all__ = [
    "GITHUB_API", "JIGGLE_REPO", "RESHADE_HOMEPAGE", "RESHADE_SETUP_URL", "SBM_REPO",
    "USER_AGENT", "_RESHADE_VERSION_KEYS", "_builtin_local_version", "_cache_dir",
    "_cache_target", "_dlssnr_variant_tag", "_fetch_json", "_find_7z", "_jiggle_local_version",
    "_jiggle_mod_dir", "_log", "_poser_local_version", "_rabbitfx_install_dir",
    "_rabbitfx_local_version", "_sbm_local_version", "_stamp", "_version_from_filename",
    "_xxmi_versions", "check_updates", "component_versions", "download_file", "file_version",
    "poser_update_intent", "run_component_updates", "secondary_motion_update_intent",
    "update_jiggle_efmi", "update_poser", "update_reshade_base", "update_secondary_motion",
]