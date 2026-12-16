# SPDX-License-Identifier: AGPL-3.0-only
"""GitHub 查询包装：**网页优先 + API 补全**，两条路线版本不一致时只用版本号。

为什么这么绕（2026-09-30 / 2026-10-06 两次实测）：

* 只打 API 时，匿名额度用尽会让整条自更新检查失败，界面显示"额度用尽"；
  而本程序查组件 release 早就"网页优先 + 镜像回退"了 —— 这里同样先走网页；
* 网页路线（github.releases_latest）与官方 API 的 CDN 缓存**不同步**：
  实测发版 4 分钟后网页已给 v1.0.20，而 API 仍返回 v1.0.19 —— 拼出
  latest=1.0.20 + asset_size=(v1.0.19 的大小) —— 真下载好的 v1.0.20 被判成
  "不是最新版" —— **永久拒绝安装**。宁可不补全，也绝不用**另一版**的 size/digest 卡自己。
"""
from __future__ import annotations

from typing import Any, Callable

from ..version import LATEST_API


def api_get(url: str, timeout: int = 25) -> dict[str, Any]:
    """GitHub 查询统一走 github 模块（token + 缓存 + 把 403 翻成人话）。"""
    from .. import github

    return github.api_get(url, timeout=timeout)


def latest_release(repo_slug: str, *, ttl: int = 0) -> dict[str, Any]:
    """正式版路线：网页优先的 releases/latest（只含正式版）。"""
    from .. import github

    return github.releases_latest(repo_slug, ttl=ttl)


def list_releases(repo_slug: str, *, include_prerelease: bool = True,
                  ttl: int = 0) -> dict[str, Any]:
    """预发布路线：**按版本号最新**的预发布（beta）；没有预发布时抛错。"""
    from .. import github

    return github.releases_list(repo_slug, include_prerelease=include_prerelease,
                                prerelease_only=True, ttl=ttl)


def asset_sort_key(asset: dict[str, Any]) -> tuple:
    """挑资产用的排序键（先看名字里的版本号，再退回体积）—— 复用 github 那份口径。"""
    from .. import github

    return github.asset_sort_key(asset)


def enrich_with_api(release: dict[str, Any], *,
                    fetch_json: Callable[..., Any] | None = None,
                    timeout: int = 25,
                    log: Callable[[str], None] | None = None) -> None:
    """尽量用官方 API 把 size / digest / 正文补全（**就地修改** release）。

    fetch_json 由组合根注入（门面把它换成自己的 _fetch_json，测试按门面属性打桩才生效）。
    """
    fetch = fetch_json or api_get
    try:
        detail = fetch(LATEST_API, timeout=timeout)
    except Exception:  # noqa: BLE001 —— 只是补全信息，失败不影响检查更新
        return
    if not isinstance(detail, dict):
        return
    api_tag = str(detail.get("tag_name") or "").lstrip("vV")
    web_tag = str(release.get("tag_name") or "").lstrip("vV")
    if not (api_tag and web_tag and api_tag == web_tag):
        if log:
            log("检查更新：两条路线版本不一致（网页 v" + (web_tag or "?")
                + " / API v" + (api_tag or "?")
                + "）→ 不补全 size/digest，只用版本号判断")
        return
    by_name = {str(asset.get("name") or ""): asset for asset in (detail.get("assets") or [])}
    for asset in (release.get("assets") or []):
        extra = by_name.get(str(asset.get("name") or ""))
        if isinstance(extra, dict):
            asset["size"] = int(extra.get("size") or 0)
            asset["digest"] = str(extra.get("digest") or "")
    for key in ("body", "name", "published_at", "html_url"):
        if detail.get(key):
            release.setdefault(key, detail[key])
