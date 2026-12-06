# SPDX-License-Identifier: AGPL-3.0-only
"""统一面板的数据层：动作清单 → 可点的按钮 → 落地的持久变量。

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

本模块只做纯逻辑与文件读写，不碰窗口、不碰热键、不发 F10。
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from . import core

MANIFEST_NAME = "actions.json"

# 同一个动作连点时的最小间隔：d3dx_user.ini 是"读全文-改一行-整份替换"，
# 连点会放大"游戏自己也在写"的撞车概率，也会让界面上的档位显示来回跳。
#: 同一个动作的最短重复间隔。原来 0.4 秒 —— 配合每次 0.5 秒的 F10 去抖，
#: 连着点两下会被判成"点太快了"（2026-11-29 用户：「切换有点慢」）。
#: 现在 F10 由 `ReloadScheduler` 合并，这里只防"手抖连点同一下"，0.15 秒足够。
MIN_ACTION_INTERVAL_SECONDS = 0.15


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
        return "按下即复位，没有可保存的档位"
    if not option_values:
        return "解析不出可切换的变量"
    if any(not values for values in option_values):
        return "候选档位为空"
    if len({len(values) for values in option_values}) != 1:
        return "多个变量的档位数不一致，无法合并切换"
    # 每个目标变量都必须在 targets 里、且与档位一一对应，否则写值会漏掉一半。
    # 2026-11-29 由 tests/test_panel_model.py 抓出：原来只在 option_values>1 时校验，
    # targets 多一个（合并动作解析残缺）会被当成可切换，点击后只写一部分变量。
    targets = raw.get("targets") or []
    if len(targets) != len(option_values):
        return "目标变量与档位对不齐"
    return ""


def build_views(manifest: dict[str, Any]) -> list[ActionView]:
    """把 `actions.json` 的 actions 数组变成界面能直接渲染的视图。"""
    raw_actions = manifest.get("actions")
    if not isinstance(raw_actions, list):
        raise PanelDataError("动作清单里没有 actions 数组")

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


def load_views(controller_dir: Path) -> tuple[dict[str, Any], list[ActionView]]:
    """读 `actions.json` 并返回 `(清单原文, 视图列表)`。"""
    path = Path(controller_dir) / MANIFEST_NAME
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise PanelDataError(
            f"动作清单还没生成：{path}（先在管理器里准备好 Mod，再打开面板）"
        ) from exc
    except (OSError, ValueError) as exc:
        raise PanelDataError(f"动作清单读不出来：{path}（{exc}）") from exc
    if not isinstance(manifest, dict):
        raise PanelDataError(f"动作清单格式不对：{path}")
    return manifest, build_views(manifest)


def read_current(user_ini_path: Path, keys: Iterable[str]) -> dict[str, str]:
    """一次读完 d3dx_user.ini，取出这批判目标变量的当前值。

    逐键调 `core.read_user_var` 会把整份文件读 N 遍（面板一次要几十个键），
    所以这里自己扫一遍；键名比较沿用 3DMigoto 的大小写不敏感规则。
    """
    wanted = {str(key).strip().lower(): str(key).strip() for key in keys}
    found: dict[str, str] = {}
    if not wanted:
        return found
    try:
        text = Path(user_ini_path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return found
    for line in text.splitlines():
        if "=" not in line:
            continue
        raw_key, raw_value = line.split("=", 1)
        key = raw_key.strip()
        if not key.startswith("$"):
            continue
        original = wanted.get(key.lower())
        if original is None:
            continue
        found[original] = raw_value.strip()
    return found


def current_index(view: ActionView, current: dict[str, str]) -> int:
    """当前档位。读不到 / 值不在候选里 ⇒ `-1`（下次点击落到第一档）。"""
    if not view.option_values:
        return -1
    for index, key in enumerate(view.targets):
        value = current.get(key)
        if value is None:
            continue
        options = view.option_values[index] if index < len(view.option_values) else view.option_values[0]
        for option_index, option in enumerate(options):
            if str(option).strip() == str(value).strip():
                return option_index
    return -1


def apply_action(view: ActionView, user_ini_path: Path) -> dict[str, Any]:
    """把这个动作切到下一档，写进 d3dx_user.ini。

    调用方负责在之后触发一次 F10（重载），否则游戏里看不到变化 —— 这一点
    写进返回值的 `needs_reload` 里，不让调用方靠记忆。
    """
    if not view.switchable:
        return {
            "ok": False,
            "wire_id": view.wire_id,
            "label": view.label,
            "error": view.unsupported_reason or "这个动作不能从面板切换",
        }

    option_count = len(view.option_values[0])
    current = read_current(user_ini_path, view.targets)
    index = current_index(view, current)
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
            core.set_user_var_full(user_ini_path, key, value)
        except OSError as exc:
            return {
                "ok": False,
                "wire_id": view.wire_id,
                "label": view.label,
                "error": f"写 d3dx_user.ini 失败（文件可能被游戏占用）：{exc}",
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


def record_missing(view: ActionView, user_ini_path: Path,
                   current: dict[str, str] | None = None) -> int:
    """把「当前档位」写进 d3dx_user.ini —— 只补**没记录过**的键，返回写入的键数。

    用户 2026-12-06：「同一面板开始的时候不要未记录，每次开面板的时候就记录一次」。
    3DMigoto 的 `persist` 变量没记录时，实际生效的是 mod ini 里的初值（即第一档），
    面板读不到就只能显示「未记录」。落成一条记录**不改变行为**（值等于初值），
    只是让面板能显示档位，下一次点击也按「第一档 → 第二档」走。
    """
    if not view.switchable or not view.option_values:
        return 0
    current = current if current is not None else read_current(user_ini_path, view.targets)
    written = 0
    for position, key in enumerate(view.targets):
        if current.get(key) is not None:
            continue
        options = (view.option_values[position]
                   if position < len(view.option_values) else view.option_values[0])
        try:
            core.set_user_var_full(user_ini_path, key, options[0])
        except OSError:
            continue
        written += 1
    return written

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


class ActionThrottle:
    """同一个动作的最小点击间隔。

    连点会让"读全文-改一行-整份替换"反复和游戏抢写，也会让界面档位显示抖动；
    这里只做时间判定，返回值让调用方决定是忽略还是回一句"点太快"。
    """

    def __init__(self, interval: float = MIN_ACTION_INTERVAL_SECONDS, now: Any = None) -> None:
        self._interval = max(0.0, float(interval))
        self._now = now or time.monotonic
        self._last: dict[str, float] = {}

    def allow(self, action_id: str) -> bool:
        stamp = self._now()
        previous = self._last.get(action_id)
        if previous is not None and stamp - previous < self._interval:
            return False
        self._last[action_id] = stamp
        return True
