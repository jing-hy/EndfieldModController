# SPDX-License-Identifier: AGPL-3.0-only
"""事件与阶段：往会话/每日/启动日志写一行，以及启动阶段的系统信息与环境摘要。

顺序与判定都在本模块；"怎么追加一行"由端口 `files.append_line` 提供。
"""
from __future__ import annotations

import traceback
from typing import Any

from . import clocks, state
from .ports import Ports

#: 环境变量里"与本程序相关"的前缀（其余都是噪音，写进日志只会把现场淹掉）。
_ENV_PREFIXES = ("RESHADE", "ENDFIELDMODCONTROLLER", "XXMI", "EFMI")


def log_event(ports: Ports, config: Any, message: str, *, level: str = "INFO",
              category: str = "app", **fields: Any) -> None:
    """Append one diagnostic line to session/daily/legacy launch logs."""
    try:
        suffix = " | " + " ".join(f"{key}={value}" for key, value in fields.items()) if fields else ""
        line = f"{clocks.line_stamp()} [{level.upper():<5}] [{category}] {message}{suffix}"
        with state.LOG_LOCK:
            ports.files.append_line(ports.paths.daily_log_path(config, clocks.day()), line)
            ports.files.append_line(ports.paths.session_log_path(config), line)
            ports.files.append_line(ports.paths.launch_log_path(config), line)
    except Exception:  # noqa: BLE001 - diagnostics must never break launch
        return


def log_exception(ports: Ports, config: Any, message: str, exc: BaseException, *,
                  category: str = "error") -> None:
    log_event(ports, config, message, level="ERROR", category=category, error=repr(exc))
    try:
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        log_event(ports, config, "traceback:\n" + tb, level="ERROR", category=category)
    except Exception:  # noqa: BLE001
        pass


def log_ini_section(ports: Ports, config: Any, path: Any, section: str, *,
                    max_lines: int = 80) -> None:
    """把 ini 里某一段写成一行日志（读不到就什么也不写 —— 这是辅助信息，不是判据）。"""
    kept = ports.files.ini_section(path, section, max_lines=max_lines)
    if kept:
        name = str(path).replace("\\", "/").rsplit("/", 1)[-1]
        log_event(ports, config, f"{name} [{section}]", category="snapshot",
                  content="; ".join(kept))


def log_system_info(ports: Ports, config: Any) -> None:
    facts = ports.paths.system_facts()
    log_event(
        ports,
        config,
        "系统信息",
        category="diag",
        platform=facts.get("platform"),
        python=facts.get("python"),
        executable=facts.get("executable"),
        admin=bool(facts.get("admin")),
        pid=facts.get("pid"),
    )


def log_environment(ports: Ports, config: Any) -> None:
    for key, value in sorted(ports.paths.environ_items()):
        if key.upper().startswith(_ENV_PREFIXES):
            log_event(ports, config, "环境变量", category="diag", key=key, value=value)
    try:
        log_event(
            ports,
            config,
            "应用配置",
            category="diag",
            library=config.library_path,
            staging=config.staging_mods_path,
            runtime=config.runtime_path,
            controller=config.controller_dir,
            user_ini=config.user_ini_path,
            migoto_loader=config.migoto_loader_path,
            reshade_dll=config.reshade_dll_path,
            selected=",".join(str(item) for item in (config.selected_mods or [])),
        )
    except Exception as exc:  # noqa: BLE001
        log_exception(ports, config, "读取应用配置失败", exc, category="diag")


def begin_launch(ports: Ports, config: Any, mode: str, game_dir: Any = None) -> None:
    """一次启动的"开头"：横幅 + 系统信息 + 环境 + 运行时快照（顺序固定）。"""
    from . import snapshot as _snapshot

    log_event(ports, config, "=" * 20 + f" 启动流程开始 ({mode}) " + "=" * 20, category="launch")
    log_system_info(ports, config)
    log_environment(ports, config)
    _snapshot.log_runtime_snapshot(ports, config, game_dir=game_dir)
