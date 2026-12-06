# SPDX-License-Identifier: AGPL-3.0-only
"""CrashSight 记录：区分 reportException 与 uploadCrash（只有后者是真崩溃）。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from ..config import AppConfig



def _crash_sight_lines(config: AppConfig, since: float | None = None, limit: int = 4) -> list[str]:
    """最近的 CrashSight 记录。

    `since`（游戏启动时间）用于**只统计本次运行期间**产生的记录 —— 否则历史崩溃
    记录会被算到本次头上，导致"正常退出也报异常"。
    """
    game_dir = None
    from .. import reshade_integration

    game_dir = reshade_integration.detect_game_dir(config)
    if game_dir is None:
        return []
    root = game_dir / "CrashSightLog"
    if not root.is_dir():
        return []
    files = sorted(root.glob("CrashSight.*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    out: list[str] = []
    for path in files:
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if since is not None and mtime < since:
            continue          # 本次游戏启动之前的记录，不算
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        interesting = [ln.strip() for ln in text.splitlines()
                       if "reportException" in ln or "uploadCrash" in ln or "Begin get access info" in ln]
        if interesting:
            out.append(f"{path.name}: " + " | ".join(interesting[:6]))
        if len(out) >= limit:
            break
    return out




def _crash_sight_upload_lines(config: AppConfig, since: float | None = None) -> list[str]:
    """本次运行期间真正**上传了崩溃转储**（`uploadCrash`）的 CrashSight 记录。

    这是「游戏到底崩没崩」的可靠判据（2026-09-27 实测确立）：

      * `reportException` —— 上报**被游戏捕获的异常**。终末地自己会反复打
        `[Error] [Scope] Failed to fallback to main scope : [ItemBag] Main`，
        CrashSight 把这些并不致命的异常一并上报，所以**每次运行都会出现**；
        拿它当崩溃信号，就会得出"每次正常退出都是异常退出"。
      * `uploadCrash` —— 真正**上传崩溃转储**，只有进程真的崩了才会有。

    实测对照（同一天同一个游戏）：
        真崩溃 18:13 / 18:16 → reportException ×6 **且** 有 uploadCrash；
        用户自己关窗口 18:21 / 18:25 → 只有 reportException，**没有** uploadCrash。
    """
    from .. import reshade_integration

    game_dir = reshade_integration.detect_game_dir(config)
    if game_dir is None:
        return []
    root = game_dir / "CrashSightLog"
    if not root.is_dir():
        return []
    out: list[str] = []
    for path in sorted(root.glob("CrashSight.*.log"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            if since is not None and path.stat().st_mtime < since:
                continue      # 本次游戏启动之前的上传，不算
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        hits = [ln.strip() for ln in text.splitlines() if "uploadCrash" in ln]
        if hits:
            out.append(f"{path.name}: " + " | ".join(hits[:3]))
    return out
