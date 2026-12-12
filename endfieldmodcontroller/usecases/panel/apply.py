# SPDX-License-Identifier: AGPL-3.0-only
"""下一档计算与写入：点一下 → 读当前档 → 算下一档 → 落 `d3dx_user.ini`。

调用方负责在之后触发一次 F10（重载），否则游戏里看不到变化 —— 这一点
写进返回值的 `needs_reload` 里，不让调用方靠记忆。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...messages import msg

from . import ports as _ports
from . import state as _state
from . import views as _views


def apply_action(storage: _ports.Storage, view: _views.ActionView,
                 user_ini_path: Path) -> dict[str, Any]:
    """把这个动作切到下一档，写进 d3dx_user.ini。

    调用方负责在之后触发一次 F10（重载），否则游戏里看不到变化 —— 这一点
    写进返回值的 `needs_reload` 里，不让调用方靠记忆。
    """
    if not view.switchable:
        return {
            "ok": False,
            "wire_id": view.wire_id,
            "label": view.label,
            "error": view.unsupported_reason or msg("panel.action_not_switchable"),
        }

    option_count = len(view.option_values[0])
    current = _state.read_current(storage, user_ini_path, view.targets)
    index = _state.current_index(view, current)
    if index < 0:
        # 变量还没被记录过 ⇒ 按 3DMigoto 的 cycle 语义，当前档就是列表第一个
        # （mod 自己的初值），所以"点一下"要落到第二档，而不是原地不动。
        index = 0
    next_index = (index + 1) % option_count

    changes: list[dict[str, str]] = []
    for position, key in enumerate(view.targets):
        options = view.option_values[position] if position < len(view.option_values) else view.option_values[0]
        value = options[next_index]
        old = current.get(key, "")
        try:
            storage.write_user_var(user_ini_path, key, value)
        except OSError as exc:
            return {
                "ok": False,
                "wire_id": view.wire_id,
                "label": view.label,
                "error": msg("panel.write_user_ini_failed", error=exc),
            }
        changes.append({"key": key, "from": old, "to": value})

    return {
        "ok": True,
        "wire_id": view.wire_id,
        "label": view.label,
        "from": view.values[index] if 0 <= index < len(view.values) else "",
        "to": view.values[next_index] if next_index < len(view.values) else "",
        "index": next_index,
        "changes": changes,
        "needs_reload": True,
    }
