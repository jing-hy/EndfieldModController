# SPDX-License-Identifier: AGPL-3.0-only
"""Activation planning and staging for the PoC.

The library is treated as read-only.  Selected mods are copied into a staging
``Mods`` directory before any INI patch is applied, so original downloads stay
untouched.

分层（2026-12-12 v2 重构 · 卡 #36）：
* 顺序 —— `usecases/activation/stage.py`（前置闸 → 扫 → 清 → 复制 → 记指纹 → 探针 →
  热键 → addon 底座 → 报告）；
* 判断 —— `usecases/activation/`（`guard` 安全闸、`dependency` 依赖去重、`active_set`
  生效集合、`manual` 手动 Mod 收编、`defaults` 默认档位、`cleanup` 只清自己的产物、
  `fingerprint` 双指纹）；
* 「怎么动手」—— `staging/`（目录复制与删除 / 原子写 / 廉价指纹 / 探针 / ini 原语）；
* 端口与组合根 —— `usecases/activation/ports.py` + `adapters/activation_ports.py`，本文件注入。

为什么这里还是按旧名 re-export：这是 `api` / `integrity` / `launcher` 与 10 个测试文件按
名字取用的**旧入口**，名字漂移会变成运行时 AttributeError。真正的实现在两个子包里，
**这个文件里不再有第二份编排**：凡是带顺序或判断的入口，一律 `_build_ports()` 注入后
转给 `usecases/activation/`；纯数据与纯文本函数直接 re-export 同一批对象（patch 与状态共享）。

⚠️「锁 Mod 热键」总开关 `HOTKEY_LOCK_ENABLED` 的**唯一来源仍是 `core`**，而且**不做值拷贝**
（曾经这里写的是"所有判断点一律现读 `core.HOTKEY_LOCK_ENABLED`"，原因见 `usecases/activation/
stage.py` 顶部那段注释）：判断点现在走 `ports.hotkeys.lock_enabled()`，适配器仍每次现读
`core.HOTKEY_LOCK_ENABLED` —— 所以把开关翻回 True 的复活测试照旧有效。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from .adapters.activation_ports import build_ports as _build_ports
from .staging import files as _files
from .staging import ini as _ini
from .usecases.activation import active_set as _active_set
from .usecases.activation import cleanup as _cleanup
from .usecases.activation import defaults as _defaults
from .usecases.activation import dependency as _dependency
from .usecases.activation import fingerprint as _fingerprint
from .usecases.activation import manual as _manual
from .usecases.activation import stage as _stage
from .usecases.activation.dependency import dependency_note
from .usecases.activation.guard import LibraryGuardError
from .usecases.activation.models import (  # noqa: F401
    CONTROLLER_OWNED_NAMES,
    MANAGED_DIR_NAME,
    ActivationReport,
)
from .usecases.activation.ports import log_line as _log  # noqa: F401 —— 旧私有名，调用方按 _log 取用

# 接口层原语（名字沿用拆包前，测试与调用方按旧名取用）
_dir_fingerprint = _files.dir_fingerprint
def _stage_fingerprint_path(staging_root: Path) -> Path:
    """指纹表的位置（推导在 usecases/activation/fingerprint.table_path 里，端口负责看目录）。"""
    return _fingerprint.table_path(_build_ports(), Path(staging_root))
_mod_signature = _ini.read_namespaces
_is_internal_dependency = _dependency._is_internal_dependency


def _installed_at(mod: Any) -> int:
    """「最后安装」的判据（实现与来历见 `staging/files.installed_at`）。"""
    return _build_ports().files.installed_at(Path(str(getattr(mod, "path", ""))))


def _same_mod(a: Path, b: Path) -> bool:
    """两个目录是不是同一个 Mod（判断在 `usecases/activation/manual.same_mod`）。"""
    return _manual.same_mod(_build_ports(), a, b)


def _read_stage_fingerprints(staging_root: Path) -> dict[str, str]:
    """上次 stage 时记下的 `{产物目录名: "源指纹|产物指纹"}`（见 `fingerprint`）。"""
    return _fingerprint.read_table(_build_ports(), Path(staging_root))


def _write_stage_fingerprints(staging_root: Path, table: dict[str, str]) -> None:
    _fingerprint.write_table(_build_ports(), Path(staging_root), table)


# ── 编排 wrapper：**组合根**在这里注入端口（顺序与判断在 usecases/activation，不在这）
def plan_dependencies(
    mods: Iterable[Any],
    keys: Iterable[str],
    *,
    prefer_internal: bool = True,
    skip_known_bad: bool = False,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """为每个"需要的依赖"挑**唯一一份**，其余记成"已屏蔽"。"""
    return _dependency.plan_dependencies(
        _build_ports(), mods, keys,
        prefer_internal=prefer_internal, skip_known_bad=skip_known_bad,
    )


def resolve_active_set(
    mods: Iterable[Any],
    selected_ids: Iterable[str] | None = None,
    *,
    allow_same_character: bool = False,
    prefer_internal_dependencies: bool = True,
    skip_known_bad_dependencies: bool = False,
) -> tuple[list[Any], ActivationReport]:
    """解析"最终要生效的 Mod 集合"。"""
    return _active_set.resolve_active_set(
        _build_ports(), mods, selected_ids,
        allow_same_character=allow_same_character,
        prefer_internal_dependencies=prefer_internal_dependencies,
        skip_known_bad_dependencies=skip_known_bad_dependencies,
    )


def find_manual_mods(staging_root: Path) -> list[Path]:
    """staging 里**不是控制器生成**的目录（= 用户手动放进去的 Mod）。"""
    return _manual.find_manual_mods(_build_ports(), Path(staging_root))


def import_manual_mods(config: Any, log: Any = None) -> dict[str, Any]:
    """把手工放进 Mods 目录的 Mod 同步进 Mod 库，并在 UI 里标记为已开启。"""
    return _manual.import_manual_mods(_build_ports(), config, log=log)


def apply_default_action_states(user_ini_path: Path, manifest: dict[str, Any]) -> None:
    """Seed a visible default for selected mods when the user has no saved state."""
    return _defaults.apply_default_action_states(_build_ports(), Path(user_ini_path), manifest)


def cleanup_staging(staging_root: Path, library_root: Path | None = None) -> list[str]:
    """删掉控制器自己在 staging 里的产物（manifest 记录的 + `MC_*` + probe）。"""
    return _cleanup.cleanup_staging(_build_ports(), Path(staging_root), library_root)


def _safe_target(staging_root: Path, mod: Any) -> Path:
    """兼容名：`MC_<分组>_<名字>` 的产物目录（判断在 `stage._safe_target`）。"""
    return _stage._safe_target(Path(staging_root), mod)


def _stage_empty(library_root: Path, staging_root: Path, runtime_dir: Path,
                 user_ini_path: Path | None = None) -> dict[str, Any]:
    """兼容名：空选集分支（判断在 `usecases/activation/cleanup.empty_selection`）。"""
    return _cleanup.empty_selection(
        _build_ports(), Path(library_root), Path(staging_root), Path(runtime_dir), user_ini_path)


def stage_and_prepare(
    library_root: Path,
    staging_root: Path,
    runtime_dir: Path,
    selected_ids: Iterable[str] | None = None,
    user_ini_path: Path | None = None,
    all_when_empty: bool = False,
    hotkey_takeover: bool = False,
    allow_same_character: bool = False,
    prefer_internal_dependencies: bool = True,
    eff_mods_dir: Path | None = None,
    eff_enabled: bool = True,
    log: Any = None,
) -> dict[str, Any]:
    """Plan, stage, patch and generate controller files for the selected mods.。

    ⚠ 关于「空列表」：显式传入的空列表 = "什么都不选"（只清空 staging 并生成空控制器）；
    要"全部激活"必须显式传 `all_when_empty=True`。判据与三次事故来历见
    `usecases/activation/stage.py` 的 docstring。
    """
    return _stage.stage_and_prepare(
        _build_ports(), library_root, staging_root, runtime_dir,
        selected_ids=selected_ids,
        user_ini_path=user_ini_path,
        all_when_empty=all_when_empty,
        hotkey_takeover=hotkey_takeover,
        allow_same_character=allow_same_character,
        prefer_internal_dependencies=prefer_internal_dependencies,
        eff_mods_dir=eff_mods_dir,
        eff_enabled=eff_enabled,
        log=log,
    )


__all__ = [
    "ActivationReport", "CONTROLLER_OWNED_NAMES", "LibraryGuardError", "MANAGED_DIR_NAME",
    "apply_default_action_states", "cleanup_staging", "dependency_note", "find_manual_mods",
    "import_manual_mods", "plan_dependencies", "resolve_active_set", "stage_and_prepare",
]
