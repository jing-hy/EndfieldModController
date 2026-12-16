# SPDX-License-Identifier: AGPL-3.0-only
"""依赖报告：逐项 present/required/needed/status + 清单外未声明项（**判断，不碰 IO**）。

「这个 Mod 需要哪些依赖」是**库域查询**，经端口 `ports.library.required_dependency_names`
取用 —— 用例层不认识 `core`（否则领域被门面牵着走）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from . import models as _models
from . import paths as _paths
from . import ports as _ports


def dependency_report(ports: _ports.Ports, library_root: Path, mods: Iterable[Any],
                      manifest_path: Path) -> dict:
    manifest = _models.load_manifest(ports, manifest_path)
    required_names = set(ports.library.required_dependency_names(list(mods)))
    required_lower = {str(name).lower() for name in required_names}
    manifest_lower = {key.lower(): key for key in manifest}
    installed: dict[str, dict[str, Any]] = {}
    for key, spec in manifest.items():
        path = library_root / spec.install_dir
        present = _paths.install_dir_looks_valid(ports, path, spec.required_file)
        required = key.lower() in required_lower or spec.display.lower() in required_lower
        needed = required or spec.enabled
        installed[key] = {
            "display": spec.display,
            "path": str(path),
            "install_dir": spec.install_dir,
            "present": present,
            "required": required,
            "needed": needed,
            # 清单里停用且没被任何 Mod 需要的占位项（如 Orfix / Slotfix）：状态写「无需」，
            # 语气也必须是灰的（optional=true 才不标红、不计入「缺失组件」）。
            "optional": not needed,
            "status": "已安装" if present else ("缺失" if needed else "无需"),
            "version": spec.version,
            "enabled": spec.enabled,
            "source": spec.source,
        }
    unknown = [name for name in sorted(required_names) if name.lower() not in manifest_lower]
    return {
        "required": sorted(required_names),
        "manifest": installed,
        "unknown": unknown,
    }
