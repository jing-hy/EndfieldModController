# SPDX-License-Identifier: AGPL-3.0-only
"""布局：游戏目录、工具目录、管理器 settings、插件数据根。

只回答"东西在哪"，不判断"要不要做"。游戏目录本身由 `reshade_integration` 探测
（这里只转一手，保持既有打桩点）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import constants as _constants


def game_dir(config: Any) -> Path | None:
    """用户实际在玩的游戏目录（与净化/基线同一口径）。"""
    from .. import reshade_integration

    return reshade_integration.detect_game_dir(config, prefer_actual=True)


def tool_dir(config: Any) -> Path | None:
    """乳摇工具目录（管理器 exe 所在那层）；没装就是 None。"""
    return getattr(config, "secondary_motion_tool_dir", None)


def manager_exe(config: Any) -> Path | None:
    return getattr(config, "secondary_motion_exe", None)


def manager_settings_path(tool: Any) -> Path:
    return Path(tool) / "settings.json"


def data_root_of_game(game: Any) -> Path:
    """插件**自己去读**的那个数据根：DLL 在 `<游戏目录>/plugin/sbm.dll` ⇒ 数据根 = 游戏目录。

    上游 `src/runtime/runtime_paths.h`：`RuntimePathsInit()` 把数据根写死成
    "sbm.dll 自身路径**上溯两级** + `SecondaryMotion`"（`<game root>/plugin/sbm.dll ->
    <game root>/SecondaryMotion/`）。所以 DLL 一旦被铺到游戏目录之外，插件就会去读
    别处的 `SecondaryMotion`，而管理器仍指向游戏目录 —— 两边分叉，插件随即 DISABLED_SAFE。
    """
    return Path(game)


def data_dir(game: Any) -> Path:
    """插件数据目录 = `<游戏目录>/SecondaryMotion`（与管理器同一份）。"""
    return data_root_of_game(game) / _constants.DATA_DIR_NAME


def plugin_target(game: Any) -> Path:
    """插件本体的唯一落点：`<游戏目录>/plugin/sbm.dll`。"""
    return Path(game) / _constants.PLUGIN_DIR / _constants.PLUGIN_NAME


def plugin_dir(game: Any) -> Path:
    return Path(game) / _constants.PLUGIN_DIR


def loader_owner(game: Any) -> str:
    """谁在提供 loader proxy（"sbm" / "poser" / ""）—— 只用于展示（不再由我们部署）。"""
    try:
        from .. import reshade_integration

        kind_fn = getattr(reshade_integration, "loader_kind", None)
        return kind_fn(Path(game) / _constants.PROXY_NAMES[0]) if callable(kind_fn) else ""
    except Exception:  # noqa: BLE001
        return ""


def runtime_status_path(game: Any) -> Path:
    return data_dir(game).joinpath(*_constants.RUNTIME_STATUS_REL)


def plugin_log_path(game: Any) -> Path:
    return plugin_dir(game) / _constants.LOG_NAME


def state_path(config: Any) -> Path:
    """注入结果的落盘位置（我们自己的状态）。"""
    return Path(config.runtime_path) / _constants.STATE_DIR / _constants.STATE_NAME


def version_file(tool: Any) -> Path:
    return Path(tool) / _constants.VERSION_FILE


__all__ = [
    "data_dir", "data_root_of_game", "game_dir", "loader_owner", "manager_exe",
    "manager_settings_path", "plugin_dir", "plugin_log_path", "plugin_target",
    "runtime_status_path", "state_path", "tool_dir", "version_file",
]
