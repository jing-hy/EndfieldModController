# SPDX-License-Identifier: AGPL-3.0-only
"""「检查更新」的编排：**缓存命中 -> 选路线 -> 补全 -> 挑包 -> 下结论 -> 写缓存**。

顺序与判据只写在这里。三条不能动的语义（都有实测出处）：

1. **缓存按通道隔离** —— 否则切到预览版后会吃稳定版的 6 小时旧缓存，
   表现成"切了通道却查不到 beta"；
2. **缓存里的 update_available 一律按当前版本重算** —— 本机版本可能刚自更新过，
   否则会出现 "v0.2.0 -> v0.2.0 可更新" 这种自相矛盾；
3. **force（use_cache=False）必须绕过缓存** —— 设置页「检查程序更新」按钮不传参，
   一旦被 6 小时旧结论挡住，用户点了也白点（2026-10-04 实测）。
"""
from __future__ import annotations

import time
from typing import Any

from ...version import REPO_URL, __version__
from ...version import parse_version

from . import channel as _channel
from . import choose as _choose
from . import ports as _ports

Logger = _ports.Logger


def current_version() -> str:
    """本机版本号（门面 `current_version` 的数据来源，唯一一处）。"""
    return __version__


def _log(log: Logger, message: str) -> None:
    if log:
        log(message)


def cached_if_fresh(ports: _ports.Ports, config: Any, channel: str) -> dict[str, Any] | None:
    """新鲜且同通道的缓存结论（没有/过期/别的通道 -> None）。"""
    cached = ports.files.read_cache(config)
    if not cached:
        return None
    if str(cached.get("channel") or _channel.STABLE) != channel:
        return None
    if cached.get("error"):
        return None
    checked_at = float(cached.get("checked_at") or 0)
    if (time.time() - checked_at) >= cache_seconds():
        return None
    cached["cached"] = True
    latest = str(cached.get("latest") or "")
    cached["current"] = current_version()
    cached["update_available"] = (
        _choose.update_available(latest, current_version())
        and bool(cached.get("download_url"))
    )
    return cached


def cache_seconds() -> int:
    """检查结果缓存的有效期（秒）—— peek 与 check 共用同一份口径。"""
    from ...appupdate.constants import CHECK_CACHE_SECONDS

    return CHECK_CACHE_SECONDS


def fetch_release(ports: _ports.Ports, repo_slug: str, route: str) -> tuple[dict[str, Any], str]:
    """按路线拿 release；返回 (release, 错误消息)。拿不到就返回空 dict + 原因。"""
    release: dict[str, Any] = {}
    error = ""
    if route == _channel.PREVIEW:
        # 预览通道：同时查最新预发布与最新正式版，按**版本号**取更高者
        # （不能按发布日期/列表顺序，也不能只看预发布 —— 正式版可能更新）；
        # 任一条失败或没有预发布时仍用另一条，保证预览通道不会查不到更新。
        candidates: list[dict[str, Any]] = []
        errors: list[str] = []
        for fetch in (ports.upstream.list_releases, ports.upstream.latest_release):
            try:
                item = fetch(repo_slug)
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
                continue
            if item:
                candidates.append(item)
        if candidates:
            release = max(candidates, key=lambda item: parse_version(
                str(item.get("tag_name") or "")))
        elif errors:
            error = errors[0]
    else:
        try:
            release = ports.upstream.latest_release(repo_slug)
        except Exception as exc:  # noqa: BLE001 —— 网页不通 / 仓库没 release
            error = str(exc)
    return release, error


def check_update(
    ports: _ports.Ports,
    config: Any,
    *,
    log: Logger = None,
    use_cache: bool = True,
    timeout: int = 25,
) -> dict[str, Any]:
    """查最新 release，返回 {current, latest, update_available, ...}（形状是前端契约）。"""
    current = current_version()
    channel = _channel.channel_of(config)
    if use_cache:
        cached = cached_if_fresh(ports, config, channel)
        if cached is not None:
            return cached

    result: dict[str, Any] = {
        "current": current,
        "latest": "",
        "channel": channel,
        "update_available": False,
        "repo": REPO_URL,
        "checked_at": int(time.time()),
        "frozen": ports.runtime_env.is_frozen(),
        "exe": str(ports.runtime_env.executable_path() or ""),
    }
    repo_slug = REPO_URL.rsplit("github.com/", 1)[-1].strip("/")
    release, error = fetch_release(ports, repo_slug, _channel.route_of(channel))
    if release:
        # 网页优先：能打 API 时再把 size / digest 补全（补不到就算了，不影响检查）。
        ports.upstream.enrich(release, timeout=timeout, log=log)
    if not release:
        result["error"] = error or "查询失败"
        result["checked_at"] = 0
        return result

    tag = str(release.get("tag_name") or "").lstrip("vV")
    asset = _choose.pick_asset(ports, release)
    if asset is None and tag:
        # 只找本版本的包（绝不回退到另一版）；找不到就如实记一行，别让人以为是网络问题。
        suffix = "（文件名须含 lite）" if ports.observe.is_lite() else ""
        _log(log, f"检查更新：v{tag} 的附件里没有{_edition_label(ports)}的包{suffix}")
    result.update({
        "latest": tag,
        "channel": channel,
        "tag": str(release.get("tag_name") or ""),
        "name": str(release.get("name") or ""),
        "notes": str(release.get("body") or "")[:4000],
        "published": str(release.get("published_at") or ""),
        "html_url": str(release.get("html_url") or REPO_URL),
        "update_available": bool(tag) and parse_version(tag) > parse_version(current) and asset is not None,
        "asset": str((asset or {}).get("name") or ""),
        "asset_size": int((asset or {}).get("size") or 0),
        "download_url": str((asset or {}).get("browser_download_url") or ""),
        "digest": str((asset or {}).get("digest") or ""),
    })
    ports.files.write_cache(config, result)
    tail = "（有新版）" if result["update_available"] else "（已是最新）"
    _log(log, "检查更新（" + _channel.channel_label(channel) + "）：本机 v" + current
              + "，最新 v" + (tag or "?") + tail)
    return result


def _edition_label(ports: _ports.Ports) -> str:
    return "轻量版" if ports.observe.is_lite() else "完整版"
