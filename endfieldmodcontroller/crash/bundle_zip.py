# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃包落盘：唯一目录、打 zip、找最近一个包。"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any

from .. import fsutil
from ..config import AppConfig
from . import paths as _paths


def unique_dir(base: Path) -> Path:
    return fsutil.unique_sibling(base)


def ensure_dir(path: Path) -> None:
    """建好崩溃包目录（已存在也不报错）。"""
    Path(path).mkdir(parents=True, exist_ok=True)


def size_of(path: Path) -> int:
    """文件字节数；不存在 / 读不到 ⇒ 0（用例层据此判「要不要收进包里」）。"""
    try:
        return Path(path).stat().st_size
    except OSError:
        return 0


def make_zip(bundle_dir: Path, zip_path: Path) -> bool:
    try:
        shutil.make_archive(str(zip_path.with_suffix("")), "zip", bundle_dir)
    except Exception:  # noqa: BLE001
        return False
    return zip_path.is_file()


def latest_bundle(config: AppConfig) -> dict[str, Any]:
    """最近一个崩溃包（供前端弹窗）。"""
    root = _paths.bundles_root(config)
    if not root.is_dir():
        return {}
    zips = sorted(root.glob("crash-*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not zips:
        return {}
    latest = zips[0]
    cause: dict[str, Any] = {}
    cause_file = latest.with_suffix("") / "cause.json"
    if cause_file.is_file():
        try:
            loaded = json.loads(cause_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cause = loaded
        except (OSError, ValueError):
            cause = {}
    return {
        "zip": str(latest),
        "dir": str(latest.with_suffix("")),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(latest.stat().st_mtime)),
        "size_mb": round(latest.stat().st_size / 1048576, 2),
        "cause": cause,
    }
