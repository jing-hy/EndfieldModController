# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade addon 日志与生效 ReShade.log：判断 addon 是自己退出还是被强杀。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from pathlib import Path
from ..config import AppConfig

from . import constants as _constants



def _addon_log_paths(config: AppConfig) -> list[Path]:
    """面板 addon 日志的候选位置（`DllMain` 第一行就写它 ⇒ 能回答"走到哪一步"）。

    ⚠️ **候选必须给全**（2026-10-06 实测教训）：第一版只列了 `reshade\\` 与 `dlss5\\`，
    而反馈包里那份实际是从**游戏目录**收上来的 ⇒ 判据当场"判不出"（**等于没做这条判据**）。
    这里与 `diagnostics._addon_log_summary` 的多候选口径对齐。
    """
    bases: list[Path] = []
    for name in ("reshade_runtime_path", "dlss5_path", "runtime_path"):
        base = getattr(config, name, None)
        if base:
            bases.append(Path(base))
    game_exe = str(getattr(config, "game_exe", "") or "").strip()
    if game_exe:
        bases.append(Path(game_exe).parent)
    candidates: list[Path] = []
    for base in bases:
        for path in (base / _constants._ADDON_LOG_NAME, base / "Addons" / _constants._ADDON_LOG_NAME):
            if path not in candidates:
                candidates.append(path)
    return candidates




def addon_exit_kind(config: AppConfig) -> str:
    """"自己退出"还是"被强杀"—— 判据是**面板 addon 有没有收到 `DllMain detach`**。

    2026-10-05 定的口径：收到 detach = 走了 `ExitProcess`（卸载流程跑到了）；
    一条都没有 = 被 `TerminateProcess` 强杀（崩了，或被别的程序结束）。
    """
    seen_any = False
    for path in _addon_log_paths(config):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        seen_any = True
        if "DllMain detach" in text:
            return "自己退出（面板 addon 收到了 `DllMain detach` ⇒ 走到了正常卸载）"
    if not seen_any:
        return "判不出（没找到面板 addon 的日志）"
    return "被强杀 / 中途消失（面板 addon **没有** `DllMain detach` ⇒ 不是正常退出）"




def reshade_log_verdict(config: AppConfig, *, small_bytes: int = 8192) -> str:
    """生效那份 `ReShade.log` 的"戛然而止"判据：崩在 addon 加载**之前**还是之后。

    为什么要它（2026-10-06）：反馈者那三份崩掉的日志都只有 **2,775 B**、最后一行停在
    `Redirecting Direct3DCreate9(…)`，**连一条 `Registered add-on` 都没有** —— 这既可能是
    "崩在 addon 加载之前"，也可能是"崩溃时日志缓冲没落盘"。**两种含义必须一起说清楚**，
    否则读的人会直接把"没有 addon 行"当成"跟 addon 无关"。
    """
    from .. import nr_autostart

    path = nr_autostart.reshade_log_path(config)
    if not path.is_file():
        legacy = Path(config.dlss5_path) / "ReShade.log"
        path = legacy if legacy.is_file() else None
    if path is None:
        return "没有 ReShade 日志（没进过游戏？）"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        size = path.stat().st_size
    except OSError as exc:
        return f"读不到 ReShade 日志：{exc}"
    marker = "Initializing crosire's ReShade"
    last = text.rfind(marker)
    recent = text[last:] if last >= 0 else text
    lines = [line for line in recent.splitlines() if line.strip()]
    tail = lines[-1].strip() if lines else ""
    registered = recent.count("Registered add-on")
    verdict = f"{size:,} B / 本次运行 {len(lines)} 行"
    if tail:
        verdict += f"；最后一行：`{tail[:120]}`"
    if registered == 0:
        verdict += ("；**没有一条 `Registered add-on`** ⇒ 要么崩在 addon 加载之前，"
                    "要么崩溃时日志缓冲还没落盘（这两者要靠转储区分）")
    else:
        verdict += f"；已注册 {registered} 个 add-on（崩在 addon 加载之后）"
    if size < small_bytes:
        verdict += "；日志极短（疑似启动早期就中断）"
    return verdict
