# SPDX-License-Identifier: AGPL-3.0-only
"""打开路径的**放行判定**：只允许打开本程序自己的目录与游戏目录，且**不执行任何文件**。

动作（explorer /select、进入目录）在接口层 §reveal_target§；
这里决定"能不能打开、打不开怎么解释"。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...messages import msg
from .ports import Ports


def open_target(ports: Ports, config: Any, path: Any) -> dict[str, Any]:
    """在资源管理器里定位到指定文件/目录。

    ⚠️ 这个函数**曾经缺失**：§api.open_path_in_explorer()§ 与 §api.open_logs_dir()§ 一直在调
    §diagnostics.open_path(...)§，但模块里根本没有它 —— 于是崩溃弹窗上点"打开路径"必然报
    §AttributeError§（用户 2026-09-29 实测报的）。

    安全约束与 §api.open_path§ 保持一致（那条路径 2026-10-01 加固过）：
      * 只允许打开本程序自己的目录（runtime / 配置目录 / Mod 库）与游戏目录；
      * **不直接运行可执行文件** —— Windows 上 §os.startfile§ 对 exe/bat/lnk 是"执行"，
        页面一旦被注入脚本就是任意代码执行；这里一律走"定位/进入"那条路
        （文件用 §explorer "/select,<路径>"§ 定位，目录直接进入，不执行任何文件）。
    """
    try:
        target = ports.files.resolve(Path(path).expanduser())
    except OSError as exc:
        return {"ok": False, "message": msg("diag.reveal.resolve_failed", error=exc)}
    if not ports.files.exists(target):
        return {"ok": False, "message": msg("diag.reveal.not_found", target=target)}

    allowed = [Path(config.runtime_path), Path(config.base_dir), Path(config.library_path)]
    try:
        game_dir = ports.observe.detect_game_dir(config)
    except Exception:  # noqa: BLE001
        game_dir = None
    if game_dir is not None:
        allowed.append(Path(game_dir))
    if not any(ports.files.is_under(target, root) for root in allowed):
        return {"ok": False, "message": msg("diag.reveal.outside_allowed", target=target)}

    try:
        ok, note = ports.files.reveal_target(target)
    except OSError as exc:
        return {"ok": False, "message": msg("diag.reveal.open_failed", error=exc)}
    if not ok:
        return {"ok": False, "message": note}
    result: dict[str, Any] = {"ok": True, "path": str(target)}
    if note:
        result["message"] = note
    return result
