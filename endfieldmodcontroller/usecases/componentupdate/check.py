# SPDX-License-Identifier: AGPL-3.0-only
"""「检查更新」的编排：每题一段，单项失败不拖垮整体（**顺序只写在这里**）。

报告字段是更新页 / 依赖页 / 发布前检查的**契约**（`current / latest / update_available /
download_url / installed / asset / size / tag / notes`），改字段等于改前端，别顺手动。

五段（ReShade / 乳摇 / Poser / 内置三件套 / RabbitFX）各自独立 try：一段网络失败只往
`errors` 里记一条，其它段照常给结果 ——
用户 2026-10-03「点了没反应」那次就是因为整项失败（ReShade 一段 500 让整个报告空掉）。
"""
from __future__ import annotations

from typing import Any, Callable

from ...componentupdate import constants as _kd
from ...config import AppConfig
from ...messages import msg
from ...version import parse_version

from . import ports as _ports

Logger = Callable[[str], None] | None


def _newer(latest: str, current: str) -> bool:
    """`latest` 是否严格新于 `current`（任意一边空 ⇒ 不声称有新版本）。"""
    if not latest or not current:
        return False
    return parse_version(latest) > parse_version(current)


def check_updates(ports: _ports.Ports, config: AppConfig, log: Logger = None) -> dict[str, Any]:
    """查询各组件的最新可用版本（联网）。"""
    report: dict[str, Any] = {
        "reshade": {}, "secondary_motion": {}, "poser": {}, "eff": {},
        # EFMI RabbitFX（GameBanana 651557，随包前置）：2026-10-18 接进检查
        "rabbitfx": {},
        # ⚠️ 内置组件（XXMI / XXMI-Libs / EFMI）单独一段：
        # 用户要更新的往往就是它们（2026-10-03 补）。
        "builtin": {}, "errors": [],
    }

    report["reshade"] = _check_reshade(ports, config, report, log)
    report["secondary_motion"] = _check_secondary_motion(ports, config, report)
    report["poser"] = _check_poser(ports, config, report)
    report["eff"] = _check_eff(ports, config, report)
    _check_builtin(ports, config, report)
    report["rabbitfx"] = _check_rabbitfx(ports, config, report, log)

    if log:
        log("更新检查完成: " + _summary(report))
    return report


def _summary(report: dict[str, Any]) -> str:
    import json

    return json.dumps({
        "reshade": report["reshade"].get("latest"),
        "secondary_motion": report["secondary_motion"].get("latest"),
        "poser": report["poser"].get("latest"),
        "eff": report["eff"].get("latest"),
        "rabbitfx": report["rabbitfx"].get("latest"),
    }, ensure_ascii=False)


def _check_reshade(ports: _ports.Ports, config: AppConfig, report: dict[str, Any],
                   log: Logger = None) -> dict[str, Any]:
    """ReShade 官方最新版。

    ⚠️ 版本号统一走 `dlss5_fetcher.reshade_latest_version()`（**唯一一份**实现）：
    首页恒定返回 HTTP 500 时容忍 500 读正文、连正文都没有就退回内置基线，不整项失败。
    Lite 完全不含 ReShade ⇒ 这一项不查（保持空段），也不记 errors。
    """
    if ports.environment.is_lite():
        return {}
    try:
        latest = ports.upstream.reshade_latest_version(log)
        current = _current_reshade_version(ports, config)
        return {
            "current": current,
            "latest": latest,
            # ⚠️ 这个表达式**别"化简"成 `latest != current`**：`current` 来自 dll 的
            #    `FileVersion`（形如 `6.8.0.2155`，带 build 段），而 `latest` 只有 `6.8.0` ——
            #    直接比会**永远判成"有更新"`。原来就是截前两段来比的，保持不变。
            "update_available": _reshade_newer(latest, current),
            "download_url": _kd.RESHADE_SETUP_URL.format(version=latest) if latest else "",
            "note": msg("component.reshade_update_note"),
        }
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"ReShade 检查失败: {exc}")
        return {}


def _version_tuple(text: str) -> tuple[int, ...]:
    nums: list[int] = []
    for part in str(text or "").lstrip("vV").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        if not digits:
            break
        nums.append(int(digits))
    return tuple(nums[:3])


def _reshade_newer(latest: str, current: str) -> bool:
    """语义比较：只有上游版本严格高于本机版本（前 3 段）才算有更新。"""
    lt = _version_tuple(latest)
    ct = _version_tuple(current)
    return bool(lt and ct and lt > ct)


def _current_reshade_version(ports: _ports.Ports, config: AppConfig) -> str:
    """ReShade 底座已装版本（读 d3d12.dll 的 PE 版本资源）。"""
    dll = config.dlss5_dll_path
    return ports.versions.file_version(dll) if ports.files.is_file(dll) else ""


def _check_secondary_motion(ports: _ports.Ports, config: AppConfig,
                             report: dict[str, Any]) -> dict[str, Any]:
    """乳摇插件 GitHub release（只认 `-ZH-` 的 zip，取版本最高那份）。"""
    import re

    try:
        releases = ports.upstream.sbm_release_candidates(log=None)
        local = ports.versions.sbm_local_version(config)
        best: dict[str, Any] | None = None
        for release in releases or []:
            for asset in release.get("assets") or []:
                name = asset.get("name") or ""
                if not name.lower().endswith(".zip") or "-zh-" not in name.lower():
                    continue
                match = re.search(r"[vV](\d+(?:\.\d+)+)", name)
                version = match.group(1) if match else ""
                if best is None or parse_version(version) > parse_version(best["version"]):
                    best = {
                        "version": version,
                        "asset": name,
                        "url": asset.get("browser_download_url", ""),
                        "size": asset.get("size", 0),
                        "tag": release.get("tag_name", ""),
                        "published": release.get("published_at", ""),
                        "notes": (release.get("name") or "").strip(),
                    }
        return {
            "current": local,
            "latest": (best or {}).get("version", ""),
            "update_available": bool(best and local and _newer(best["version"], local)),
            "download_url": (best or {}).get("url", ""),
            "asset": (best or {}).get("asset", ""),
            "size": (best or {}).get("size", 0),
            "tag": (best or {}).get("tag", ""),
            "published": (best or {}).get("published", ""),
            "notes": (best or {}).get("notes", ""),
        }
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"乳摇插件检查失败: {exc}")
        return {}


def _check_poser(ports: _ports.Ports, config: AppConfig,
                 report: dict[str, Any]) -> dict[str, Any]:
    """Endfield Poser（上游**只发预发布版**，所以走 releases_list）。"""
    try:
        release = ports.upstream.poser_release()
        asset = ports.upstream.poser_asset(release)
        local = ports.versions.poser_local_version(config)
        latest = str(release.get("tag_name") or "").lstrip("vV")
        return {
            "current": (local or "").lstrip("vV"),
            "latest": latest,
            "update_available": bool(latest and local and _newer(latest, local)),
            "installed": bool(local),
            "download_url": str(asset.get("browser_download_url") or ""),
            "asset": str(asset.get("name") or ""),
            "size": int(asset.get("size") or 0),
            "tag": str(release.get("tag_name") or ""),
            "published": str(release.get("published_at") or ""),
            "prerelease": bool(release.get("prerelease")),
            "notes": str(release.get("name") or "").strip(),
            "license": "AGPL-3.0",
            "repository": "https://github.com/OedoSoldier/Endfield-Poser",
        }
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"Poser 检查失败: {exc}")
        return {}


def _check_eff(ports: _ports.Ports, config: AppConfig,
               report: dict[str, Any]) -> dict[str, Any]:
    """EFF（Endfield Framework）最新正式版检查。"""
    try:
        release = ports.upstream.eff_release()
        asset = ports.upstream.eff_asset(release)
        local = ports.versions.eff_local_version(config)
        latest = str(release.get("tag_name") or "").lstrip("vV")
        return {
            "current": (local or "").lstrip("vV"),
            "latest": latest,
            "update_available": bool(latest and local and _newer(latest, local)),
            "installed": bool(local),
            "download_url": str(asset.get("browser_download_url") or ""),
            "asset": str(asset.get("name") or ""),
            "size": int(asset.get("size") or 0),
            "tag": str(release.get("tag_name") or ""),
            "published": str(release.get("published_at") or ""),
            "prerelease": bool(release.get("prerelease")),
            "notes": str(release.get("name") or "").strip(),
            "license": "AGPL-3.0",
            "repository": "https://github.com/ssice-a/EFF",
        }
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"EFF 检查失败: {exc}")
        return {}


def _check_builtin(ports: _ports.Ports, config: AppConfig, report: dict[str, Any]) -> None:
    """内置组件（XXMI / XXMI-Libs / EFMI）：复用 runtime_deps 的远端查询与本地 marker。

    ⚠️ 没有本地版本时算"未安装"而不是"有更新"（由依赖页负责首次安装）。
    """
    try:
        for key, repo, pattern, label in ports.upstream.builtin_specs():
            try:
                _url, latest, _asset, _digest = ports.upstream.builtin_latest(repo, pattern)
            except Exception as exc:  # noqa: BLE001
                report["errors"].append(f"{label} 检查失败: {exc}")
                continue
            local = ports.versions.builtin_local_version(config, key)
            report["builtin"][key] = {
                "display": label,
                "current": local or "",
                "latest": latest or "",
                "update_available": bool(local and latest and _newer(latest, local)),
                "installed": bool(local),
                "kind": "builtin",
            }
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"内置组件检查失败: {exc}")


def _check_rabbitfx(ports: _ports.Ports, config: AppConfig,
                    report: dict[str, Any], log: Logger = None) -> dict[str, Any]:
    """EFMI RabbitFX（GameBanana 651557，随包前置）。

    三处都要看得到它：发布前（`check_component_versions.py --strict`）、启动前
    （`pending_component_updates` 读版本表，纯本地）、下载更新（本段联网查主文件版本）。
    """
    try:
        upstream = ports.upstream.rabbitfx_upstream(log)
        current = ports.versions.rabbitfx_local_version(config)
        latest = str(upstream.get("version") or "")
        return {
            "display": "EFMI RabbitFX（前置）",
            "current": current,
            "latest": latest,
            "update_available": bool(latest and current and _newer(latest, current)),
            # 没装 = 未安装（不是"有更新"）：首次安装由随包展开 / 依赖页负责
            "installed": bool(current),
            "download_url": str(upstream.get("url") or ""),
            "asset": str(upstream.get("file") or ""),
            "size": int(upstream.get("size") or 0),
            "license": "CC BY-NC-ND 4.0",
            "repository": "https://gamebanana.com/mods/651557",
            "note": msg("component.rabbitfx_note"),
        }
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"RabbitFX 检查失败: {exc}")
        return {}
