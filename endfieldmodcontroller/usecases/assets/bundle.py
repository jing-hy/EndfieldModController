# SPDX-License-Identifier: AGPL-3.0-only
"""**资产包获取**：本地没有任何一组的资产时，从本仓库 Release 拉一次 assets-bundle.zip。

判据是「**每一组**都有来源」而不是「**任一组**有 manifest」（2026-10-12 修）：
单文件 exe 里内嵌了 assets\\dlss5，用 any(...) 会让这台机器被判成「本地已有 assets」
而**永远不去拉** —— 缺的 nvngx / shaders / textures 补不上。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...assets import constants as _kd
from ...messages import msg

from . import ports as _ports
from . import sources as _sources


def fetch_bundle(
    ports: _ports.Ports,
    config: Any,
    *,
    log: _ports.Logger = None,
    force: bool = False,
) -> dict[str, Any]:
    """从本仓库 Release 下载 assets-bundle.zip 并解到工作区（得到 assets\\）。"""
    if not force and not _sources.missing_asset_groups(ports, config):
        return {"ok": True, "changed": False, "message": msg("assets.bundle_present")}

    project_root = ports.roots.project_root()
    stamp = Path(project_root) / "runtime" / "_update" / "bundle-fetch.json"
    if not force and ports.files.is_file(stamp):
        last = ports.files.read_stamp(stamp)
        if last:
            if ports.clock.now() - float(last.get("at") or 0) < _kd.BUNDLE_STALE_SECONDS:
                previous = str(last.get("message") or "")
                # 成功时记的是 "ok:N"（见 remember），直接拿它当"失败原因"会输出
                # "未能获取资产包：ok:5" 这种莫名其妙的话（2026-10-01 修）。
                if previous.startswith("ok:"):
                    previous = msg("assets.bundle_previous_ok_skipped")
                return {"ok": False, "changed": False,
                        "message": previous or msg("assets.bundle_recently_attempted")}

    def remember(message: str) -> None:
        ports.files.write_stamp(stamp, {"at": ports.clock.now(), "message": message})

    # **网页优先 → 失败才打 API**（2026-10-01 修）：原先这里直接请求 LATEST_API，
    # 匿名额度一用尽就是 `HTTP Error 403: rate limit exceeded` —— 一份真实诊断包里那台机器
    # **整套随包资产都因此拿不到**（nvngx×2、6 个 shader 标准头、Textures、三个 addon 全缺），
    # 用户看到的就是「缺失 renodx-endfield-enhancer.addon64、无法修复」，界面还一直提示
    # 「随包组件与基线不一致」。自更新检查 / Poser / 公告早就补了网页+镜像回退（0muo6sow），
    # **唯独资产包这条路径漏了** —— 现在统一走 github.releases_latest（网页优先、可借镜像）。
    release: dict[str, Any] | None = None
    last_error: object = ""
    repo = ports.bundles.repo()
    for prefer_api in (False, True):
        try:
            release = ports.bundles.latest_release(repo, prefer_api=prefer_api)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            continue
        if isinstance(release, dict):
            break
    if not isinstance(release, dict):
        message = msg("assets.bundle_release_query_failed", error=last_error)
        remember(message)
        return {"ok": False, "changed": False, "message": message}

    # 网页路线拿不到 digest（asset 的 sha256）—— **能补就补**：它用来防止第三方镜像
    # 中转时把大文件换掉。API 额度还在就顺手取一份；取不到也不拦着下载。
    if str(release.get("source") or "") == "web":
        try:
            api_release = ports.bundles.api_get(ports.bundles.latest_api())
            digests = {
                str(item.get("name") or ""): str(item.get("digest") or "")
                for item in (api_release.get("assets") or [])
            }
            for item in release.get("assets") or []:
                item["digest"] = digests.get(str(item.get("name") or ""), "")
                item["size"] = item.get("size") or next(
                    (int(a.get("size") or 0) for a in (api_release.get("assets") or [])
                     if str(a.get("name") or "") == str(item.get("name") or "")), 0)
        except Exception:  # noqa: BLE001
            pass

    candidates = [
        asset for asset in (release.get("assets") or [])
        if _kd.BUNDLE_PATTERN in str(asset.get("name", "")).lower()
        and str(asset.get("name", "")).lower().endswith(".zip")
    ]
    if ports.environment.is_lite():
        # 同一个 Release 上两版资产包并存（assets-bundle.zip / assets-bundle-lite.zip）：
        # Lite 只能拿它自己那份。绝不能退回完整版 —— 那会把 dlss5/nvngx 解到数据根，
        # 等于"轻量版装了 ReShade 资产"。（当前 Lite 的 ensure_all 已整段跳过，这里是安全网。）
        candidates = [asset for asset in candidates
                      if "lite" in str(asset.get("name", "")).lower()]
    if not candidates:
        message = msg("assets.bundle_no_asset", tag=release.get("tag_name") or "",
                      pattern=_kd.BUNDLE_PATTERN)
        remember(message)
        return {"ok": False, "changed": False, "message": message}

    asset = sorted(candidates, key=lambda a: int(a.get("size") or 0), reverse=True)[0]
    url = str(asset.get("browser_download_url") or "")
    size_mb = int(asset.get("size") or 0) / 1048576
    _ports.emit(log, f"本地没有 assets\\，从 Release 下载资产包 {asset.get('name')}（{size_mb:.0f} MB）")
    target = Path(project_root) / "runtime" / "_update" / str(asset.get("name") or "assets-bundle.zip")
    # 资产包走 fastnet（慢/抖时临时并发、直连不通时临时换镜像）：
    # digest 由 GitHub API 给出，用来防止第三方镜像中转时被替换。
    report = ports.bundles.download(
        url, target, log=log, expected_sha256=str(asset.get("digest") or ""),
    )
    if not report.ok:
        message = msg("assets.bundle_download_failed", error=report.message)
        remember(message)
        return {"ok": False, "changed": False, "message": message}
    try:
        written = ports.archives.extract_bundle(target, project_root)
    except Exception as exc:  # noqa: BLE001
        message = msg("assets.bundle_extract_failed", error=exc)
        remember(message)
        return {"ok": False, "changed": False, "message": message}

    if not written:
        message = msg("assets.bundle_no_assets_content")
        remember(message)
        return {"ok": False, "changed": False, "message": message}

    remember(f"ok:{written}")
    _ports.emit(log, f"资产包已解出 {written} 个文件")
    return {"ok": True, "changed": True, "files": written,
            "message": msg("assets.bundle_extracted", count=written)}