# SPDX-License-Identifier: AGPL-3.0-only
"""动作清单 → 可点的按钮 → 分组（**纯逻辑 + 一个读文件口**）。

## 为什么需要这一层

游戏内面板过去是 ReShade addon：它和 EFMI **在同一个进程里**，所以点按钮时可以
直接 IAT hook EFMI 的 `GetAsyncKeyState`（见 `reshade_addon/src/vkey_inject.h`），
把 Mod 自己的原键"伪造"出来。外部窗口没有这个条件：

* 合成输入（`SendInput` / `keybd_event` / `PostMessage`）在终末地会被输入过滤吞掉
  —— 2026-10-01 的三批对照探针全部 0 触发，这是 `vkey_inject.h` 头注释里记着的事；
* 跨命名空间**赋值语句**会被 3DMigoto 静默丢弃（`core.generate_controller_files` 里 2026-10-02 的实测）。

只剩一条官方通道：**`d3dx_user.ini` 的持久变量 + F10（config_reload）**。
3DMigoto 在重载时会把持久变量读回去，于是"改值 + 重载"等价于"按一次那个键"。

## 边界（如实告诉界面，不假装能改）

* `kind == "command"`（按下即复位，没有可保存的档位）；
* 没有 `targets`（解析不出变量）；
* 候选值列表对不齐（多变量动作各变量档位数不一致）。

这三类在 `ActionView.unsupported_reason` 里给出人话，界面据此置灰。

本模块只做纯逻辑与"读清单"，不碰窗口、不碰热键、不发 F10；读文件经 `Storage` 端口。
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from ...messages import msg

from . import ports as _ports

MANIFEST_NAME = "actions.json"


class PanelDataError(Exception):
    """动作清单缺失 / 损坏 / 结构不认识 —— 调用方要把它变成一句人话。"""


@dataclass(frozen=True)
class ActionView:
    """面板上的一颗按钮。

    `option_values[i]` 是第 i 个目标变量的候选值；正常动作只有 1 个目标，
    少数"合并动作"（同一段里好几个变量一起切）会有多个。
    """

    wire_id: int
    action_id: str
    label: str
    kind: str
    char_group: str
    mod_name: str
    hint: str
    key_label: str
    condition: str
    values: tuple[str, ...]
    targets: tuple[str, ...]
    option_values: tuple[tuple[str, ...], ...]
    unsupported_reason: str = ""

    @property
    def switchable(self) -> bool:
        return not self.unsupported_reason

    def to_dict(self) -> dict[str, Any]:
        return {
            "wire_id": self.wire_id,
            "id": self.action_id,
            "label": self.label,
            "kind": self.kind,
            "char_group": self.char_group,
            "mod_name": self.mod_name,
            "hint": self.hint,
            "key_label": self.key_label,
            "condition": self.condition,
            "values": list(self.values),
            "switchable": self.switchable,
            "unsupported_reason": self.unsupported_reason,
        }


def _unsupported_reason(raw: dict[str, Any], option_values: list[list[str]]) -> str:
    if str(raw.get("kind") or "") == "command":
        return msg("panel.unsupported_command")
    if str(raw.get("kind") or "") == "info":
        return msg("panel.unsupported_info")
    if str(raw.get("kind") or "") == "hold":
        return msg("panel.unsupported_hold")
    if str(raw.get("kind") or "") == "eff":
        return msg("panel.unsupported_eff")
    if not option_values:
        return msg("panel.unsupported_no_variables")
    if any(not values for values in option_values):
        return msg("panel.unsupported_empty_values")
    if len({len(values) for values in option_values}) != 1:
        return msg("panel.unsupported_count_mismatch")
    # 每个目标变量都必须在 targets 里、且与档位一一对应，否则写值会漏掉一半。
    # 2026-11-29 由 tests/launch/test_panel_model.py 抓出：原来只在 option_values>1 时校验，
    # targets 多一个（合并动作解析残缺）会被当成可切换，点击后只写一部分变量。
    targets = raw.get("targets") or []
    if len(targets) != len(option_values):
        return msg("panel.unsupported_targets_misaligned")
    return ""


def build_views(manifest: dict[str, Any]) -> list[ActionView]:
    """把 `actions.json` 的 actions 数组变成界面能直接渲染的视图。"""
    raw_actions = manifest.get("actions")
    if not isinstance(raw_actions, list):
        raise PanelDataError(msg("panel.manifest_no_actions"))

    views: list[ActionView] = []
    for index, raw in enumerate(raw_actions):
        if not isinstance(raw, dict):
            continue
        values = [str(item) for item in (raw.get("values") or [])]
        targets = [str(item) for item in (raw.get("targets") or [])]
        option_values = [
            [str(value) for value in option]
            for option in (raw.get("option_values") or [])
            if isinstance(option, (list, tuple))
        ]
        wire_id = int(raw.get("wire_id") or (index + 1))
        views.append(
            ActionView(
                wire_id=wire_id,
                action_id=str(raw.get("id") or f"action-{wire_id}"),
                label=str(raw.get("label") or raw.get("section") or f"动作 {wire_id}"),
                kind=str(raw.get("kind") or "cycle"),
                char_group=str(raw.get("char_group") or "未分类"),
                mod_name=str(raw.get("mod_name") or ""),
                hint=str(raw.get("hint") or ""),
                key_label=str(raw.get("key_label") or ""),
                condition=str(raw.get("condition") or ""),
                values=tuple(values),
                targets=tuple(targets),
                option_values=tuple(tuple(option) for option in option_values),
                unsupported_reason=_unsupported_reason(raw, option_values),
            )
        )
    views.sort(key=lambda view: (view.char_group, view.mod_name, view.wire_id))
    return views


def load_views(ports: _ports.Ports,
               controller_dir: Path) -> tuple[dict[str, Any], list[ActionView]]:
    """读 `actions.json` 并返回 `(清单原文, 视图列表)`（读文件走端口）。"""
    path = Path(controller_dir) / MANIFEST_NAME
    try:
        manifest = json.loads(ports.storage.read_text(path))
    except FileNotFoundError as exc:
        raise PanelDataError(
            msg("panel.manifest_not_generated", path=path)
        ) from exc
    except (OSError, ValueError) as exc:
        raise PanelDataError(msg("panel.manifest_unreadable", path=path, error=exc)) from exc
    if not isinstance(manifest, dict):
        raise PanelDataError(msg("panel.manifest_bad_format", path=path))
    return manifest, build_views(manifest)


def manifest_ready(ports: _ports.Ports, controller_dir: Path) -> bool:
    """`actions.json` 在不在（面板底部状态行 / 首屏判断用）。"""
    return ports.storage.is_file(Path(controller_dir) / MANIFEST_NAME)


def manifest_signature(ports: _ports.Ports, controller_dir: Path) -> tuple[int, int]:
    """`actions.json` 的 **(修改时间, 大小)** —— 面板据此判"清单被重新生成过"。

    为什么需要（2026-12-13 现场）：面板把自己的动作清单**缓存**在内存里，只有显式
    `rescan()` 才重读；而热重载/生成控制器会在游戏跑着的时候**重写** `actions.json`。
    于是面板一直显示上一次生成的 Mod 列表（用户："热重载不刷新统一管理器""只有某一个
    Mod 的选项，别的都没有"）。判据放这里（只读文件签名），缓存策略在 `panel/api.py`。
    """
    return ports.storage.signature(Path(controller_dir) / MANIFEST_NAME)


def group_views(views: Iterable[ActionView]) -> list[dict[str, Any]]:
    """按"角色 → Mod"分组，给面板做两栏渲染。

    无法切换的动作仍然保留，放在所属 Mod 下并带上 `unsupported_reason` ——
    界面上要看得见、点不动，而不是凭空消失（用户会以为 Mod 没了）。
    """
    groups: dict[str, dict[str, list[ActionView]]] = {}
    for view in views:
        groups.setdefault(view.char_group, {}).setdefault(view.mod_name or "未归属", []).append(view)

    out: list[dict[str, Any]] = []
    for char_group in sorted(groups):
        mods = groups[char_group]
        mod_entries = []
        for mod_name in sorted(mods):
            mod_entries.append({
                "mod_name": mod_name,
                "actions": [view.to_dict() for view in mods[mod_name]],
                "switchable": sum(1 for view in mods[mod_name] if view.switchable),
                "total": len(mods[mod_name]),
            })
        out.append({
            "char_group": char_group,
            "mods": mod_entries,
            "switchable": sum(entry["switchable"] for entry in mod_entries),
            "total": sum(entry["total"] for entry in mod_entries),
        })
    return out
