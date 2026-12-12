# SPDX-License-Identifier: AGPL-3.0-only
"""落位：来源 marker 的读写 + "rmtree 再解压/拷贝"这一步。

安全落点的**判据**与"在不在位"的判据都在用例层（`usecases/deps/paths.py`，纯判断）；
这里只做"已经给了安全目标目录，怎么把它填满"。
"""
from __future__ import annotations

import json
import shutil
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from . import archive as _archive
from . import constants as _constants


def is_dir(path: Path) -> bool:
    """目录在不在（只读查询；判断"要不要装"在 `usecases/deps/`）。"""
    return Path(path).is_dir()


def is_file(path: Path) -> bool:
    """文件在不在（只读查询）。"""
    return Path(path).is_file()


def marker_path(install_dir: Path) -> Path:
    return Path(install_dir) / _constants.SOURCE_MARKER_NAME


def read_marker(install_dir: Path) -> dict[str, Any]:
    """读来源 marker；不存在 / 坏了都返回空字典（判断退化成"不知道版本"，不抛）。"""
    marker = marker_path(install_dir)
    if not marker.is_file():
        return {}
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def write_marker(install_dir: Path, key: str, remote_version: str, source: str) -> None:
    payload = {
        "key": key,
        "remote_version": remote_version,
        "updated_at": int(time.time()),
        "source": source,
    }
    Path(install_dir).mkdir(parents=True, exist_ok=True)
    marker_path(install_dir).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def install_from_archive(archive: Path, install_dir: Path, *,
                         extract: bool = True, strip_root: bool = True) -> None:
    target = Path(install_dir)
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    if extract:
        _archive.extract_archive(Path(archive), target, strip_root=strip_root)
    else:
        shutil.copy2(Path(archive), target / Path(archive).name)

@contextmanager
def temporary(prefix: str) -> Iterator[Path]:
    """临时目录（下载 / 解包都在这里做，校验通过才替换目标）。"""
    with tempfile.TemporaryDirectory(prefix=prefix) as path:
        yield Path(path)
