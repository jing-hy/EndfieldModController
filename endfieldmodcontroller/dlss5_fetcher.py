# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 组件的**在线自动安装**（只覆盖有公开上游的那部分）—— 门面。

随包资产（`runtime_assets`）负责"没人发布过"的文件；这里负责"上游有 release
可以直接拉"的组件，让依赖页能一键安装、更新页能一键更新：

| key | 组件 | 上游 | 说明 |
| --- | --- | --- | --- |
| `reshade_base` | ReShade Addon 底座（`d3d12.dll`） | reshade.me | 官方只有安装器 exe，但它内嵌 ZIP，**用标准库 zipfile 直读 `ReShade64.dll`**，不需要 7z |
| `dlss5_feed` | `dlss5-feed.addon64` + `DLSS5_Feed.fx` | jlrouzies-fr/DLSS5-Feeder | 该 release 明确支持自动安装；缺了它 DLSS5 静默不工作 |
| `immersse` | `MartysMods_LAUNCHPAD.fx` 及其头文件/贴图 | martymcmodding/iMMERSE | 无 release，走 codeload 分支 zip；preset 要求 Launchpad 排在 DLSS5_Feed 之前 |

没有公开上游的组件（Endfield Enhancer 第一人称、ReShade 面板汉化、RenoDX-DLSS5
汉化版）不在本模块，它们和 DLSS 运行库一起**随包分发**（见 `runtime_assets`）。

所有下载都写到临时目录，校验后再替换，旧文件一律备份成 `*.bak-<时间戳>`。

分层（2026-12-06 v2 重构 · 卡 #44）：
* 顺序与判断 —— `usecases/dlss5/`（`install` 装什么按什么顺序、`versions` 比版本、
  `state` 判在位、`batch` 批量重试）；
* 「怎么动手」—— `dlss5/`（文件与 marker、压缩包、上游查询、取源、运行库落位）；
* 端口与组合根 —— `usecases/dlss5/ports.py` + `adapters/dlss5_ports.py`，本文件注入。

为什么这里还是按旧名 re-export：这是 5 个生产模块与 5 个测试文件按名字取用的
**旧入口**，名字漂移会变成运行时 AttributeError。真正的实现在两个子包里。
"""
from __future__ import annotations

from typing import Any, Callable

from .adapters.dlss5_ports import build_ports as _build_ports
from .dlss5 import archives as _archives
from .dlss5 import constants as _kd
from .dlss5 import files as _files
from .dlss5.constants import (  # noqa: F401
    DLSSNR_VARIANT_ARCH,
    DLSSNR_VARIANT_FOR_SM,
    DLSSNR_VARIANT_TAGS,
    FEEDER_REPO,
    IMMERSE_BRANCH,
    IMMERSE_REPO,
    MARKER_NAME,
    RESHADE_ASSET_URL,
    RESHADE_FALLBACK_VERSION,
    RESHADE_HOMEPAGE,
    RHI_REPO,
    USER_AGENT,
)
from .usecases.dlss5 import batch as _batch
from .usecases.dlss5 import catalog as _catalog
from .usecases.dlss5 import install as _install
from .usecases.dlss5 import plan as _plan
from .usecases.dlss5 import state as _state
from .usecases.dlss5 import versions as _versions
from .usecases.dlss5.catalog import Component, COMPONENTS  # noqa: F401

_BY_KEY = _catalog.BY_KEY
INSTALLERS = _install.INSTALLERS

# 接口层原语（名字沿用拆包前，测试与调用方按旧名取用）
read_marker = _files.read_marker
_write_marker = _files.write_marker
_marker_path = _files.marker_path
_write_atomic = _files.write_atomic
_stamp = _files.stamp
_unique_sibling = _files.unique_sibling
_members_by_basename = _archives.members_by_basename
_version_tuple = _plan.version_tuple
_pick_asset = _plan.pick_asset
_required_path = _catalog.required_path
dlssnr_variant_key = _catalog.variant_key


# ── 编排 wrapper：**组合根**在这里注入端口（顺序与判断在 usecases/dlss5，不在这）
def reshade_latest_version(log: Callable[[str], None] | None = None) -> str:
    """从 reshade.me 首页解析 Addon 安装器版本号（取不到退回内置基线）。"""
    return _build_ports().upstream.reshade_latest_version(log)


def component_report(config: Any) -> dict[str, dict[str, Any]]:
    """依赖页用：每个在线组件的在位状态。"""
    return _state.component_report(_build_ports(), config)


def _component_state(config: Any, component: Component) -> dict[str, Any]:
    """兼容名：单个组件的在位状态（判断在 `usecases/dlss5/state.py`）。"""
    return _state.component_state(_build_ports(), config, component)


def downloadable_file_names() -> set[str]:
    """**有公开上游、能联网下载补齐**的那些文件名（Lite 下为空）。"""
    return _state.downloadable_file_names(_build_ports())


def check_updates(config: Any, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """更新页用：查各组件最新版本（联网）。"""
    return _versions.check_updates(_build_ports(), config, log)


def install_reshade_base(config: Any, *, version: str = "",
                         log: Callable[[str], None] | None = None,
                         force: bool = False) -> dict[str, Any]:
    return _install.install_reshade_base(_build_ports(), config, version=version,
                                         log=log, force=force)


def install_dlss5_feed(config: Any, *, log: Callable[[str], None] | None = None,
                       force: bool = False) -> dict[str, Any]:
    return _install.install_dlss5_feed(_build_ports(), config, log=log, force=force)


def install_immersse(config: Any, *, log: Callable[[str], None] | None = None,
                     force: bool = False) -> dict[str, Any]:
    return _install.install_immersse(_build_ports(), config, log=log, force=force)


def install_dlssnr_variant(config: Any, variant: str = "rtx40", *,
                           log: Callable[[str], None] | None = None,
                           force: bool = False) -> dict[str, Any]:
    return _install.install_dlssnr_variant(_build_ports(), config, variant, log=log, force=force)


def dlssnr_variant_component(config: Any) -> Component | None:
    """按**本机显卡架构**给出"可选优化运行库"组件；这台机器用不上就返回 None。"""
    del config          # 旧签名保留（判断只看本机显卡，不看配置）
    return _catalog.dlssnr_variant_component(_build_ports())


def _dlssnr_variant_target(config: Any, variant: str) -> Any:
    """变体落点（`assets\\nvngx\\nvngx_dlssnr.<variant>.dll`）。"""
    return _catalog.variant_target(_build_ports(), config, variant)


def install(config: Any, key: str, *, log: Callable[[str], None] | None = None,
            force: bool = False) -> dict[str, Any]:
    """安装指定的单个 DLSS5 子组件。"""
    return _install.install(_build_ports(), config, key, log=log, force=force)


def ensure_all(config: Any, *, log: Callable[[str], None] | None = None,
               only_missing: bool = False, force: bool = False) -> list[dict[str, Any]]:
    """按顺序安装/更新所有在线组件（批量重试在 `usecases/dlss5/batch.py`）。"""
    return _batch.ensure_all(_build_ports(), config, log=log,
                             only_missing=only_missing, force=force)


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


__all__ = [
    "COMPONENTS", "Component", "DLSSNR_VARIANT_ARCH", "DLSSNR_VARIANT_FOR_SM",
    "DLSSNR_VARIANT_TAGS", "FEEDER_REPO", "IMMERSE_BRANCH", "IMMERSE_REPO",
    "INSTALLERS", "MARKER_NAME", "RESHADE_ASSET_URL", "RESHADE_FALLBACK_VERSION",
    "RESHADE_HOMEPAGE", "RHI_REPO", "USER_AGENT", "_BY_KEY", "_component_state",
    "_dlssnr_variant_target", "_log", "_marker_path", "_members_by_basename",
    "_pick_asset", "_required_path", "_stamp", "_unique_sibling", "_version_tuple",
    "_write_atomic", "_write_marker", "check_updates", "component_report",
    "dlssnr_variant_component", "dlssnr_variant_key", "downloadable_file_names",
    "ensure_all", "install", "install_dlss5_feed", "install_dlssnr_variant",
    "install_immersse", "install_reshade_base", "read_marker", "reshade_latest_version",
]
