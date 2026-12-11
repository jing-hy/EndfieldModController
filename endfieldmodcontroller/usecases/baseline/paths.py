# SPDX-License-Identifier: AGPL-3.0-only
"""基线路径：基线根 / 清单 / 官方清单 / 文件目录 / 游戏目录 / 受管模块。

**全项目同一口径**：门面、净化、诊断、自检都从这里取，别处不许再拼一遍
（拆包前这几条散在门面里，game_clean / diag / selfcheck 各自按自己的口径拼，
改一处就有一处漏）。纯推导，不碰磁盘 —— 只有 `game_dir` 要问一次接口层。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...baseline import constants as _constants
from ...config import AppConfig

from . import ports as _ports


def base_dir(config: AppConfig) -> Path:
    """基线根目录：`<数据根>\\game_original\\`（**不在清理白名单里**）。"""
    return Path(config.base_dir) / _constants.BASE_DIR_NAME


def manifest_path(config: AppConfig) -> Path:
    return base_dir(config) / _constants.MANIFEST_NAME


def official_path(config: AppConfig) -> Path:
    return base_dir(config) / _constants.OFFICIAL_NAME


def files_dir(config: AppConfig) -> Path:
    return base_dir(config) / _constants.FILES_DIR_NAME


def file_entry(config: AppConfig, entry: dict[str, Any]) -> Path:
    """清单条目在 `files\\` 下的落点（本地副本已下线，只剩这条老口径）。"""
    return files_dir(config) / str(entry.get("relative") or "")


def game_dir(ports: _ports.Ports, config: AppConfig) -> Path | None:
    """用户**实际在玩**的那份游戏目录（与 `game_clean.audit` 同一口径）。"""
    try:
        found = ports.detect.game_dir(config)
    except Exception:  # noqa: BLE001 —— 定位失败不该让调用方炸
        return None
    return Path(found) if found else None


def managed_modules(config: AppConfig) -> tuple[str, ...]:
    """本机当前要纳入基线的模块（默认两个 loader 底座）。"""
    modules = list(_constants.BASE_PROXY_MODULES)
    if bool(getattr(config, "deploy_new_nvngx", False)):
        modules.append(_constants.NVNGX_MODULE)
    return tuple(modules)
