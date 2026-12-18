# SPDX-License-Identifier: AGPL-3.0-only
"""上游查询的**动手侧**：各组件各自通道的版本查询包装（接口层：怎么动手）。

每个组件都有自己的一条通道，**不在这里合并成一份**（合并就是第二份编排）：

* ReShade 底座 —— 首页解析安装器版本号（容忍 500、退回内置基线）→ `dlss5_fetcher`
* 乳摇插件 —— GitHub release（网页路线优先，失败退回 API 列表）
* Endfield Poser —— `releases_list`（上游**只发预发布版**，latest 接口查不到）
* EFMI RabbitFX —— GameBanana 主文件（`rabbitfx.latest_upstream`）
* 内置组件（XXMI / XXMI-Libs / EFMI）—— `runtime_deps._latest_release_asset`

⚠️ 一律用**模块属性调用**（`github.releases_latest`、`dlss5_fetcher.reshade_latest_version`）：
测试按那些名字打桩时才生效。
"""
from __future__ import annotations

from typing import Any, Callable

from .. import dlss5_fetcher, eff, github, poser, rabbitfx, runtime_deps
from . import constants as _constants


def reshade_latest_version(log: Callable[[str], None] | None = None) -> str:
    """ReShade 官方 Addon 安装器的版本号（取不到退回内置基线，不抛错）。"""
    return dlss5_fetcher.reshade_latest_version(log)


def _fetch_json(url: str, timeout: int = 25) -> Any:
    """GitHub 查询统一走 github 模块（token + 缓存 + 把 403 翻成人话）。"""
    return github.api_get(url, timeout=timeout)


def sbm_release_candidates(log: Callable[[str], None] | None = None) -> list[dict[str, Any]]:
    """乳摇插件的候选 release 列表。

    优先走网页路线（不吃 API 额度、能借镜像线路）——没有 token 的用户也能用；
    万一网页不通再退回老的多版本列表接口（原实现逐字保留）。
    """
    try:
        return [github.releases_latest(_constants.SBM_REPO)]
    except Exception:  # noqa: BLE001 - 网页路线不通才退回 API 列表
        return _fetch_json(
            f"{_constants.GITHUB_API}/repos/{_constants.SBM_REPO}/releases?per_page=5") or []


def poser_release() -> dict[str, Any]:
    """Endfield Poser 的 release（**含预发布**：上游只发预发布版）。"""
    return github.releases_list(poser.REPO, include_prerelease=True)


def poser_asset(release: dict[str, Any]) -> dict[str, Any]:
    """Poser 的 `win64.zip` 资产（按名字里的版本号挑最高）。"""
    assets = [asset for asset in (release.get("assets") or [])
              if "win64.zip" in str(asset.get("name") or "").lower()]
    return max(assets, key=github.asset_sort_key) if assets else {}


def eff_release() -> dict[str, Any]:
    """EFF（Endfield Framework）的最新正式 release。"""
    return github.releases_latest(eff.REPO)


def eff_asset(release: dict[str, Any]) -> dict[str, Any]:
    """EFF 的 `*_dll.zip` 资产。"""
    assets = [asset for asset in (release.get("assets") or [])
              if eff.ASSET_PATTERN.lower() in str(asset.get("name") or "").lower()]
    return max(assets, key=github.asset_sort_key) if assets else {}


def rabbitfx_upstream(log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """EFMI RabbitFX（GameBanana 651557）当前主文件的版本信息。"""
    return rabbitfx.latest_upstream(log)


def builtin_specs() -> list[tuple[str, str, str, str]]:
    """内置三件套的 `(键, 仓库, 资产模式, 显示名)` —— 与 `runtime_deps` 的常量一一对应。"""
    return [
        ("XXMI", runtime_deps.XXMI_REPO, runtime_deps.XXMI_ASSET_PATTERN, "XXMI"),
        ("XXMI-Libs", runtime_deps.XXMI_LIBS_REPO, runtime_deps.XXMI_LIBS_ASSET_PATTERN, "XXMI-Libs"),
        ("EFMI", runtime_deps.EFMI_REPO, runtime_deps.EFMI_ASSET_PATTERN, "EFMI"),
    ]


def builtin_latest(repo: str, pattern: str) -> tuple[str, str, str, str]:
    """内置组件的上游最新资产：`(下载地址, 版本, 资产名, digest)`。"""
    return runtime_deps._latest_release_asset(repo, pattern)
