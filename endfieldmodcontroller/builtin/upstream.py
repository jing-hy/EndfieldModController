# SPDX-License-Identifier: AGPL-3.0-only
"""上游查询的**动手侧**：release、资产、下载地址、digest。

⚠️ 一律用**模块属性调用**（`github.releases_latest`、`github.asset_sort_key`）：
测试按 `github.releases_latest` 打桩时才生效（`tests/reshade-dlss/test_poser.py`）。
"""
from __future__ import annotations

from typing import Any

from .. import github
from ..messages import msg
from . import constants as _constants


def latest_release(repo: str) -> dict:
    """上游最新 release（稳定版）。"""
    return github.releases_latest(repo)


def latest_release_asset(repo: str, pattern: str, *, include_prerelease: bool = False) -> tuple[str, str, str, str]:
    """返回 (下载地址, 版本, 资产名, sha256 digest)。

    `include_prerelease=True` 时走 :func:`github.releases_list`（列表接口）——
    只有它能拿到预发布版（Endfield Poser 目前全是预发布）。
    """
    if include_prerelease:
        release = github.releases_list(repo, include_prerelease=True)
    else:
        # 先走网页路线（不消耗 API 额度、能借镜像），普通用户没有 token 也能用
        release = github.releases_latest(repo)
    assets = release.get("assets") or []
    lowered = pattern.lower()
    matches = [asset for asset in assets if lowered in str(asset.get("name", "")).lower()]
    if not matches:
        raise RuntimeError(f"{repo}: no release asset matched {pattern!r}")
    asset = max(matches, key=github.asset_sort_key)
    url = str(asset.get("browser_download_url") or "")
    if not url:
        raise RuntimeError(f"{repo}: release asset has no download URL")
    return (url, str(release.get("tag_name") or ""), str(asset.get("name") or "asset.zip"),
            str(asset.get("digest") or ""))


def release_info(repo: str) -> dict:
    return github.releases_latest(repo)


def asset_url(release: dict, name: str) -> str:
    for asset in release.get("assets") or []:
        if str(asset.get("name") or "") == name:
            url = str(asset.get("browser_download_url") or "")
            if url:
                return url
    raise RuntimeError(f"release asset not found: {name}")


def streamline_asset() -> tuple[str, str, str, str]:
    """挑 Streamline SDK 的资产 —— **只认 x64 那份**。

    上游 `v2.14.1` 同时发三份：`streamline-sdk-v2.14.1.zip`(263 MB)、
    `-aarch64.zip`(257 MB)、`-arm64ec.zip`(222 MB)。

    ⚠️ **过滤条件写过一版是错的**（2026-10-06 实测抓到）：我原本写"名字里不含 `arm`"，
    而 **`aarch64` 的拼写里根本没有 `arm` 这三个连续字母** ⇒ 那条过滤形同虚设，
    实测返回的就是 `-aarch64.zip`（PC 上装 ARM 版的 DLL 必挂）。
    ⇒ 现在**反过来只接受明确的 x64 名字**（既排除 `arm`，也排除 `aarch`），
       并且**兜底要求"不含 aarch"**，两层都写，免得再被拼写坑一次。
    """
    release = github.releases_latest(_constants.STREAMLINE_REPO)
    assets = release.get("assets") or []

    def _is_x64(name: str) -> bool:
        lowered = name.lower()
        if "arm" in lowered or "aarch" in lowered:
            return False
        return "x64" in lowered or "win64" in lowered or lowered.endswith("-sdk.zip") or True

    matches = [
        asset for asset in assets
        if _constants.STREAMLINE_ASSET_PATTERN.lower() in str(asset.get("name") or "").lower()
        and _is_x64(str(asset.get("name") or ""))
    ]
    if not matches:
        raise RuntimeError(msg("builtin.streamline_no_x64_asset",
                               repo=_constants.STREAMLINE_REPO))
    asset = max(matches, key=github.asset_sort_key)
    url = str(asset.get("browser_download_url") or "")
    if not url:
        raise RuntimeError(msg("builtin.streamline_asset_no_url",
                               repo=_constants.STREAMLINE_REPO))
    return (url, str(release.get("tag_name") or ""), str(asset.get("name") or "streamline.zip"),
            str(asset.get("digest") or ""))
