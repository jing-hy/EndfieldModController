# SPDX-License-Identifier: AGPL-3.0-only
"""把终末地本体恢复成「完全干净」，而且**先备份、随时可还原**。

为什么需要：这套方案会在游戏目录留下第三方加载器的痕迹 —— `d3dcompiler_47.dll` /
`vulkan-1.dll` 这类 proxy（会转发系统导出并把 `plugin/*.dll` 注入游戏进程）、
`plugin/` 里的 payload、插件写的日志与数据目录。只要这些还在，任何"游戏本体是否
正常"的对照测试都不成立（崩溃日志也会被它们污染）。

做法（**只移动，不删除**）：

1. **备份**：把所有要被移走的东西整体搬进 `runtime\\game_backup\\<时间戳>\\`，
   保持相对路径，并写 `manifest.json`（相对路径 / 大小 / sha256 / 分类 / proxy 还原信息）；
2. **净化**：移走 proxy → 用**可信的原版基线**把**真正的系统模块**放回去，这样官方启动器
   校验能过；再移走 plugin payload、插件日志、插件数据目录、ReShade 痕迹、DLSS5 专属运行库；
3. **还原**：`restore()` 按 manifest 原样搬回来，一步回到净化前的状态。

判定依据：**原版会不会有这个文件** —— 原版终末地目录里不会有 `plugin/`、
不会有覆盖系统 dll 的 proxy、不会有 `nvngx_dlssnr.dll`（DLSS5 专属）。

---

分层（2026-12-08 v2 重构 · 卡「#33 游戏目录审计与还原」）：

```text
usecases/gameclean/         顺序与判断（扫什么、算什么、先备份还是先移走）
        ↓ 只依赖
usecases/gameclean/ports.py 端口（Protocol）
        ↑ 实现
gameclean/                  怎么动手（名单 / 分类 / 备份目录名 / 文件与清单原语）
adapters/gameclean_ports.py 薄转发，零判断
本文件                      组合根：注入端口，其余全是转发
```

本文件是 **30 多个调用点与 12 个测试文件按名字取用的旧入口**：名字一漂就变成运行时
AttributeError，所以这里只做三件事 —— **re-export、注入端口、把旧签名对齐**。

⚠️ 两个打桩点是**接口层原语 / 组合根注入**，不是编排 wrapper：
* `_game_running`：测试按本模块属性打桩，`_ports()` 注入的就是它；
* `reshade_integration`：模块对象原样挂着，测试按它打 `detect_game_dir` 的桩
  （适配器在调用时才取属性，所以桩会生效）。
`audit` / `backup_and_clean` / `list_backups` 也是注入进去的，按本模块属性打桩同样生效。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

from . import reshade_integration  # noqa: F401 —— 旧入口/测试打桩点（模块属性原样挂着）
from .adapters.gameclean_ports import build_ports as _build_ports
from .gameclean import files as _files
from .gameclean.constants import (  # noqa: F401
    BACKUP_DIR_NAME,
    CATEGORY_LABELS,
    DLSS5_ONLY_LIBS,
    EFF_BACKUP_BASES,
    EFF_DATA_PATHS,
    EFF_USER_DATA_PATHS,
    GAME_BUNDLED_SYSTEM_MODULES,
    MANIFEST_NAME,
    NEW_NVNGX_SIZES,
    PLUGIN_DATA_DIRS,
    POSER_DATA_PATHS,
    RESHADE_MARKERS,
    USER_CONFIG_PATHS,
    USER_CONFIG_PATHS_LOWER,
    _GAME_BUNDLED_LOWER,
)
from .usecases.gameclean import backups as _backups
from .usecases.gameclean import clean as _clean
from .usecases.gameclean import paths as _paths
from .usecases.gameclean import prelaunch as _prelaunch
from .usecases.gameclean import restore as _restore
from .usecases.gameclean import rules as _rules
from .usecases.gameclean import scan as _scan
from .usecases.gameclean.models import Finding  # noqa: F401 —— 旧名字，调用方按它取用

#: 日志回调（与既有模块的 `log=` 约定一致）。
Log = Callable[[str], None] | None

#: 纯路径推导与纯判定（同一对象，patch 与状态共享才不会失真）。
backup_root = _paths.backup_root
_relative_label = _paths.relative_label
_normalize_relative = _paths.normalize_relative
_may_be_game_bundled = _rules.may_be_game_bundled
_sha256 = _files.sha256
_copy_tree = _files.copy_tree


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


def _stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


def _game_running(image: str = "Endfield.exe") -> bool:
    """游戏（或它的启动器进程）是不是正在跑 —— 冲突时才跳过清理，不抛异常。"""
    from . import diagnostics

    try:
        return bool(diagnostics._find_process_ids(image))
    except Exception:  # noqa: BLE001
        return False


def _ports():
    """组合根：注入一组端口。`game_running` 走**本模块的当前属性**，打桩才生效。"""
    return _build_ports(game_running=lambda: _game_running())


# ── 审计 ────────────────────────────────────────────────────────────────
def audit(config: Any, *, log: Log = None,
          include_user_data: bool = False) -> dict[str, Any]:
    """列出游戏目录里所有**原版不会有**的东西。"""
    return _scan.audit(_ports(), config, log=log, include_user_data=include_user_data)


def injection_snapshot(config: Any) -> set[str]:
    """游戏目录里**此刻**有哪些"原版不会有"的注入物 → 相对路径集合（不算哈希）。"""
    return _scan.injection_snapshot(_ports(), config)


def _candidate_snapshot_entry(relative: str) -> dict[str, Any] | None:
    """随包快照里这个位置在**官方 CDN 上**的结论（exists / size）；没有快照返回 None。

    快照由 scripts/check_official_candidates.py 在发版前联网刷新，运行时只读、不联网。
    快照坏了就退回"只按基线"的判定（判定在 `scan` 里）。
    """
    try:
        return _ports().baseline.candidate_snapshot_entry(relative)
    except Exception:  # noqa: BLE001
        return None


def _baseline_entry(config: Any, relative: str) -> dict[str, Any] | None:
    """基线里**这个相对路径**的条目（没有 = 基线没记录过它）。"""
    return _scan.baseline_entry(_ports(), config, relative)


def _matches_baseline(config: Any, path: Path, relative: str) -> bool:
    """这个文件的内容是不是**基线里记的那份原版**？（sha256 一致才算）"""
    return _scan.matches_baseline(_ports(), config, path, relative)


def _looks_like_reshade_payload(path: Path) -> bool:
    """内容级判定：这个 dll 是否真的是 ReShade / 我们的注入载荷（判不出返回 False）。"""
    return _scan.looks_like_reshade_payload(_ports(), path)


# ── 净化 ────────────────────────────────────────────────────────────────
def _move_finding(finding: Finding, files_dir: Path, log: Log,
                  entries: list[dict[str, Any]], moved: list[dict[str, Any]],
                  errors: list[str],
                  failed: list[dict[str, Any]] | None = None) -> bool:
    """把一条 finding **复制进备份区**、再从原位移走（只移动、不删除）。"""
    return _clean.move_finding(_ports(), finding, files_dir, log,
                               entries, moved, errors, failed)


def _restore_system_module(config: Any, game_dir: Path, relative: str,
                           log: Log) -> dict[str, Any] | None:
    """proxy 移走后，把**游戏原版**放回游戏目录（只认可信基线）。"""
    return _clean.restore_system_module(_ports(), config, game_dir, relative, log)


def backup_and_clean(
    config: Any,
    *,
    log: Log = None,
    dry_run: bool = False,
    include_plugin_data: bool = True,
    include_user_data: bool = False,
    preserve_enabled_plugins: bool = False,
    restore_modules: bool = True,
) -> dict[str, Any]:
    """先整体备份，再把游戏目录净化成原版状态（只移动，不删除）。"""
    scan_fn = (
        (lambda cfg, log=None: audit(cfg, log=log, include_user_data=True))
        if include_user_data
        else (lambda cfg, log=None: audit(cfg, log=log))
    )
    return _clean.backup_and_clean(
        _ports(), config, log=log, dry_run=dry_run,
        include_plugin_data=include_plugin_data,
        include_user_data=include_user_data,
        preserve_enabled_plugins=preserve_enabled_plugins,
        restore_modules=restore_modules,
        scan=scan_fn,
    )


_default_backup_and_clean = backup_and_clean


def quarantine_injector(
    config: Any,
    *,
    log: Log = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """把「会截获 NGX 的第三方注入器」（目前已知 = OptiScaler）**备份移走**。"""
    return _clean.quarantine_injector(_ports(), config, log=log, dry_run=dry_run)


def auto_clean_before_launch(config: Any, *, log: Log = None) -> dict[str, Any]:
    """一键启动前的自动净化（设置页开关 `clear_game_injections_on_launch`，**默认开**）。"""
    def _run_clean(cfg: Any, log: Log = None) -> dict[str, Any]:
        if backup_and_clean is _default_backup_and_clean:
            return backup_and_clean(
                cfg, log=log, preserve_enabled_plugins=True, restore_modules=False
            )
        return backup_and_clean(cfg, log=log)

    return _prelaunch.auto_clean_before_launch(
        _ports(), config, log=log,
        clean=_run_clean,
    )


# ── 备份与还原 ──────────────────────────────────────────────────────────
def list_backups(config: Any) -> list[dict[str, Any]]:
    """列出游戏目录备份（**最近的在最前**），并标出它是哪一类备份。"""
    return _backups.list_backups(_ports(), config)


def backup_files(
    config: Any,
    game_dir: Path,
    relatives: list[str],
    *,
    kind: str = "libs",
    note: str = "",
    log: Log = None,
) -> dict[str, Any]:
    """把游戏目录里指定的若干文件**备份进 `runtime\\game_backup\\<时间戳>\\`**（通用入口）。"""
    return _restore.backup_files(_ports(), config, game_dir, relatives,
                                 kind=kind, note=note, log=log)


def restore(config: Any, *, stamp: str = "", log: Log = None) -> dict[str, Any]:
    """按备份清单把游戏目录还原回去（**净化备份 或 运行库备份**）。"""
    return _restore.restore(_ports(), config, stamp=stamp, log=log,
                            backups=lambda cfg: list_backups(cfg))


__all__ = [
    "BACKUP_DIR_NAME", "CATEGORY_LABELS", "DLSS5_ONLY_LIBS", "Finding",
    "GAME_BUNDLED_SYSTEM_MODULES", "Log", "MANIFEST_NAME", "NEW_NVNGX_SIZES",
    "PLUGIN_DATA_DIRS", "POSER_DATA_PATHS", "RESHADE_MARKERS", "USER_CONFIG_PATHS",
    "USER_CONFIG_PATHS_LOWER", "_GAME_BUNDLED_LOWER", "_baseline_entry",
    "_candidate_snapshot_entry", "_copy_tree", "_game_running", "_log",
    "_looks_like_reshade_payload", "_matches_baseline", "_may_be_game_bundled",
    "_move_finding", "_normalize_relative", "_relative_label", "_restore_system_module",
    "_sha256", "_stamp", "audit", "auto_clean_before_launch", "backup_and_clean",
    "backup_files", "backup_root", "injection_snapshot", "list_backups",
    "quarantine_injector", "restore",
    "reshade_integration",
]
