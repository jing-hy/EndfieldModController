# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 插件自己写的崩溃记录（它就在进程里，带 faulting module）。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import re
import time

from pathlib import Path
from typing import Any, Callable
from .. import edition
from ..config import AppConfig

from . import constants as _constants



def dlss5_crash_record(config: AppConfig, started_at: float | None = None) -> dict[str, Any] | None:
    """读 `runtime\\dlss5\\dlss5-feed.log` 里 **DLSS5 插件自己写的**崩溃记录。

    ```text
    11:47:05.434  ### CRASH RECORDED ###  exception 0xC0000005 (reading address 0000000000000020)
                  at 00007FFC6E247EC5 in C:\\…\\nvgpucomp64.dll; this add-on was last doing:
                  D3D11 output blit complete
    ```

    为什么把它放在归因的**第一顺位**（2026-10-02 用户反馈）：这是**实测证据** —— 插件就在
    游戏进程里，它记下了 faulting module、异常码与"自己最后在做什么"；而"自检发现两个 Mod
    覆盖同一批资源"只是**静态推测**。那天用户的 NRStyle 崩溃就被归成了"Mod 资源冲突"，
    弹窗还让他去清理 Mod，白折腾。**有硬证据时，硬证据说了算。**

    只认**本次运行**写下的那条（用日志文件 mtime 与 `started_at` 比），否则会把上一次崩溃
    的记录算到这一次头上。
    """
    if edition.is_lite():
        # Lite 不含 ReShade / DLSS5 ⇒ 没有 feed 日志，也不能据此给出"DLSS5 问题"的结论
        return None
    log = Path(str(getattr(config, "dlss5_path", ""))) / "dlss5-feed.log"
    if not log.is_file():
        return None
    try:
        stat = log.stat()
    except OSError:
        return None
    if started_at:
        if stat.st_mtime < float(started_at) - 5:
            return None
    elif stat.st_mtime < time.time() - 900:
        # 没有时间基准时（少数调用点不传 started_at）只认"最近 15 分钟内"的日志 ——
        # 否则会把**上一次**崩溃留下的 CRASH RECORDED 算到这一次头上。
        return None
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    hits = list(_constants._CRASH_RECORD_RE.finditer(text))
    if not hits:
        return None
    line = " ".join(hits[-1].group("rest").split())
    module = ""
    found = re.search(r"\bin\s+([^;]+?\.dll)\b", line, re.I)
    if found:
        module = Path(found.group(1).strip()).name
    doing = ""
    found = re.search(r"last doing:\s*([^;(]+)", line, re.I)
    if found:
        doing = found.group(1).strip()
    return {
        "line": line,
        "module": module,
        "doing": doing,
        "gpu_compiler": "nvgpucomp64" in module.lower(),
    }
