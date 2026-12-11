# SPDX-License-Identifier: AGPL-3.0-only
"""默认档位种子：用户从没用过控制面板时，给每个 Mod 挑一个看得见的默认动作。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...mods.constants import CONTROLLER_NAMESPACE
from .ports import Ports


def apply_default_action_states(ports: Ports, user_ini_path: Path,
                                manifest: dict[str, Any]) -> None:
    """Seed a visible default for selected mods when the user has no saved state.

    Many clothing mods start in their original-outfit state until a toggle is
    applied.  If the user has never used the ReShade controller UI, choose one
    sensible clothing action per mod and persist it, so enabling a mod shows a
    result immediately.  Existing per-action state is never overwritten.
    """
    actions = manifest.get("actions") or []
    if not actions:
        return
    controller_ns = CONTROLLER_NAMESPACE

    def bad(action: dict[str, Any]) -> bool:
        text = " ".join(str(action.get(k) or "") for k in ("label", "var_name", "description")).lower()
        return any(word in text for word in ("help", "mouse", "reset", "clicked", "hold", "menu"))

    def clothing(action: dict[str, Any]) -> bool:
        text = " ".join(str(action.get(k) or "") for k in ("label", "var_name", "description")).lower()
        return any(word in text for word in (
            "swap 0", "swapf", "cloth", "dress", "nudity", "neiku",
            "xiongbu", "xiaban", "xiezi", "active_wet", "notail",
        ))

    by_mod: dict[str, list[dict[str, Any]]] = {}
    for action in actions:
        by_mod.setdefault(str(action.get("mod_name") or ""), []).append(action)

    for mod_name, items in by_mod.items():
        candidates = [a for a in items if not bad(a) and a.get("targets")]
        if not candidates:
            continue
        preferred = [a for a in candidates if clothing(a)]
        action = (preferred or candidates)[0]
        wire_id = action.get("wire_id")
        if wire_id is None:
            continue
        if ports.uservars.read_user_var(user_ini_path, controller_ns, f"mc_state_{wire_id}") is not None:
            continue
        values = action.get("values") or []
        if not values:
            continue
        index = 0
        for i, value in enumerate(values):
            if i > 0 and str(value).strip() and str(value).strip() not in ("默认",):
                index = i
                break
        targets = action.get("targets") or []
        option_values = action.get("option_values") or []
        for target, option_list in zip(targets, option_values):
            if index < len(option_list):
                ports.uservars.set_user_var_full(user_ini_path, str(target), str(option_list[index]))
        ports.uservars.set_user_var(user_ini_path, controller_ns, f"mc_state_{wire_id}", str(index))
