# SPDX-License-Identifier: AGPL-3.0-only
"""当前档位：读 `d3dx_user.ini`、算第几档、补记未落盘的键（**判断 + 一个读文本口**）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from . import ports as _ports
from . import views as _views


def read_current(ports: _ports.Ports, user_ini_path: Path,
                 keys: Iterable[str]) -> dict[str, str]:
    """一次读完 d3dx_user.ini，取出这批判目标变量的当前值。

    逐键调 `core.read_user_var` 会把整份文件读 N 遍（面板一次要几十个键），
    所以这里自己扫一遍；键名比较沿用 3DMigoto 的大小写不敏感规则。
    """
    wanted = {str(key).strip().lower(): str(key).strip() for key in keys}
    found: dict[str, str] = {}
    if not wanted:
        return found
    try:
        text = ports.storage.read_text(Path(user_ini_path))
    except (OSError, ValueError):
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


def current_index(view: _views.ActionView, current: dict[str, str]) -> int:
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


def record_missing(ports: _ports.Ports, view: _views.ActionView, user_ini_path: Path,
                   current: dict[str, str] | None = None) -> int:
    """把「当前档位」写进 d3dx_user.ini —— 只补**没记录过**的键，返回写入的键数。

    用户 2026-12-06：「同一面板开始的时候不要未记录，每次开面板的时候就记录一次」。
    3DMigoto 的 `persist` 变量没记录时，实际生效的是 mod ini 里的初值（即第一档），
    面板读不到就只能显示「未记录」。落成一条记录**不改变行为**（值等于初值），
    只是让面板能显示档位，下一次点击也按「第一档 → 第二档」走。
    """
    if not view.switchable or not view.option_values:
        return 0
    current = current if current is not None else read_current(ports, user_ini_path, view.targets)
    written = 0
    for position, key in enumerate(view.targets):
        if current.get(key) is not None:
            continue
        options = (view.option_values[position]
                   if position < len(view.option_values) else view.option_values[0])
        try:
            ports.storage.write_user_var(user_ini_path, key, options[0])
        except OSError:
            continue
        written += 1
    return written
