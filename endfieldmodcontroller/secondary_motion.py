# SPDX-License-Identifier: AGPL-3.0-only
"""SecondaryMotion（乳摇 / 次级运动）集成 —— **门面**（只做 re-export + 注入）。

分层（2026-12-12 卡 #37）：
* 顺序与判断 —— `usecases/sbm/`（deploy 唯一部署入口、inject 唯一注入顺序、remove 卸载护栏…）；
* 「怎么动手」—— `sbm/`（载荷 / 文件 / 布局 / 状态 / 注入 / 压缩包 / 进程）；
* 端口与组合根 —— `usecases/sbm/ports.py` + `adapters/sbm_ports.py`（打桩点包装是 `adapters/sbm_ports.py` 里的 `build_ports_with_hooks`）。

本卡行为变更（看代码前先知道）：只剩「控制器直接注入」一条路 —— 部署仍把 `sbm.dll` 放到
`<游戏目录>/plugin/sbm.dll`，注入 = 拉起 XXMI 之后后台等游戏进程 → 等 GameAssembly.dll →
远程线程 LoadLibraryW；不再铺 loader proxy、不再往 XXMI 注入库列乳摇；数据根回到游戏目录。
"""
from __future__ import annotations

import subprocess  # noqa: F401 —— 旧打桩点：测试 monkeypatch secondary_motion.subprocess.Popen
from pathlib import Path
from typing import Any, Callable

from .sbm import files as _files
from .sbm import layout as _layout
from .sbm import payload as _payload
from .sbm import state as _state
from .sbm.constants import DISABLED_SUFFIXES, PROXY_MAX_SIZE, PROXY_NAMES  # noqa: F401
from .adapters.sbm_ports import build_ports_with_hooks as _facade_build_ports
from .sbm_sources import PLUGIN_NAME  # noqa: F401 —— 与 sbm_sources 是同一个对象
from .usecases.sbm import data as _uc_data
from .usecases.sbm import deploy as _uc_deploy
from .usecases.sbm import inject as _uc_inject
from .usecases.sbm import manager as _uc_manager
from .usecases.sbm import pack as _uc_pack
from .usecases.sbm import remove as _uc_remove
from .usecases.sbm import status as _uc_status
from .usecases.sbm import version as _uc_version


# ── 既有打桩点 / 旧私有名（实现转调接口层；名字与签名都不许漂移）───────────
def game_dir(config: Any) -> Path | None:
    return _layout.game_dir(config)


def tool_dir(config: Any) -> Path | None:
    """公开版 `_tool_dir`（外部模块只该用这个；内部转调打桩点，保证 patch 旧名仍生效）。"""
    return _tool_dir(config)


def assets_root(config: Any = None) -> Path:
    """公开版 `_assets_root`（外部模块只该用这个；内部转调打桩点）。"""
    return _assets_root(config)


def _tool_dir(config: Any) -> Path | None:
    return _layout.tool_dir(config)


def _assets_root(config: Any = None) -> Path:
    base = getattr(config, "base_dir", None) if config is not None else None
    root = _payload.assets_root_of(base)
    return root if root is not None else Path(__file__).resolve().parents[1] / "assets"


def _source_candidates(config: Any) -> list[Path]:
    return _payload.candidates(_assets_root(config), _tool_dir(config))


def _pick(candidates: list[Path], *relative: str) -> Path | None:
    return _payload.pick_first(candidates, *relative)


def _same_file(left: Any, right: Any) -> bool:
    return _payload.same_content(left, right)


def _is_proxy(path: Any) -> bool:
    return _files.is_proxy(path)


def _version_from_name(name: str) -> str:
    return _uc_version.version_from_name(name)


def _tool_version(root: Any) -> str:
    return _state.read_version(root)


def _pack_version(tool_dir_: Any) -> str:
    return _state.pack_version(tool_dir_)


def _other_plugin_dlls(game: Any) -> list[str]:
    return _uc_status.other_plugin_dlls(_build_ports(), game)


def _extra_library_target(config: Any) -> Path | None:
    """旧名（读兼容）：`secondary_motion_dll` 有值就是 `<游戏目录>/plugin/sbm.dll`。

    本卡之后它只是一个"历史读数"，不再决定部署方式（部署永远走同一个落点）。
    """
    value = str(getattr(config, "secondary_motion_dll", "") or "").strip()
    if not value:
        return None
    game = _layout.game_dir(config)
    return _layout.plugin_target(game) if game is not None else None


def _plugin_data_root(config: Any, game: Any) -> Path:
    """旧名（读兼容）：插件数据根 = 游戏目录（上游按 DLL 上溯两级推导）。"""
    del config
    return _layout.data_dir(game).parent


def _download_official(config: Any, name: str,
                       log: Callable[[str], None] | None = None) -> dict[str, Any]:
    from .sbm import originals as _originals

    return _originals.download_official(config, name, log)


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def _build_ports() -> Any:
    return _facade_build_ports(assets_root=_assets_root, download_official=_download_official)


# ── 编排 wrapper（顺序与判断在 usecases/sbm，不在这）────────────────────────
def status(config: Any, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """工具 / 部署 / 注入 / 运行时状态（字段名全保留旧名；injected = 本次已注入）。"""
    del log
    return _uc_status.build(_build_ports(), config)


def ensure_injection(config: Any, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """唯一部署入口：管理器 settings + 插件本体 + 插件数据 + 管理器文件（幂等）。"""
    result = _uc_deploy.ensure_all(_build_ports(), config, log=log)
    result["injected"] = status(config)["injected"]
    return result


def start_injection(config: Any, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """拉起 XXMI 之后：后台等待 → 注入一次（不阻塞启动、失败只记日志）。"""
    return _uc_inject.start_injection(_build_ports(), config, log=log)


def inject_once(config: Any, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """游戏已经在跑时同步注入一次（自检用；不等进程、不睡眠）。"""
    return _uc_inject.inject_once_if_running(_build_ports(), config, log=log)


def remove_injection(config: Any, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """卸掉注入：只移除 plugin 下 sbm* 副本；历史 loader 只在没有别的插件时还原。"""
    return _uc_remove.remove(_build_ports(), config, log=log)


def describe(config: Any) -> dict[str, Any]:
    """把当前状态合成 `{ok, message, actions}`（三级文案；自检与界面共用同一份判定）。"""
    return _uc_status.describe(_build_ports(), config)


def ensure_manager_settings(config: Any) -> dict[str, Any]:
    """给乳摇管理器预写 settings.json（免掉"每次都要选游戏文件夹"）。"""
    return _uc_data.ensure_manager_settings(_build_ports(), config)


def launch_manager(config: Any) -> dict[str, Any]:
    """启动它原生的 Manager.exe（打开前先把插件数据补齐）。"""
    return _uc_manager.launch(_build_ports(), config)


def import_pack(config: Any, archive: Any,
                log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """用新的发布包（zip）更新工具本体，保留用户数据并写版本号。"""
    return _uc_pack.import_pack(_build_ports(), config, archive, log=log)


__all__ = [
    "DISABLED_SUFFIXES", "PLUGIN_NAME", "PROXY_MAX_SIZE", "PROXY_NAMES",
    "_assets_root", "_download_official", "_extra_library_target", "_is_proxy", "_log",
    "_other_plugin_dlls", "_pack_version", "_pick", "_plugin_data_root", "_same_file",
    "_source_candidates", "_tool_dir", "_tool_version", "_version_from_name",
    "assets_root", "describe", "ensure_injection", "ensure_manager_settings", "game_dir", "import_pack",
    "inject_once", "launch_manager", "remove_injection", "start_injection", "status",
    "tool_dir",
]
