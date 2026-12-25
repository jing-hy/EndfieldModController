# SPDX-License-Identifier: AGPL-3.0-only
"""分块续传的 sidecar（`<名>.mcparts.json`）：存在 = 还没下完。

文件本体是 seek 写的，大小正常也可能带空洞，所以**完整性只看 sidecar**。"""
from __future__ import annotations

import json
from pathlib import Path

def _parts_path(dest: Path) -> Path:
    """分块下载的"已完成块"记录（**存在这个文件 = 还没下完**）。

    为什么需要它：文件本体是"边下边 seek 写"的，预分配或空洞都会让文件大小看着
    正好等于总量 —— 所以**文件大小不能代表完整性**，完整性一律以这个 sidecar
    是否还在为准。
    """
    return dest.with_name(dest.name + ".mcparts.json")


def has_partial_parts(dest: Path) -> bool:
    return _parts_path(dest).is_file()


def _partial_artifacts(dest: Path) -> tuple[Path, ...]:
    """某个目标文件**全部**断点续传产物：目标 / 工作文件 / 两份 sidecar 命名。

    单点定义（`discard_partial` 是唯一动作入口）：文件名清单一旦在别处再抄一份，
    就很容易抄漏 —— 2026-10-04 审计发现 `moddl._cleanup_partial` 正是漏了 sidecar，
    导致"重试跳过已删的块 → 落位空洞文件却报成功"。
    """
    target = Path(dest)
    work = target.with_name(target.name + ".mcdownload")
    return (target, work, _parts_path(work), _parts_path(target))


def discard_partial(dest: Path) -> list[Path]:
    """删掉某个目标文件的全部续传产物（工作文件 + sidecar + 可能已落位的一半），返回删掉的文件。

    只在"这次下载彻底失败 / 用户点了终止"时调用 —— 调用方要接受"下次从头下"。
    """
    removed: list[Path] = []
    seen: set[Path] = set()
    for path in _partial_artifacts(dest):
        if path in seen:
            continue
        seen.add(path)
        try:
            if path.exists():
                path.unlink()
                removed.append(path)
        except OSError:
            pass
    return removed


def _load_parts(dest: Path, size: int) -> tuple[set[tuple[int, int]], dict[int, int]]:
    """读回 (已完成块, {块起点: 已写到第几个字节})。

    ⚠️ 2026-12-12（用户报「暂停后再继续，进度条又从零开始」）：只记「整块下完」时，
    块最小 2 MiB、块内已读到的字节**只存在内存里** ⇒ 暂停一次就白读一整块，
    续传起点退回上一个整块（对几 MB 的文件等于 0）。现在暂停时把块内已写的那一段
    也落盘并记进 `partial`，续传从它后面接着下，进度也接着走。
    """
    try:
        data = json.loads(_parts_path(dest).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set(), {}
    if not isinstance(data, dict) or int(data.get("total") or 0) != size:
        return set(), {}
    spans: set[tuple[int, int]] = set()
    for item in data.get("done") or []:
        try:
            spans.add((int(item[0]), int(item[1])))
        except (TypeError, ValueError, IndexError):
            continue
    partial: dict[int, int] = {}
    for item in data.get("partial") or []:
        try:
            start_at, written_end = int(item[0]), int(item[1])
        except (TypeError, ValueError, IndexError):
            continue
        if 0 <= start_at <= written_end:
            partial[start_at] = written_end
    return spans, partial


def _save_parts(dest: Path, size: int, spans: set[tuple[int, int]],
                partial: dict[int, int] | None = None) -> None:
    """原子写 sidecar：`done` 是整块，`partial` 是「块起点 → 已写到哪」的成对区间。"""
    payload: dict[str, object] = {"total": size, "done": sorted(spans)}
    if partial:
        payload["partial"] = sorted([int(at), int(written)] for at, written in partial.items())
    try:
        from .. import fsutil

        fsutil.write_text_atomic(_parts_path(dest), json.dumps(payload), newline="\n")
    except OSError:
        pass


def _clear_parts(dest: Path) -> None:
    try:
        _parts_path(dest).unlink()
    except OSError:
        pass
