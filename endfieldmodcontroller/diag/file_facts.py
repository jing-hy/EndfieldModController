# SPDX-License-Identifier: AGPL-3.0-only
"""文件事实（接口层）：大小 / 时间 / 哈希 / 尾部读 / 目录清单 / ini 段截取。

⚠️ 这里只提供"看到的事实"，**怎么排版、要不要下结论**在 `usecases/diag/`。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def is_file(path: Path) -> bool:
    try:
        return Path(path).is_file()
    except OSError:
        return False


def is_dir(path: Path) -> bool:
    try:
        return Path(path).is_dir()
    except OSError:
        return False


def exists(path: Path) -> bool:
    try:
        return Path(path).exists()
    except OSError:
        return False


def ensure_dir(path: Path) -> None:
    """建出目录（含父级；已存在不算错）—— 「怎么建」的唯一实现。"""
    Path(path).mkdir(parents=True, exist_ok=True)


def size(path: Path) -> int:
    try:
        return Path(path).stat().st_size
    except OSError:
        return 0


def mtime(path: Path) -> float:
    try:
        return Path(path).stat().st_mtime
    except OSError:
        return 0.0


def stat_of(path: Path) -> dict[str, Any] | None:
    """`{"size": int, "mtime": float}`；读不到返回 None。"""
    try:
        info = Path(path).stat()
    except OSError:
        return None
    return {"size": info.st_size, "mtime": info.st_mtime}


def sha256(path: Path) -> str:
    """整份 sha256（读不到抛 OSError，由调用方决定怎么报）。"""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_prefix(path: Path, length: int = 16) -> str:
    """sha256 前 `length` 位（诊断包里表示"身份"，不收本体）。读不到返回空串。"""
    try:
        return sha256(path)[: max(1, int(length))]
    except OSError:
        return ""


def file_info(path: Path, *, hash_limit: int = 8 * 1024 * 1024) -> str:
    """一个文件的一行事实：`<字节> bytes mtime=<iso> sha256=<hex>`。

    不存在写 `missing`、读不到写 `unreadable: …` —— "没有这个文件"本身是判据，
    所以这里**不返回空串**。
    """
    from datetime import datetime

    try:
        if not Path(path).is_file():
            return "missing"
        info = Path(path).stat()
        text = f"{info.st_size} bytes mtime=" + datetime.fromtimestamp(
            info.st_mtime).isoformat(timespec="seconds")
        if info.st_size <= hash_limit:
            text += f" sha256={sha256(path)}"
        return text
    except OSError as exc:
        return f"unreadable: {exc}"


def read_text(path: Path, limit: int | None = None) -> str:
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return text if limit is None else text[:limit]


def read_head(path: Path, limit: int) -> str:
    """文件头 `limit` 字节（判"这份日志是不是这个游戏写的"用）。"""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read(limit)
    except OSError:
        return ""


def tail_text(path: Path, max_bytes: int) -> str:
    """文件尾部 `max_bytes` 的内容（十几 MB 的日志只留尾部即可判据）。"""
    try:
        info = Path(path).stat()
        with open(path, "rb") as handle:
            handle.seek(max(0, info.st_size - max_bytes))
            return handle.read().decode("utf-8", errors="replace")
    except OSError:
        return ""


def read_json(path: Path) -> Any:
    """读 JSON；不存在 / 坏格式都返回 None（不抛）。"""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def ini_section(path: Path, section: str, *, max_lines: int = 80) -> list[str]:
    """`[section]` 段里的非空行（最多 `max_lines` 行）；文件读不到返回空表。"""
    lines = read_text(path).splitlines()
    current = ""
    kept: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1].lower()
            continue
        if current == section.lower():
            kept.append(stripped)
            if len(kept) >= max_lines:
                break
    return kept


def entries(root: Path) -> list[dict[str, Any]]:
    """一层目录清单：`[{"name","is_dir","size","mtime","count"}]`（按名字排序）。

    `count` 只对目录有意义（子项数；读不到记 -1），文件为 0。
    目录不存在 / 读不到返回空表。
    """
    root = Path(root)
    try:
        children = sorted(root.iterdir(), key=lambda p: (p.is_dir(), p.name.lower()))
    except OSError:
        return []
    out: list[dict[str, Any]] = []
    for child in children:
        try:
            is_dir_flag = child.is_dir()
        except OSError:
            continue
        info: dict[str, Any] = {"name": child.name, "is_dir": is_dir_flag,
                                "size": 0, "mtime": 0.0, "count": 0}
        try:
            stat = child.stat()
            info["size"] = 0 if is_dir_flag else stat.st_size
            info["mtime"] = stat.st_mtime
        except OSError:
            pass
        if is_dir_flag:
            try:
                info["count"] = sum(1 for _ in child.iterdir())
            except OSError:
                info["count"] = -1
        out.append(info)
    return out


def glob_files(root: Path, pattern: str) -> list[Path]:
    """`root.glob(pattern)` 里的文件（读不到返回空表）。"""
    try:
        return [p for p in Path(root).glob(pattern) if p.is_file()]
    except OSError:
        return []


def glob_paths(root: Path, pattern: str) -> list[Path]:
    """`root` 下匹配 `pattern` 的**全部条目**（文件与目录都算，读不到返回空表）。"""
    try:
        return sorted(Path(root).glob(pattern))
    except OSError:
        return []


def files_under(root: Path) -> list[Path]:
    """递归列出 `root` 下的文件（按 mtime 倒序；读不到返回空表）。"""
    try:
        return sorted((p for p in Path(root).rglob("*") if p.is_file()),
                      key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return []
