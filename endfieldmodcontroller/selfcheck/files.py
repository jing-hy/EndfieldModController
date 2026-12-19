# SPDX-License-Identifier: AGPL-3.0-only
"""自检的**文件与解包原语**（接口层：怎么动手）。

分层（2026-12 卡 #26）：
* 顺序与判断 —— `usecases/selfcheck/`（这次要不要做、做完怎么说）；
* 「怎么动手」 —— 本包（磁盘原语、带备份的解压、素材来源枚举）；
* 端口与组合根 —— `usecases/selfcheck/ports.py` + `adapters/selfcheck_ports.py`。

设计约束（改这个文件前先读）：
* **零判断**：这里不决定"缺了要不要补"，只回答"磁盘上是什么、照做之后变成什么"；
* **签名与拆包前的 `initialize.py` 一一对应** —— 行为不变，便于对照与回滚。
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from typing import Any

from .constants import DLSS5_PLUGIN_GLOBS


def is_file(path: Any) -> bool:
    """文件在不在（读不了就当不在，不抛）。"""
    try:
        return Path(path).is_file()
    except OSError:
        return False


def is_dir(path: Any) -> bool:
    try:
        return Path(path).is_dir()
    except OSError:
        return False


def stat_size(path: Any) -> int:
    return Path(path).stat().st_size


def list_dir(path: Any) -> list[Path]:
    """目录里的直接子项（按名字排序，与调用方原来的 `sorted(...)` 一致）。"""
    return sorted(Path(path).iterdir())


def glob(directory: Any, pattern: str) -> list[Path]:
    return sorted(Path(directory).glob(pattern))


def rglob_files(directory: Any, pattern: str) -> list[Path]:
    return [p for p in Path(directory).rglob(pattern) if p.is_file()]


def read_text(path: Any, *, encoding: str = "utf-8", errors: str = "strict") -> str:
    return Path(path).read_text(encoding=encoding, errors=errors)


def read_bytes(path: Any) -> bytes:
    return Path(path).read_bytes()


def write_text(path: Any, text: str, *, encoding: str = "utf-8",
               newline: str | None = None) -> None:
    Path(path).write_text(text, encoding=encoding, newline=newline)


def mkdir(path: Any) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def copy(src: Any, dst: Any) -> None:
    """复制并保留时间戳（与拆包前统一的 `shutil.copy2` 一致）。"""
    shutil.copy2(src, dst)


def replace(src: Any, dst: Any) -> None:
    """原子改名（`Path.replace`）：同名文件被顶掉，不会先删再写。"""
    Path(src).replace(dst)


def save_config(config: Any) -> None:
    """配置落盘（写什么由 `AppConfig.save` 决定，这里只转发）。"""
    config.save()


def source_dirs(config: Any) -> list[Path]:
    """可用的素材来源目录（按优先级）。"""
    candidates: list[Path] = []
    if config.dlss5_source_dir:
        candidates.append(config.resolve_path(config.dlss5_source_dir))
    # 兜底来源一律在工作区内（不再硬编码外部素材路径）：
    # ① config.dlss5_source_dir（用户显式指定）② runtime\dlss5_backup（手动放的素材备份）
    # ③ runtime\backups\*（历史备份）
    candidates.append(config.runtime_path / "dlss5_backup")
    backups = config.runtime_path / "backups"
    if backups.is_dir():
        try:
            candidates.extend([d for d in backups.iterdir() if d.is_dir()])
        except OSError:
            pass
    # ④ **默认 DLSS5 目录**（`runtime\dlss5`）：用户把 `dlss5_dir` 改到别处之后，程序以前
    #    下载/展开的那一份还在这儿 —— 而"改过目录"恰恰是最容易缺组件的时候。
    candidates.append(config.runtime_path / "dlss5")
    # ⑤ **ReShade 的 base 目录**（`RESHADE_BASE_PATH_OVERRIDE` 的落点）
    candidates.append(config.reshade_runtime_path)
    # ⑥ **DLSS5 目录的上一级**：整合包常见的摆法就是"组件在父目录、游戏在子目录"
    #    （2026-10-04 反馈者那台：`E:\新建文件夹\d3d12.dll` + `E:\新建文件夹\Arknights Endfield\`，
    #    而他的 `dlss5_dir` 填的是那个子目录 ⇒ 以前只会报"缺失"，不会去上一级找）。
    parent = config.dlss5_path.parent
    if parent != config.dlss5_path:
        candidates.append(parent)
    # ⑦ 游戏目录（有人直接把组件铺在游戏目录里）
    game_exe = config.game_exe_path
    if game_exe is not None:
        candidates.append(game_exe.parent)
    result: list[Path] = []
    for candidate in candidates:
        try:
            if candidate.is_dir() and candidate not in result:
                result.append(candidate)
        except OSError:
            continue
    return result


def find_file(config: Any, name: str) -> Path | None:
    """在素材来源里找一个文件。"""
    target = config.dlss5_path / name
    for directory in source_dirs(config):
        candidate = directory / name
        if candidate.is_file() and candidate != target:
            return candidate
    return None


def find_plugin(config: Any) -> Path | None:
    for pattern in DLSS5_PLUGIN_GLOBS:
        found = list(config.dlss5_path.glob(pattern))
        if found:
            return found[0]
    if not getattr(config, "dlss5_addon_enabled", True):
        disabled_dir = config.dlss5_path / "_disabled"
        for pattern in DLSS5_PLUGIN_GLOBS:
            found = list(disabled_dir.glob(pattern))
            if found:
                return found[0]
    for directory in source_dirs(config):
        for pattern in DLSS5_PLUGIN_GLOBS:
            found = list(directory.glob(pattern))
            if found:
                return found[0]
    return None


def extractall_with_backup(archive: zipfile.ZipFile, dest: Path) -> list[str]:
    """把 zip 解到 `dest`，**但同名文件先留一份 `.mc.bak`**（2026-10-04 修的 U6）。

    为什么：`extractall` 会**无条件覆盖**同名文件 —— 而随包资产包里恰好有
    `ReShade.ini` 与 `d3d12.dll`（用户可能手改过、或换过别的版本）。
    这**不是** zip-slip（Python 自己会剔除 `..` 与绝对路径），而是"覆盖无备份 ⇒ 回不去"。
    备份只留第一份（最早那份才代表"我们动手之前"）。
    """
    from .. import fsutil

    backed: list[str] = []
    for info in archive.infolist():
        if info.is_dir():
            continue
        target = fsutil.safe_join(dest, info.filename)
        if target is None or not target.is_file():
            continue
        backup = target.with_name(target.name + ".mc.bak")
        if backup.is_file():
            continue
        try:
            shutil.copy2(target, backup)
            backed.append(str(backup))
        except OSError:
            continue
    archive.extractall(dest)
    return backed


def extract_zip_with_backup(source: Path, dest: Path) -> list[str]:
    """打开 zip 再解（调用方只关心"解完了、同名文件备份了哪些"）。"""
    with zipfile.ZipFile(source) as archive:
        return extractall_with_backup(archive, dest)
