# SPDX-License-Identifier: AGPL-3.0-only
"""Dependency inspection and update support.

The dependency manifest is a JSON file with entries such as:

{
  "RabbitFX": {
    "display": "RabbitFX",
    "kind": "dependency",
    "source": "gamebanana_mod",
    "gamebanana_id": 651557,
    "file_name_contains": "RabbitFX",
    "install_dir": "_deps/RabbitFX",
    "enabled": true
  },
  "MyLibrary": {
    "display": "MyLibrary",
    "source": "github_release",
    "repo": "owner/repo",
    "asset_pattern": ".zip",
    "install_dir": "_deps/MyLibrary"
  }
}

Only zip/tar archives are extracted with the standard library.  For rar/7z the
updater looks for a bundled or system 7-Zip executable and gives a clear error
if none is found.

分层（2026-12-12 v2 重构 · 卡 #43）：
* 顺序与判断 —— `usecases/deps/`（`plan` 单条要不要更新、`update` 单条编排、
  `batch` 批量重试、`missing` 挑缺失项、`report` 依赖报告、`paths` 安全落点判据）；
* 「怎么动手」—— `deps/`（`constants` 常量、`manifest` 读清单、`http` 下载原语、
  `cache_download` 缓存与下载、`tools_7z` 找解压器、`archive` 解包、`install_files` 落位、
  `upstream` 上游挑文件）；
* 端口与组合根 —— `usecases/deps/ports.py` + `adapters/deps_ports.py`，本文件注入。

为什么这里还是按旧名 re-export：这是 13 个生产模块与 10+ 个测试文件按名字取用的
**旧入口**（`_http_get` / `extract_archive` 更是全项目公共原语），名字漂移会变成
运行时 AttributeError。真正的实现在两个子包里。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Iterable

from .adapters.deps_ports import build_ports as _build_ports
from .deps import archive as _archive
from .deps import cache_download as _cache_download
from .deps import http as _http
from .deps import install_files as _install_files
from .deps import tools_7z as _tools_7z
from .deps import upstream as _upstream
from .deps.constants import (  # noqa: F401
    DEFAULT_TIMEOUT,
    MANIFEST_FILE_NAME,
    SOURCE_MARKER_NAME,
    USER_AGENT,
)
from .usecases.deps import batch as _batch
from .usecases.deps import missing as _missing
from .usecases.deps import models as _models
from .usecases.deps import paths as _paths
from .usecases.deps import report as _report
from .usecases.deps import update as _update
from .usecases.deps.batch import MAX_BATCH_RETRIES  # noqa: F401
from .usecases.deps.models import DependencySpec, UpdateResult  # noqa: F401

# ── 接口层原语（名字沿用拆包前，测试与调用方按旧名取用）：**同一个对象** ──────────
_sha256_file = _cache_download.sha256_file
_cache_dir = _cache_download.cache_dir
_download = _cache_download.download
_download_for_spec = _cache_download.download_for_spec
_latest_gamebanana_file = _upstream.latest_gamebanana_file
find_archive_tool = _tools_7z.find_archive_tool
extract_archive = _archive.extract_archive
_safe_install_dir = _paths.safe_install_dir
run_batch_with_retry = _batch.run_batch_with_retry


# ── 编排 wrapper：**组合根**在这里注入端口（顺序与判断在 usecases/deps，不在这）───
def _install_dir_looks_valid(install_dir: Path, required_file: str = "") -> bool:
    """上次装的那份还在位吗（判据在 `usecases/deps/paths.py`，看盘经 files 端口）。"""
    return _paths.install_dir_looks_valid(_build_ports(), Path(install_dir), required_file)


def load_manifest(path: Path) -> dict[str, DependencySpec]:
    """读清单 JSON 并转成依赖条目（判据在 `usecases/deps/models.py`）。"""
    return _models.load_manifest(_build_ports(), path)


def update_dependency(
    spec: DependencySpec,
    library_root: Path,
    *,
    dry_run: bool = False,
    chunk_callback: Callable[[int, int], None] | None = None,
) -> UpdateResult:
    return _update.update_dependency(_build_ports(), spec, library_root,
                                     dry_run=dry_run, chunk_callback=chunk_callback)


def update_all(
    manifest: dict[str, DependencySpec],
    library_root: Path,
    *,
    dry_run: bool = False,
    enabled_only: bool = True,
    progress: Callable[[int, int, str, str], None] | None = None,
    byte_progress: Callable[[int, int, str, int, int], None] | None = None,
    retries: int = MAX_BATCH_RETRIES,
) -> list[UpdateResult]:
    return _batch.update_all(_build_ports(), manifest, library_root,
                             dry_run=dry_run, enabled_only=enabled_only,
                             progress=progress, byte_progress=byte_progress, retries=retries)


def select_missing_dependencies(
    manifest: dict[str, DependencySpec],
    library_root: Path,
    required_names: Iterable[str],
) -> dict[str, DependencySpec]:
    return _missing.select_missing_dependencies(_build_ports(), manifest, library_root,
                                                required_names)


def dependency_report(library_root: Path, mods: Iterable[Any], manifest_path: Path) -> dict:
    """依赖页报告（「这个 Mod 需要哪些依赖」经端口 `library` 取用，用例层不认识 `core`）。"""
    return _report.dependency_report(_build_ports(), library_root, mods, manifest_path)


def install_from_archive(archive: Path, install_dir: Path, spec: DependencySpec) -> None:
    return _install_files.install_from_archive(
        archive, install_dir, extract=spec.extract, strip_root=spec.strip_root)


_fetch_json = _http.fetch_json
_http_get = _http.http_get
_http_get_legacy = _http.http_get_legacy


__all__ = [
    "DEFAULT_TIMEOUT", "DependencySpec", "MANIFEST_FILE_NAME", "MAX_BATCH_RETRIES",
    "SOURCE_MARKER_NAME", "USER_AGENT", "UpdateResult", "_cache_dir", "_download",
    "_download_for_spec", "_fetch_json", "_http_get", "_http_get_legacy",
    "_install_dir_looks_valid", "_latest_gamebanana_file", "_safe_install_dir",
    "_sha256_file", "dependency_report", "extract_archive", "find_archive_tool",
    "install_from_archive", "load_manifest", "run_batch_with_retry",
    "select_missing_dependencies", "update_all", "update_dependency",
]