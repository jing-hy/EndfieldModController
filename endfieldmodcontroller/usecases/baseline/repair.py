# SPDX-License-Identifier: AGPL-3.0-only
"""修复：计划（只读核对）、单模块还原、官方单文件下载落位。

三件事的顺序是刻意的：**先算再做** —— `plan_repair` 只读、只产出两份清单，
真正的移动/下载由调用方（界面按钮 / 启动链）决定要不要执行。

⚠️ 还原只认**可信基线**：清单里确实有这一项，且下载回来的 sha256 与清单一致；
对不上就**什么都不做**（绝不拿 System32 版或 proxy 冒充原版）。
"""
from __future__ import annotations

import time
from typing import Any, Callable

from ...baseline import constants as _constants
from ...config import AppConfig
from ...messages import msg

from . import anchors as _anchors
from . import candidates as _candidates
from . import capture as _capture
from . import official as _official
from . import paths as _paths
from . import ports as _ports

#: 日志回调：与既有模块的 `log=` 约定一致。
Log = Callable[[str], None] | None


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


def plan_repair(ports: _ports.Ports, config: AppConfig, *, log: Log = None,
                timeout: int = _constants.OFFICIAL_TIMEOUT,
                fetch: Callable[..., dict[str, Any]] | None = None,
                probe: Callable[..., dict[str, Any]] | None = None,
                candidates: Callable[..., list[str]] | None = None) -> dict[str, Any]:
    """核对「游戏目录 vs 官方」，产出一份可执行的修复计划（**先只读，不改文件**）。

    给 UI 的两份清单：
      * need_download：原版**应该有**、但本地缺失或大小与官方不符的文件（从官方 CDN 补回）
      * need_remove  ：原版**根本没有**的文件（game_clean.audit() 的口径：注入 proxy、
                       plugin/*.dll、插件数据目录…），由净化流程移走

    `fetch` / `probe` / `candidates` 由组合根注入门面那一份（既有测试按门面属性打桩，
    必须走同一份）；不注入时用端口里的同一套原语。
    """
    game = _paths.game_dir(ports, config)
    if game is None:
        return {"ok": False, "state": "no_game_dir",
                "message": msg("common.game_dir_not_found"),
                "files": [], "need_download": [], "need_remove": []}

    do_candidates = candidates or (lambda cfg: _candidates.candidate_files(ports, cfg))
    do_probe = probe or (lambda url, *, timeout: ports.upstream.probe(url, timeout=timeout))

    official = _official.read_official(ports, config)
    fetched = False
    if not official:
        do_fetch = fetch or (lambda cfg, **kw: _official.fetch_official(ports, cfg, **kw))
        got = do_fetch(config, timeout=timeout, log=log)
        if not got.get("ok"):
            return {"ok": False, "state": "official_unknown",
                    "message": msg("baseline.official_unavailable_hint",
                                   reason=got.get("message")
                                   or msg("baseline.official_unavailable")),
                    "files": [], "need_download": [], "need_remove": []}
        official = _official.read_official(ports, config)
        fetched = True
    if not official:
        return {"ok": False, "state": "official_unknown",
                "message": msg("baseline.official_unreadable"),
                "files": [], "need_download": [], "need_remove": []}

    expected_md5 = str((official.get("anchors") or {}).get("game_files_md5")
                       or official.get("game_files_md5") or "").lower()
    local_md5 = str((_anchors.anchors(ports, game).get("game_files") or {}).get("md5") or "").lower()
    if not expected_md5 or not local_md5:
        anchor_state = "unknown"
    else:
        anchor_state = "match" if expected_md5 == local_md5 else "mismatch"

    wanted = do_candidates(config)
    probes: dict[str, dict[str, Any]] = {}

    def _probe(rel: str) -> tuple[str, dict[str, Any]]:
        return rel, do_probe(ports.upstream.official_file_url(official, rel), timeout=timeout)

    try:
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for rel, result in pool.map(_probe, wanted):
                probes[rel] = result
    except Exception as exc:  # noqa: BLE001 —— 并发库出问题时退回串行
        _log(log, "WARN 官方大小探测并发失败，改串行: %s" % exc)
        for rel in wanted:
            probes[rel] = _probe(rel)[1]

    files: list[dict[str, Any]] = []
    need_download: list[dict[str, Any]] = []
    for rel in wanted:
        local = game / rel
        local_size = 0
        local_present = False
        try:
            if ports.files.is_file(local):
                local_present = True
                local_size = ports.files.stat_size(local)
        except OSError:
            local_present = False
        probe = probes.get(rel) or {}
        official_size = int(probe.get("size") or 0)
        if not probe.get("exists"):
            if probe.get("state") == "not_found":
                # ★ 官方这个版本里**没有**这个文件（实测：根目录的 vulkan-1.dll 就是这种情况）：
                #   本地有 = 多余的（移走），本地也没有 = 两边都没有，无事。
                state = "extra_local" if local_present else "absent_on_both"
                action = "remove" if local_present else "none"
            else:
                state = "probe_failed"
                action = "none"
        elif not local_present:
            state = "missing"
            action = "download"
        elif official_size and local_size != official_size:
            state = "size_mismatch"
            action = "download"
        else:
            state = "ok"
            action = "none"
        item = {
            "relative": rel,
            "state": state,
            "action": action,
            "local_size": local_size,
            "official_size": official_size,
            "detail": str(probe.get("message") or ""),
        }
        files.append(item)
        if action == "download":
            need_download.append(item)

    # 原版根本没有的文件（注入物 / plugin 载荷 / 插件数据目录）——交给净化去移走
    need_remove: list[dict[str, Any]] = []
    try:
        findings = ports.audit.findings(config)
        # ★ 交叉过滤（2026-12-04 实测踩到）：audit 会把 CefView 下**与官方大小一致**的
        #   d3dcompiler_47.dll / vulkan-1.dll 也判成 loader_proxy（它只按"与 System32 不同"
        #   判第三方）。这里以「官方路径 + 官方大小」为准：命中 ok 的一律不是非原版。
        ok_paths = {str(item["relative"]).lower() for item in files if item["state"] == "ok"}
        for finding in findings:
            if str(finding.get("relative") or "").lower() in ok_paths:
                continue
            need_remove.append({
                "relative": finding.get("relative"),
                "category": finding.get("category"),
                "label": finding.get("label"),
                "size": finding.get("size") or 0,
                "is_dir": bool(finding.get("is_dir")),
                "action": "remove",
            })
    except Exception as exc:  # noqa: BLE001
        _log(log, "WARN 扫描「原版没有的文件」失败: %s" % exc)

    # 官方清单里没有、但本地存在的那几个候选文件（例如根目录的 vulkan-1.dll）
    for item in files:
        if item.get("action") == "remove" and item.get("state") == "extra_local":
            need_remove.append({
                "relative": item.get("relative"),
                "category": "official_absent",
                "label": "原版没有这个文件",
                "size": int(item.get("local_size") or 0),
                "is_dir": False,
                "action": "remove",
            })

    probe_failed = [item for item in files if item.get("state") == "probe_failed"]
    ok = not need_download and not need_remove and not probe_failed
    if need_download:
        message = "需要补 %d 个官方文件" % len(need_download)
    elif need_remove:
        message = "有 %d 项非原版文件需要移走" % len(need_remove)
    elif probe_failed:
        message = msg("baseline.probe_failed_summary", count=len(probe_failed))
    else:
        message = "与官方一致：候选 %d 个文件都对得上" % len(wanted)
    if probe_failed and (need_download or need_remove):
        message += "；" + msg("baseline.probe_failed_summary", count=len(probe_failed))
    if anchor_state == "mismatch":
        message += "；版本锚点与官方不一致（游戏可能更新过，建议重新获取官方基线）"
    low_game = str(game).lower()
    if "gryphline" in low_game or "gryphlink" in low_game:
        message += "；" + msg("baseline.global_server_notice")
    _log(log, "官方核查：%s（另有 %d 项非原版文件）" % (message, len(need_remove)))
    return {
        "ok": ok,
        "state": "planned",
        "fetched_official": fetched,
        "anchor_state": anchor_state,
        "local_game_files_md5": local_md5,
        "official_game_files_md5": expected_md5,
        "official_version": str(official.get("version") or ""),
        "message": message,
        "files": files,
        "need_download": need_download,
        "need_remove": need_remove,
        "probe_failed": probe_failed,
        "candidates": len(wanted),
    }


def download_official_file(ports: _ports.Ports, config: AppConfig, relpath: str, *,
                           timeout: int = 120, log: Log = None,
                           expected_size: int = 0,
                           cancel_check: Callable[[], bool] | None = None,
                           on_progress: Callable[[int, int], None] | None = None) -> dict[str, Any]:
    """把官方 CDN 上的某个文件下载回来，**先写临时文件、校验通过再原子替换**。"""
    if cancel_check and cancel_check():
        return {"ok": False, "cancelled": True,
                "message": msg("baseline.download_cancelled", path=relpath)}
    game = _paths.game_dir(ports, config)
    if game is None:
        return {"ok": False, "message": msg("common.game_dir_not_found")}
    url = ports.upstream.official_file_url(_official.read_official(ports, config), relpath)
    if not url:
        return {"ok": False, "message": msg("baseline.no_download_base_hint")}
    target = game / str(relpath).replace("\\", "/")
    temp = target.with_name(target.name + ".emc-download")
    written = 0
    try:
        ports.files.mkdir(target.parent)
        dl_kwargs: dict[str, Any] = {"timeout": timeout}
        if cancel_check is not None:
            dl_kwargs["cancel_check"] = cancel_check
        if on_progress is not None:
            dl_kwargs["on_progress"] = on_progress
        written = ports.upstream.download_to(url, temp, **dl_kwargs)
        if expected_size and written != expected_size:
            ports.files.unlink(temp)
            return {"ok": False,
                    "message": msg("baseline.download_incomplete", path=relpath,
                                   written=written, expected_size=expected_size)}
        ports.files.replace(temp, target)
    except InterruptedError:
        try:
            ports.files.unlink(temp)
        except OSError:
            pass
        return {"ok": False, "cancelled": True,
                "message": msg("baseline.download_cancelled", path=relpath)}
    except Exception as exc:  # noqa: BLE001
        try:
            ports.files.unlink(temp)
        except OSError:
            pass
        return {"ok": False, "message": msg("baseline.download_failed",
                                            path=relpath, error=exc)}
    _log(log, "已从官方补回 %s（%d B）" % (relpath, written))
    return {"ok": True, "message": msg("baseline.restored", path=relpath, size=written),
            "relative": relpath, "size": written, "path": str(target)}


def restore_module(ports: _ports.Ports, config: AppConfig, relative: str, *,
                   log: Log = None,
                   download: Callable[..., dict[str, Any]] | None = None) -> dict[str, Any]:
    """用**可信基线**把某个受管文件放回游戏目录。

    可信 = 基线里确实有这一项 **且** 下载回来的 sha256 与清单一致。
    不可信时**什么都不做**（绝不拿 System32 版或 proxy 冒充原版）。

    ★ 2026-12-06：参数是**相对游戏目录的完整路径**（`CefView/vulkan-1.dll`），不是文件名。
      只按文件名匹配会把子目录里的原版放回根目录（位置错），也会把"基线里根本没有
      子目录条目"误报成"没有可信原版"，启动链据此中止 —— 一键启动卡在补文件循环里。
    """
    game = _paths.game_dir(ports, config)
    if game is None:
        return {"ok": False, "message": msg("common.game_dir_not_found")}
    manifest = _capture.read_manifest(ports, config)
    wanted = str(relative or "").replace("\\", "/").strip("/").lower()
    entry: dict[str, Any] | None = None
    if manifest:
        entry = next((item for item in manifest.get("files") or []
                      if str(item.get("relative") or "").replace("\\", "/").strip("/").lower() == wanted), None)
        if entry is None:
            return {"ok": False, "message": msg("baseline.not_in_manifest", relative=relative)}
        relative_path = str(entry.get("relative") or relative)
        expected_size = int(entry.get("size") or 0)
        digest = str(entry.get("sha256") or "")
        expected_md5 = ""
    else:
        # 生产态不再保存本地 manifest.json（已下线清理），改为走官方基线 official.json。
        official = _official.read_official(ports, config)
        if not official:
            return {"ok": False, "message": msg("baseline.no_manifest")}
        relative_path = str(relative or "").replace("\\", "/").strip("/")
        expected_size = 0
        digest = ""
        expected_md5 = ""
        official_entry = next(
            (item for item in official.get("files") or []
             if str(item.get("path") or item.get("relative") or "").replace("\\", "/").strip("/").lower() == wanted),
            None,
        )
        if official_entry is not None:
            relative_path = str(official_entry.get("path") or official_entry.get("relative") or relative_path)
            expected_size = int(official_entry.get("size") or 0)
            digest = str(official_entry.get("sha256") or "").lower()
            expected_md5 = str(official_entry.get("md5") or "").lower()
        else:
            url = ports.upstream.official_file_url(official, relative_path)
            if not url:
                return {"ok": False, "message": msg("baseline.no_download_base_hint")}
            probe = ports.upstream.probe(url, timeout=_constants.OFFICIAL_TIMEOUT)
            if not probe.get("exists"):
                if probe.get("state") == "not_found":
                    return {"ok": False, "message": msg("baseline.not_in_official", relative=relative)}
                return {"ok": False, "message": probe.get("message") or msg("baseline.download_failed_plain", relative=relative)}
            expected_size = int(probe.get("size") or 0)
    # 2026-12-11（用户要求）：不再从本地 `files/` 副本还原 —— 一律按官方下载基址联网取，
    # 下载后仍用基线指纹校验（防串味/半截文件）。
    do_download = download or (lambda cfg, rel, **kw: download_official_file(
        ports, cfg, rel, **kw))
    got = do_download(config, relative_path, log=log,
                      expected_size=expected_size)
    if not got.get("ok"):
        return {"ok": False,
                "message": got.get("message") or msg("baseline.download_failed_plain",
                                                     relative=relative)}
    target = game / relative_path
    if digest:
        actual = _anchors.sha256(ports, target)
        if actual != digest:
            return {"ok": False,
                    "message": msg("baseline.digest_mismatch", relative=relative)}
    elif expected_md5:
        if _anchors.md5(ports, target) != expected_md5:
            return {"ok": False,
                    "message": msg("baseline.digest_mismatch", relative=relative)}
    _log(log, f"已从官方补回 {relative}（{ports.files.stat_size(target):,} B）")
    # ★ 2026-12-04（用户指出「EMC 改完之后你也没保存 md5」）：写回之后**把清单里这条的
    #   实际 mtime 同步过去**。
    if manifest is not None and entry is not None:
        try:
            entry["mtime"] = int(ports.files.stat_mtime(target))
            entry["restored_at"] = int(time.time())
            ports.files.write_json(_paths.manifest_path(config), manifest)
        except OSError as exc:
            _log(log, f"WARN 同步基线清单的 mtime 失败（不影响本次还原）: {exc}")
    return {"ok": True, "message": msg("baseline.restored_short", relative=relative),
            "path": str(target),
            "sha256": digest, "size": ports.files.stat_size(target),
            "mtime": int(ports.files.stat_mtime(target))}
