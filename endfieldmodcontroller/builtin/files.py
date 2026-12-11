# SPDX-License-Identifier: AGPL-3.0-only
"""文件与 marker 的**动手侧**：原子写、同内容免写、用户配置快照与还原、临时目录、哈希。

marker（`runtime\\builtin\\XXMI\\.endfieldmodcontroller_builtin.json`）记录「这份组件装到哪个
版本」，用来判断「是否已是最新」—— 它坏了只是判断退化成「不知道」，不该让安装失败，
所以读取一律吞 `OSError` / `JSONDecodeError`（与拆包前一致）。
"""
from __future__ import annotations

import json
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .. import fsutil
from . import constants as _constants


def marker_path(root: Path) -> Path:
    return Path(root) / _constants.MARKER_NAME


def read_marker(root: Path) -> dict:
    marker = marker_path(root)
    if not marker.is_file():
        return {}
    try:
        return json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def write_marker(root: Path, data: dict) -> None:
    Path(root).mkdir(parents=True, exist_ok=True)
    fsutil.write_text_atomic(
        marker_path(root),
        json.dumps(data, ensure_ascii=False, indent=2),
        newline="\n",
    )


def is_file(path: Path) -> bool:
    return Path(path).is_file()


def is_dir(path: Path) -> bool:
    return Path(path).is_dir()


def files_under(root: Path) -> list[Path]:
    """`root` 下**全部文件**（递归；解压出来的暂存树用它遍历）。

    ⚠️ 用生成器 + 列表化（而不是 `sorted`）：上游包的条目顺序不影响结果，
    排序只在调用方需要稳定输出时才做。
    """
    return [item for item in Path(root).rglob("*") if item.is_file()]


def read_bytes(path: Path) -> bytes:
    return Path(path).read_bytes()


def file_size(path: Path) -> int:
    return Path(path).stat().st_size


def write_bytes_atomic(path: Path, data: bytes) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fsutil.write_bytes_atomic(Path(path), data)


def same_content(left: Path, right: Path) -> bool:
    """两个文件是否同样大小 + 同样内容（先比大小，省掉大文件的哈希开销）。"""
    try:
        if Path(left).stat().st_size != Path(right).stat().st_size:
            return False
        return Path(left).read_bytes() == Path(right).read_bytes()
    except OSError:
        return False


def sha256_file(path: Path) -> str:
    return fsutil.sha256_file(Path(path))


def snapshot_files(root: Path, names: tuple[str, ...]) -> dict[str, bytes]:
    """把 XXMI 根目录下的**用户配置**读进内存（更新前后原样写回）。

    便携包带的是出厂默认配置（空的 `game_folder`、旧签名），一旦覆盖上去，用户配好的
    游戏路径与注入设置就没了 —— 那比"更新不了"更难受。所以更新外部那份时把它读出来、
    解压完再写回（内容没变就不写，避免无谓改动文件时间）。
    """
    saved: dict[str, bytes] = {}
    for name in names:
        path = Path(root) / name
        try:
            if path.is_file():
                saved[name] = path.read_bytes()
        except OSError:
            continue
    return saved


def restore_files(root: Path, saved: dict[str, bytes]) -> list[str]:
    """把快照原样写回；**内容没变就不写**（避免无谓改动文件时间）。返回真的写回了哪些。"""
    restored: list[str] = []
    for name, data in saved.items():
        target = Path(root) / name
        try:
            if not target.is_file() or target.read_bytes() != data:
                fsutil.write_bytes_atomic(target, data)
                restored.append(name)
        except OSError:
            continue
    return restored


@contextmanager
def temporary(prefix: str) -> Iterator[Path]:
    """临时目录（下载 / 解包都在这里做，校验通过才替换目标）。"""
    with tempfile.TemporaryDirectory(prefix=prefix) as path:
        yield Path(path)


def library_conflict(library_root: Any, target: Any) -> str:
    """目标路径与 Mod 库的关系（`""` = 安全；否则是危险原因）。

    判据本身在 `fsutil`（用户 2026-10-01 定的"任何情况都不动 Mod 库"那条硬规则），
    这里只是把它接到端口上 —— **不许在别的模块再写第二份判据**。
    """
    return fsutil.library_conflict(library_root, target)
