# SPDX-License-Identifier: AGPL-3.0-only
"""诊断相关的**路径推导**（接口层）：只做路径拼接与系统目录定位，不读不写。

⚠️ 会话 id 由用例层持有（`usecases/diag/state.py` 的 `SESSION_ID`），这里收一个参数，
避免"路径模块里藏运行期状态"——那样重置状态就得跨模块改。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .constants import MOD_CONFLICT_STATE_NAME


def logs_dir(config: Any) -> Path:
    return Path(config.runtime_path) / "logs"


def session_log_path(config: Any, session_id: str) -> Path:
    return logs_dir(config) / f"endfieldmodcontroller-{session_id}.log"


def daily_log_path(config: Any, day: str) -> Path:
    """`day` = `%Y%m%d`（由用例层取当前时间传给这里）。"""
    return logs_dir(config) / f"endfieldmodcontroller-{day}.log"


def launch_log_path(config: Any) -> Path:
    return Path(config.runtime_path) / "launch.log"


def mod_conflict_state_path(config: Any) -> Path:
    return Path(config.runtime_path) / MOD_CONFLICT_STATE_NAME


def runtime_path(config: Any) -> Path:
    return Path(config.runtime_path)


def loader_dir(config: Any) -> Path:
    """loader 目录：`migoto_loader` 的父目录，缺省 `runtime/migoto`。"""
    loader = getattr(config, "migoto_loader_path", None)
    return Path(loader).parent if loader else Path(config.runtime_path) / "migoto"


def config_path(config: Any) -> Path:
    return Path(getattr(config, "_config_path", "") or "")


def system_root() -> Path:
    return Path(os.environ.get("SystemRoot", r"C:\Windows"))


def system32() -> Path:
    return system_root() / "System32"


def driver_store() -> Path:
    return system32() / "DriverStore" / "FileRepository"


def temp_dir() -> Path | None:
    value = os.environ.get("TEMP") or os.environ.get("TMP")
    return Path(value) if value else None


def windir() -> Path:
    return Path(os.environ.get("WINDIR", r"C:\Windows"))


def env_value(name: str) -> str:
    return str(os.environ.get(name) or "")


def environ_items() -> list[tuple[str, str]]:
    """整个环境变量表（**过滤留给用例层**：哪些前缀算相关是判断）。"""
    return [(key, value) for key, value in os.environ.items()]


def is_windows() -> bool:
    return os.name == "nt"


def user_dirs() -> dict[str, Path | None]:
    """本机用户目录（profile / local / locallow / programdata）。"""
    profile = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    local = os.environ.get("LOCALAPPDATA")
    return {
        "profile": Path(profile) if profile else None,
        "local": Path(local) if local else None,
        "locallow": (Path(profile) / "AppData" / "LocalLow") if profile else None,
        "programdata": Path(os.environ.get("ProgramData") or r"C:\ProgramData"),
    }
