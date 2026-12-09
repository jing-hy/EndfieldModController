# SPDX-License-Identifier: AGPL-3.0-only
"""日志清理：读尾、清空、按策略自动清理（"自动清理运行日志"2026-11-28 用户要求）。"""
from __future__ import annotations

import time
from typing import Any

from . import clocks
from .events import log_event
from .ports import Ports


def read_diagnostic_log(ports: Ports, config: Any, tail: int = 800) -> str:
    """给界面日志查看器：把最新的若干行按 会话 / 每日 / 启动 三份拼起来。"""
    candidates = [ports.paths.session_log_path(config),
                  ports.paths.daily_log_path(config, clocks.day()),
                  ports.paths.launch_log_path(config)]
    lines: list[str] = []
    for path in candidates:
        if not ports.files.is_file(path):
            continue
        lines.extend(ports.files.read_text(path).splitlines()[-max(1, int(tail)):])
    return "\n".join(lines[-max(1, int(tail)):])


def clear_logs(ports: Ports, config: Any) -> list[str]:
    """删掉启动日志与 logs 目录下的全部 §*.log§（"清空日志"按钮）。"""
    removed: list[str] = []
    targets = [ports.paths.launch_log_path(config)]
    targets.extend(ports.files.list_files(ports.paths.logs_dir(config), "*.log"))
    for path in targets:
        if ports.files.remove(path):
            removed.append(str(path))
    return removed


def auto_clear_logs(ports: Ports, config: Any, *, force: bool = False,
                    now: float | None = None) -> dict[str, Any]:
    """清理 §runtime\\logs§ 下超过保留天数的日志文件（启动时 / 「立即清理」共用）。

    * 开关 auto_clear_logs=False 且非 force ⇒ 跳过（force 给「立即清理」按钮用）；
    * 保留天数 log_retention_days：0 / 负数 ⇒ 不按时间清理；
    * 只删**文件**，保留目录结构与最近 N 天的日志；logs 之外的东西一律不碰。
    """
    if not force and not bool(getattr(config, "auto_clear_logs", True)):
        return {"ok": True, "skipped": "switch_off", "removed": []}
    try:
        days = int(getattr(config, "log_retention_days", 14) or 0)
    except (TypeError, ValueError):
        days = 14
    if days <= 0:
        return {"ok": True, "skipped": "no_limit", "removed": []}
    root = ports.paths.logs_dir(config)
    if not ports.files.is_dir(root):
        return {"ok": True, "skipped": "no_dir", "removed": []}
    cutoff = (time.time() if now is None else float(now)) - days * 86400
    removed, errors = ports.files.remove_older_than(root, cutoff)
    result: dict[str, Any] = {"ok": not errors, "removed": removed, "kept_days": days}
    if errors:
        result["errors"] = errors
    if removed:
        log_event(ports, config, f"运行日志清理：删除 {len(removed)} 个超过 {days} 天的旧日志",
                  category="ui")
    return result
