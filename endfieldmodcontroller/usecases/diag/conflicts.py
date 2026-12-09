# SPDX-License-Identifier: AGPL-3.0-only
"""启动冲突：启动前把**本次自检**的 Mod 冲突结论记下来，崩溃归因再读回去。

为什么要落盘（2026-09-30）：崩溃监视跑在另一个线程（且常在用户下次开程序时才
收集现场），它要判断"这次崩溃是不是 Mod 冲突造成的"，只能靠这份留痕 —— 否则
弹窗只能笼统地说"异常退出"，用户不知道该先去清 Mod 还是去查注入。
"""
from __future__ import annotations

import json
from typing import Any

from . import clocks
from .ports import Ports


def record_mod_conflicts(ports: Ports, config: Any, *, ok: bool, detail: str = "",
                         conflicts: list[str] | None = None,
                         groups: list[dict[str, Any]] | None = None,
                         mods: list[str] | None = None) -> None:
    """把**本次自检**的 Mod 冲突结论落盘。

    §groups§（2026-10-01 新增）：**结构化**冲突组（每组含涉及的 Mod 名 + 库内 id）——
    前端「选择要保留的 Mod」弹窗用它渲染"每组一个下拉框"，选完调
    §api.resolve_mod_conflicts()§ 自动取消勾选其余的那些。§conflicts§（字符串）保留，
    是为了兼容既有文案与诊断包。

    §mods§（2026-10-01 修 bug 时新增）：**这份结论是对着哪一批 staged Mod 算出来的**。
    "启动前风险确认"要靠它判断结论是否过期 —— 用户手动删了库里的文件后，选择会变成
    空的，可这份 json 还留着上一次的冲突，于是"明明没选中任何 Mod 却提示崩溃风险"。
    """
    import time

    payload = {
        "at": int(time.time()),
        "at_text": clocks.seconds_text(time.time()),
        "ok": bool(ok),
        "detail": str(detail or ""),
        "conflicts": [str(item) for item in (conflicts or [])],
        "groups": [dict(item) for item in (groups or []) if isinstance(item, dict)],
        "mods": sorted({str(item) for item in (mods or [])}),
    }
    path = ports.paths.mod_conflict_state_path(config)
    try:
        ports.files.write_text_atomic(path, json.dumps(payload, ensure_ascii=False, indent=2))
    except (OSError, ValueError):
        pass


def read_mod_conflicts(ports: Ports, config: Any) -> dict[str, Any]:
    """读回最近一次自检的 Mod 冲突结论（没写过就返回 {}）。"""
    data = ports.files.read_json(ports.paths.mod_conflict_state_path(config))
    return data if isinstance(data, dict) else {}
