# SPDX-License-Identifier: AGPL-3.0-only
"""单条依赖的更新编排：禁用/来源不支持 ⇒ 跳过；算安全落点；比对版本；下载、落位、写 marker。

顺序只写在这里 —— 「怎么下 / 怎么解 / 怎么落」都在端口后面。
"""
from __future__ import annotations

from pathlib import Path

from . import models as _models
from . import paths as _paths
from . import plan as _plan
from . import ports as _ports


def update_dependency(ports: _ports.Ports, spec: _models.DependencySpec, library_root: Path,
                      *, dry_run: bool = False,
                      chunk_callback: _ports.ChunkCallback = None) -> _models.UpdateResult:
    skip = _plan.skip_message(spec)
    if skip:
        return _models.UpdateResult(key=spec.key, status="skipped", message=skip)

    try:
        install_dir = _paths.safe_install_dir(library_root, spec.install_dir)
    except ValueError as exc:
        return _models.UpdateResult(key=spec.key, status="error", message=str(exc),
                                    path=str(spec.install_dir))

    previous_version = _plan.previous_version(ports.files.read_marker(install_dir))

    if dry_run:
        status = _plan.dry_run_status(ports.files.is_dir(install_dir))
        return _models.UpdateResult(key=spec.key, status=status, message="dry run",
                                    version=previous_version, path=str(install_dir))

    with ports.files.temporary("mc-dep-") as tmp:
        archive, remote_version = ports.packages.download_for_spec(
            spec, Path(tmp), chunk_callback=chunk_callback)
        still_valid = _paths.install_dir_looks_valid(
            ports, install_dir, spec.required_file)
        if _plan.is_up_to_date(previous_version, remote_version, still_valid):
            return _models.UpdateResult(key=spec.key, status="up_to_date",
                                        message="already current",
                                        version=previous_version, path=str(install_dir))
        ports.packages.install_from_archive(archive, install_dir,
                                            extract=spec.extract, strip_root=spec.strip_root)
        ports.files.write_marker(install_dir, spec.key, remote_version, spec.source)
        return _models.UpdateResult(
            key=spec.key,
            status="updated" if previous_version else "downloaded",
            message="installed",
            version=remote_version,
            path=str(install_dir),
        )
