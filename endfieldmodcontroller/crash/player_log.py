# SPDX-License-Identifier: AGPL-3.0-only
"""游戏自己的 Player.log：正常退出统计与崩溃段提取。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from . import constants as _constants
from . import paths as _paths



def _normal_exit_marker() -> bool:
    """Player.log 尾部是否有 Unity 的正常退出统计。

    Unity 正常退出会写 `UnloadTime: ...` 与 `Total: ... ms (FindLiveObjects...)` 这类
    卸载统计；崩溃时日志会在栈回溯处戛然而止。用户反馈过"正常退出也弹异常弹窗"，
    这个判据用来区分「真的崩」和「正常退出」。
    """
    path = _paths._endfield_local_low() / "Player.log"
    if not path.is_file():
        return False
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    # 必须**全量**扫描：卸载统计不一定在文件末尾。实测 458 行的 Player.log 里
    # `UnloadTime` 在第 40 行、`unused Assets...` 在第 44 行，而原先只取尾部 40 行
    # （419~458）正好把它们全漏掉 —— 这是个纯粹的下标 bug，已修。
    return ("UnloadTime" in text) or ("unused Assets to reduce memory usage" in text)




def _player_log_crash_section(crash_dir: Path, context: int = 28) -> dict[str, Any]:
    """从崩溃报告的 Player.log 里提取 Crash!!! 前后段落与第三方模块。"""
    player = crash_dir / "Player.log"
    if not player.is_file():
        return {}
    try:
        lines = player.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return {}
    idx = next((i for i, ln in enumerate(lines) if "Crash!!!" in ln), None)
    result: dict[str, Any] = {"report_dir": str(crash_dir), "lines": len(lines)}
    if idx is not None:
        start = max(0, idx - context)
        result["before"] = [ln.strip() for ln in lines[start:idx] if ln.strip()]
        result["at"] = idx
    tail = [ln.strip() for ln in lines if _constants._THIRD_PARTY_HINT.search(ln) and ".dll" in ln]
    seen: list[str] = []
    for line in tail[-24:]:
        if line not in seen:
            seen.append(line)
    result["modules"] = seen
    return result


def recent_crash_dirs(limit: int = 2) -> list[Path]:
    """最近 N 个游戏崩溃目录（按修改时间倒序；读不到返回空列表）。"""
    root = _paths._crash_root()
    if not root.is_dir():
        return []
    try:
        dirs = [d for d in root.iterdir() if d.is_dir()]
    except OSError:
        return []
    dirs.sort(key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True)
    return dirs[:max(0, int(limit))]


def player_log_text() -> str:
    """LocalLow 下游戏自己那份 Player.log 的全文（读不到返回空串）。"""
    path = _paths._endfield_local_low() / "Player.log"
    if not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
