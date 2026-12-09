# SPDX-License-Identifier: AGPL-3.0-only
"""用户变量写入：`d3dx_user.ini` 的定位、把动作**入队**、全键写回。

这一层只有"顺序与规范化"：先写哪个变量、`$\ns\var` 这种全键怎么拆回命名空间 + 变量名。
真正的读全文 / 改一行 / 原子替换在接口层（`mods/ini_write.py`，走 `Ini` 端口），
那里带**乐观并发**（`d3dx_user.ini` 是 3DMigoto 的持久变量库，游戏运行时也会写它，
所以写之前复核 `(mtime, size)`，被动过就重读重改）。
"""
from __future__ import annotations

from pathlib import Path

from ...mods.constants import CONTROLLER_ACTION_VAR, CONTROLLER_NAMESPACE, CONTROLLER_VALUE_VAR
from .ports import Ports

def locate_d3dx_user_ini(efmi_root: Path) -> Path:
    return efmi_root / "d3dx_user.ini"



def set_user_var(
    ports: Ports,
    user_ini_path: Path,
    namespace: str,
    var_name: str,
    value: str,
    *,
    dry_run: bool = False,
) -> str:
    """写一个用户变量（读改写与乐观并发在接口层，这里只交付"写哪个"）。"""
    return ports.ini.set_user_var(
        user_ini_path, namespace, var_name, value, dry_run=dry_run)


def read_user_var(ports: Ports, user_ini_path: Path, namespace: str, var_name: str) -> str | None:
    """读一个用户变量（不存在返回 None）。"""
    return ports.ini.read_user_var(user_ini_path, namespace, var_name)


def write_action_queue(ports: Ports, user_ini_path: Path, action_id: str, value: str = "1",
                       *, dry_run: bool = False) -> None:
    """把一次面板动作**入队**：先写动作号、再写值（顺序反了面板会读到旧值）。"""
    set_user_var(ports, user_ini_path, CONTROLLER_NAMESPACE, CONTROLLER_ACTION_VAR,
                 str(action_id), dry_run=dry_run)
    set_user_var(ports, user_ini_path, CONTROLLER_NAMESPACE, CONTROLLER_VALUE_VAR,
                 str(value), dry_run=dry_run)


def set_user_var_full(ports: Ports, user_ini_path: Path, full_key: str, value: str,
                      *, dry_run: bool = False) -> str:
    r"""Set a d3dx_user.ini variable from a ``$\namespace\var`` key."""
    key = full_key.strip()
    if key.startswith("$"):
        key = key[1:]
    key = key.strip(chr(92))
    if chr(92) in key:
        namespace, var_name = key.rsplit(chr(92), 1)
        namespace = chr(92) + namespace.strip(chr(92))
    else:
        namespace, var_name = "", key
    return set_user_var(ports, user_ini_path, namespace, var_name, value, dry_run=dry_run)

