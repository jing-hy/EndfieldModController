# SPDX-License-Identifier: AGPL-3.0-only
"""诊断日志文件的**读写与清理原语**（接口层）。

只做"怎么动手"：追加一行、整份读回、取尾部、按时间删旧文件。
要不要写、写哪几份、留几天，全在 `usecases/diag/`。
"""
from __future__ import annotations

from pathlib import Path


def append_line(path: Path, line: str) -> None:
    """追加一行（自动建父目录）。失败混在 OSError 里往上抛，由调用方决定吞不吞。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", errors="replace") as handle:
        handle.write(line.rstrip() + "\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", errors="replace")


def read_lines(path: Path) -> list[str]:
    """整份读回按行切分；读不到返回空表（诊断不能因为读日志失败就崩）。"""
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def read_tail_lines(path: Path, lines: int, *, default: int = 800) -> list[str]:
    """取最后 `lines` 行（`lines` 至少 1 行）。"""
    content = read_lines(path)
    return content[-max(1, int(lines or default)):]


def list_files(root: Path, pattern: str) -> list[Path]:
    """按 glob 列出文件（目录不存在返回空表，不抛）。"""
    try:
        return sorted(root.glob(pattern))
    except OSError:
        return []


def remove(path: Path) -> bool:
    """删一个文件；不存在或删不掉都返回 False（清理是尽力而为）。"""
    try:
        if path.is_file():
            path.unlink()
            return True
    except OSError:
        return False
    return False


def remove_older_than(root: Path, cutoff: float) -> tuple[list[str], list[str]]:
    """删 `root` 下 mtime 早于 `cutoff` 的文件，返回 `(删掉的相对路径, 错误)`。

    只删**文件**（符号链接跳过），目录结构与新文件一律不动。
    """
    removed: list[str] = []
    errors: list[str] = []
    try:
        candidates = sorted(root.rglob("*"))
    except OSError as exc:
        return [], [str(exc)]
    for path in candidates:
        try:
            if not path.is_file() or path.is_symlink():
                continue
            if path.stat().st_mtime >= cutoff:
                continue
            path.unlink()
            removed.append(path.relative_to(root).as_posix())
        except OSError as exc:
            errors.append(f"{path.name}: {exc}")
    return removed, errors
