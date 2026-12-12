# SPDX-License-Identifier: AGPL-3.0-only
"""按「这个 Mod 需要哪些依赖名」挑出**还没装**的那几项（纯选择，不下载）。"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Iterable

from . import models as _models
from . import paths as _paths
from . import ports as _ports


def select_missing_dependencies(
    ports: _ports.Ports,
    manifest: dict[str, _models.DependencySpec],
    library_root: Path,
    required_names: Iterable[str],
) -> dict[str, _models.DependencySpec]:
    """清单里 key / display 命中 `required_names`、且目标目录还不在位的那些（强制 enabled）。"""
    required = {str(name).lower() for name in required_names}
    selected: dict[str, _models.DependencySpec] = {}
    for key, spec in manifest.items():
        aliases = {key.lower(), spec.display.lower()}
        if not (aliases & required):
            continue
        if _paths.install_dir_looks_valid(
                ports, library_root / spec.install_dir, spec.required_file):
            continue
        selected[key] = replace(spec, enabled=True)
    return selected
