# SPDX-License-Identifier: AGPL-3.0-only
"""基线文件与清单的**动手侧**：读写、哈希、复制、旧基线轮转。

两条清单都只由用例层决定「写什么」，这里只提供原语：
* `<数据根>\\game_original\\manifest.json` —— 采集那一刻的指纹（size / sha256 / mtime）；
* `<数据根>\\game_original\\official.json` —— 官方版本信息（版本锚点 / 单文件基址）。

⚠️ 一律用**模块属性调用**（`fsutil.read_json` / `fsutil.sha256_file`）：
测试按这些名字打桩时才生效（与拆包前 `game_original._sha256` 的口径一致）。
"""
from __future__ import annotations

import hashlib
import shutil
import time
from pathlib import Path
from typing import Any, Callable

from .. import fsutil
from . import constants as _constants

#: 日志回调：与既有模块的 `log=` 约定一致。
Log = Callable[[str], None] | None


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


def is_file(path: Path) -> bool:
    return Path(path).is_file()


def is_dir(path: Path) -> bool:
    return Path(path).is_dir()


def read_json(path: Path) -> dict[str, Any]:
    """读一个 JSON 对象（**读不到 / 坏了 / 不是对象**一律 `{}`，绝不抛）。"""
    return fsutil.read_json(Path(path))


def write_json(path: Path, data: dict[str, Any]) -> None:
    """原子写 JSON（临时文件 + `os.replace`）；失败**抛 OSError**，由调用方决定。"""
    fsutil.write_json(Path(path), data)


def read_text_tolerant(path: Path) -> str:
    """读文本，**容忍 BOM 与旧编码**（GBK 的官方清单也要能导入）。"""
    return fsutil.read_text_tolerant(Path(path))


def sha256(path: Path) -> str:
    """文件内容指纹（**判"是不是同一份"只认它**，大小只做快速筛）。"""
    return fsutil.sha256_file(Path(path))


def md5(path: Path) -> str:
    """与官方启动器的 `game_files_md5` 同一种算法。"""
    digest = hashlib.md5()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stat_size(path: Path) -> int:
    return Path(path).stat().st_size


def stat_mtime(path: Path) -> float:
    return Path(path).stat().st_mtime


def mkdir(path: Path) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def rmtree(path: Path) -> None:
    shutil.rmtree(Path(path))


def copy2(src: Path, dst: Path) -> None:
    shutil.copy2(Path(src), Path(dst))


def copytree(src: Path, dst: Path) -> None:
    shutil.copytree(Path(src), Path(dst), dirs_exist_ok=True)


def unlink(path: Path) -> None:
    Path(path).unlink()


def replace(src: Path, dst: Path) -> None:
    """**原子替换**（下载先落临时文件，校验通过才一次到位）。"""
    Path(src).replace(Path(dst))


def rotate_prev(root: Path) -> None:
    """刷新基线前把旧的一份整份移到 `_prev\\<stamp>\\`（只留最近一份）。"""
    root = Path(root)
    prev_root = root / _constants.PREV_DIR_NAME
    try:
        if prev_root.is_dir():
            shutil.rmtree(prev_root)
    except OSError:
        pass
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = prev_root / stamp
    try:
        target.mkdir(parents=True, exist_ok=True)
        for name in (_constants.MANIFEST_NAME, _constants.FILES_DIR_NAME):
            source = root / name
            if source.is_file():
                shutil.copy2(source, target / name)
            elif source.is_dir():
                shutil.copytree(source, target / name, dirs_exist_ok=True)
    except OSError as exc:  # 回退副本失败不该拦住基线刷新
        _log(None, f"WARN 基线回退副本失败（不影响本次刷新）: {exc}")
