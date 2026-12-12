# SPDX-License-Identifier: AGPL-3.0-only
"""状态、诊断摘要与**启动前只读核对** —— 三者同一口径。

为什么合成一个文件：`status()`（设置页/诊断包）、`summary_lines()`（诊断包 summary.txt）、
`preflight()`（一键启动前）以前各写一遍"现在对不对"，改一处就有一处漏。
同一口径的含义是：**只看官方基线 + 游戏版本锚点**，不看本地副本（2026-12-04 起不再有副本）。

⚠️ **拿不到官方数据时状态是 `official_unknown`，任何调用方都不得据此判定"通过"**。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...config import AppConfig
from ...messages import msg

from . import anchors as _anchors
from . import official as _official
from . import paths as _paths
from . import ports as _ports

#: 日志回调：与既有模块的 `log=` 约定一致。
Log = Callable[[str], None] | None


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


def looks_like_our_proxy(ports: _ports.Ports, config: AppConfig, path: Path) -> str:
    """这份文件是不是"被塞进游戏目录的 proxy"？返回原因（空串 = 看着像正经模块）。

    三条判据（任一命中即不是原版）：
      ① 内容带 loader 标记（`[LOADER] started` / `[PROXY] plugins loaded via`）；
      ② sha256 命中**随包 proxy** 白名单；
      ③ 小于 200 KB 且不是我们已知的任何模块 —— 兜底（真 DLL 都是 MB 级）。
    """
    try:
        if not ports.files.is_file(path):
            return ""
    except OSError:
        return ""
    try:
        if ports.detect.loader_proxy_markers(path):
            return "loader-markers"
        if ports.detect.optiscaler(path):
            return "optiscaler"
    except Exception:  # noqa: BLE001
        pass
    digest = _anchors.sha256(ports, path)
    if digest and digest in ports.detect.bundled_proxy_hashes(config):
        return "bundled-proxy"
    try:
        if ports.files.stat_size(path) < 200_000:
            return "too-small"
    except OSError:
        return ""
    return ""


def classify(ports: _ports.Ports, config: AppConfig, game: Path, entry: dict[str, Any],
             official: dict[str, Any] | None) -> dict[str, Any]:
    """清单里这一条**现在**是什么状态（missing / proxy / same / different + 官方核对）。

    当前 `status()` 不再逐文件回报（本地副本已下线），这条判据留给按条目还原的路径用；
    它与 `preflight` 共用 `looks_like_our_proxy` 与 `compare_official`，口径不会分叉。
    """
    name = str(entry.get("relative") or "")
    path = game / name
    result: dict[str, Any] = {"relative": name, "baseline_sha256": entry.get("sha256") or "",
                              "baseline_size": int(entry.get("size") or 0)}
    if not ports.files.is_file(path):
        result["status"] = "missing"
    else:
        why = looks_like_our_proxy(ports, config, path)
        if why:
            result["status"] = "proxy"
            result["detail"] = why
        else:
            current = _anchors.sha256(ports, path)
            result["current_sha256"] = current
            result["current_size"] = ports.files.stat_size(path)
            result["status"] = "same" if current and current == entry.get("sha256") else "different"
    result["official"] = _official.compare_official(
        ports, name, path if ports.files.is_file(path) else None, official)
    return result


def status(ports: _ports.Ports, config: AppConfig) -> dict[str, Any]:
    """给 UI / 诊断包看的一眼状态（2026-12-04：只看**官方基线**，不再有本地副本）。"""
    game = _paths.game_dir(ports, config)
    official = _official.read_official(ports, config)
    current = _anchors.anchors(ports, game)
    expected = str((official or {}).get("anchors", {}).get("game_files_md5")
                   or (official or {}).get("game_files_md5") or "").lower()
    local_md5 = str((current.get("game_files") or {}).get("md5") or "").lower()
    match = bool(expected and local_md5 and expected == local_md5)
    version = str((official or {}).get("version") or "")
    result: dict[str, Any] = {
        "ok": True,
        "base_dir": str(_paths.base_dir(config)),
        "game_dir": str(game) if game else "",
        # 兼容旧字段名（前端 / 诊断包还在读 has_baseline）
        "has_baseline": bool(official),
        "has_official": bool(official),
        "official_version": version,
        "official_game_files_md5": expected,
        "local_game_files_md5": local_md5,
        "anchors_match": match,
        "captured_at": int((official or {}).get("captured_at") or 0),
        "anchors": current,
        "current_anchors": current,
        "official": {
            "present": bool(official),
            "source": (official or {}).get("source") or "none",
            "version": version,
            "files": len((official or {}).get("files") or []),
            "file_path": str((official or {}).get("file_path") or ""),
        },
        "legacy_backup": ports.files.is_dir(_paths.files_dir(config)),
        "files": [],
        "bytes": 0,
    }
    if not official:
        result["message"] = "还没有官方基线（点「获取官方基线」）"
    elif not local_md5:
        result["message"] = "读不到 game_files（游戏目录对吗？）"
    elif match:
        result["message"] = "与官方基线一致（版本 %s）" % (version or "?")
    else:
        result["message"] = "版本锚点与官方不一致（游戏更新过或被改过）"
    return result


def preflight(ports: _ports.Ports, config: AppConfig, *, log: Log = None) -> dict[str, Any]:
    """一键启动前的核对（**只读、绝不联网、不写任何文件**）。

    2026-12-04 改（用户拍板「不必从游戏里面搬了，直接去掉备份文件夹」）：
    不再采集/刷新本地文件副本，只回答一个问题 —— **游戏目录的版本锚点
    （`game_files` 的 md5）跟官方基线对不对得上**。

    判定表：
      * 没有游戏目录 → `no_game_dir`
      * 没有官方基线 → `official_unknown`（不阻断启动；提示去设置页「获取官方基线」）
      * 锚点一致 → `ok`
      * 锚点不一致 → `anchor_mismatch`（游戏更新过或被改；需要重新获取官方基线再核对）
      * 缺 md5 → `anchor_unknown`
    """
    game = _paths.game_dir(ports, config)
    if game is None:
        return {"ok": False, "state": "no_game_dir",
                "message": msg("common.game_dir_not_found"), "files": []}

    current = _anchors.anchors(ports, game)
    official = _official.read_official(ports, config)
    if not official:
        message = "还没有官方基线 —— 设置页点「获取官方基线」后才知道游戏文件是不是原版"
        _log(log, "WARN " + message)
        return {"ok": True, "state": "official_unknown", "message": message,
                "files": [], "anchors": current}

    expected = str((official.get("anchors") or {}).get("game_files_md5")
                   or official.get("game_files_md5") or "").lower()
    local_md5 = str((current.get("game_files") or {}).get("md5") or "").lower()
    version = str(official.get("version") or "")
    if not expected or not local_md5:
        return {"ok": True, "state": "anchor_unknown",
                "message": msg("baseline.anchor_md5_missing"),
                "files": [], "anchors": current, "official_version": version}
    if expected == local_md5:
        return {"ok": True, "state": "ok",
                "message": msg("baseline.anchors_match", version=version or "?"),
                "files": [], "anchors": current, "official_version": version}
    message = (f"游戏目录的版本锚点与官方基线不一致（本地 {local_md5[:8]}…，"
               f"官方 {expected[:8]}…）—— 游戏更新过，或文件被改过。"
               "去设置页点「获取官方基线」重新核对。")
    _log(log, "WARN " + message)
    return {"ok": False, "state": "anchor_mismatch", "message": message,
            "files": [], "anchors": current, "official_version": version}


def summary_lines(ports: _ports.Ports, config: AppConfig) -> list[str]:
    """诊断包 `summary.txt` 用的一小段（只读，不触发采集）。"""
    try:
        state = status(ports, config)
    except Exception as exc:  # noqa: BLE001
        return [f"  读取失败: {exc}"]
    if not state.get("has_baseline"):
        return [f"  基线: 还没有（目录 {state.get('base_dir')}）"]
    lines = [
        f"  基线: {state.get('base_dir')}（{len(state.get('files') or [])} 个文件，"
        f"{state.get('bytes', 0):,} B）",
        f"  与游戏目录: {state.get('message')}",
        f"  官方清单: {'已导入' if state['official']['present'] else '未导入（official_unknown）'}",
    ]
    for item in state.get("files") or []:
        official = (item.get("official") or {}).get("status") or "-"
        lines.append(f"    {item.get('relative')}: {item.get('status')}"
                     f"（官方核对 {official}）")
    return lines
