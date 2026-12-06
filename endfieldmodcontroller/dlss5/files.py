# SPDX-License-Identifier: AGPL-3.0-only
"""文件与 marker 的**动手侧**：原子写、同内容免写、旧文件备份、marker 读写。

marker（`runtime\\dlss5\\.endfieldmodcontroller_components.json`）记录「各组件装到哪个
版本」，用来判断「是否已是最新」—— 它坏了只是判断退化成「不知道」，不该让安装失败，
所以读写一律吞 `OSError`（与拆包前一致）。
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

from ..config import AppConfig
from . import constants as _constants


def stamp() -> str:
    """备份用的时间戳，**精确到毫秒**：只到秒时同一秒内的两次写入会互相覆盖。"""
    return time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}"


def unique_sibling(path: Path) -> Path:
    """目标已存在时换一个名字（备份只增不删）。

    ⚠️ 实现收敛到 `fsutil.unique_sibling`（2026-10-04）：这里原先是同一套逻辑的第二份
    （上限还不同 —— 这里 100、fsutil 1000），"改了备份命名规则只改一处"迟早出事。
    """
    from .. import fsutil

    return fsutil.unique_sibling(path)


def marker_path(config: AppConfig) -> Path:
    return config.dlss5_path / _constants.MARKER_NAME


def read_marker(config: AppConfig) -> dict[str, Any]:
    path = marker_path(config)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def write_marker(config: AppConfig, key: str, version: str,
                 extra: dict[str, Any] | None = None) -> None:
    data = read_marker(config)
    entry = {"version": version, "installed_at": int(time.time())}
    if extra:
        entry.update(extra)
    data[key] = entry
    try:
        config.dlss5_path.mkdir(parents=True, exist_ok=True)
        marker_path(config).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    except OSError:
        pass


def is_file(path: Path) -> bool:
    return Path(path).is_file()


def staging_path(target: Path) -> Path:
    """同目录的暂存名（写完整、校验通过后才一次 `replace` 到位）。"""
    target = Path(target)
    return target.with_name(target.name + f".mc-tmp-{os.getpid()}")


@contextmanager
def temporary(prefix: str) -> Iterator[Path]:
    """临时目录（下载/解包都在这里做，校验通过才替换目标）。"""
    with tempfile.TemporaryDirectory(prefix=prefix) as path:
        yield Path(path)


def write_atomic(target: Path, data: bytes, *, log: Callable[[str], None] | None = None,
                 backup: bool = True) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file():
        try:
            if target.read_bytes() == data:
                return          # 内容一致：既不写也不备份，免得每次安装堆一堆 .bak
        except OSError:
            pass
    if backup and target.is_file():
        shutil.copy2(target, unique_sibling(target.with_name(target.name + f".bak-{stamp()}")))
    tmp = target.with_name(target.name + f".mc-tmp-{os.getpid()}")
    tmp.write_bytes(data)
    tmp.replace(target)
    if log:
        log(f"写入 {target}")
