# SPDX-License-Identifier: AGPL-3.0-only
"""文件与清单的**动手侧**：读、写、复制、改名、删、列目录、算指纹。

这一层只做"把这件事做掉"，**不判断该不该做**：

* 要不要备份、备份叫什么名字、失败了怎么算 —— 全在 `usecases/reshade/`；
* 这里只提供与拆包前**逐字一致**的行为（`shutil.copy2` 保留时间戳、
  `Path.rename` 保留原语义、`fsutil.read_json` 读不到返回 `{}` 不抛）。

为什么 `read_json` / `write_json` 也在这里：四份清单（集成文件 / 安全模式 /
dxgi 交换 / 全局 ReShade / 注入清理）共用一套"读不到就当没有、写坏了就抛 OSError"
的语义，散在领域里就会各自漂移（2026-10-04 那份审计里，三份清单的读写就是
逐字节相同却各写一遍，结果只有一处修了原子写）。
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any


def _p(path: Any) -> Path:
    return path if isinstance(path, Path) else Path(path)


def is_file(path: Any) -> bool:
    return _p(path).is_file()


def is_dir(path: Any) -> bool:
    return _p(path).is_dir()


def exists(path: Any) -> bool:
    return _p(path).exists()


def read_text(path: Any, *, encoding: str = "utf-8", errors: str = "strict") -> str:
    return _p(path).read_text(encoding=encoding, errors=errors)


def read_bytes(path: Any) -> bytes:
    return _p(path).read_bytes()


def read_head(path: Any, limit: int) -> bytes:
    """只读文件头 `limit` 字节（判"这 DLL 是谁的"时不必整份读进来）。"""
    with open(_p(path), "rb") as handle:
        return handle.read(limit)


def read_tail(path: Any, limit: int) -> bytes:
    """只读文件**末尾** `limit` 字节（比整份读更省；日志可能长到几十 MB）。

    小文件整份读，与拆包前的 `if size > 262_144: handle.seek(size - 262_144)` 等价。
    """
    target = _p(path)
    size = target.stat().st_size
    with target.open("rb") as handle:
        if size > limit:
            handle.seek(size - limit)
        return handle.read()


def write_text(path: Any, text: str, *, encoding: str = "utf-8",
               newline: str | None = None) -> None:
    _p(path).write_text(text, encoding=encoding, newline=newline)


def copy(src: Any, dst: Any) -> None:
    shutil.copy2(_p(src), _p(dst))


def rename(src: Any, dst: Any) -> None:
    _p(src).rename(_p(dst))


def unlink(path: Any) -> None:
    _p(path).unlink()


def mkdir(path: Any, *, parents: bool = True, exist_ok: bool = True) -> None:
    _p(path).mkdir(parents=parents, exist_ok=exist_ok)


def list_dir(path: Any) -> list[Path]:
    """目录下的直接子项（**已排序** —— 原实现每个调用点都自己 `sorted()` 一遍）。"""
    return sorted(_p(path).iterdir())


def glob(directory: Any, pattern: str) -> list[Path]:
    return sorted(_p(directory).glob(pattern))


def stat_size(path: Any) -> int:
    return _p(path).stat().st_size


def resolve(path: Any) -> Path:
    return _p(path).resolve()


def sha256(path: Any) -> str:
    from .. import fsutil

    return fsutil.sha256_file(_p(path))


def unique_sibling(path: Any) -> Path:
    """不覆盖已有文件的相邻名（备份只增不删，收敛到 `fsutil.unique_sibling`）。"""
    from .. import fsutil

    return fsutil.unique_sibling(_p(path))


def read_json(path: Any) -> dict[str, Any]:
    """读清单：读不到 / 坏了 / 不是对象一律 `{}`（与 `fsutil.read_json` 同语义）。"""
    from .. import fsutil

    return fsutil.read_json(_p(path))


def write_json(path: Any, payload: dict[str, Any]) -> None:
    """原子写清单（临时文件 + `os.replace`）；失败抛 `OSError`，由调用方决定后果。"""
    from .. import fsutil

    fsutil.write_json(_p(path), payload)
