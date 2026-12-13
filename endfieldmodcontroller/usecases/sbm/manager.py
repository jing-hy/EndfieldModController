# SPDX-License-Identifier: AGPL-3.0-only
"""打开乳摇自己的管理器：**先补数据再打开**。

上游 `Manager/App.xaml.cs` 的首次运行判据是 `Directory.Exists(Path.Combine(GameDataDir, "data"))`
—— 启动前净化会把游戏目录的 `SecondaryMotion/` 整个搬走，用户在启动页点「启动插件界面」
就会被要求重新选目录。所以打开管理器前先把插件数据补齐（幂等、不联网）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...messages import msg

from . import data as _data
from . import ports as _ports


def _data_roots(ports: _ports.Ports, config: Any) -> list[Any]:
    """管理器可能要"选"的那些数据根：**工具目录下**那份 + 插件读的游戏目录那份（去重）。

    管理器默认指向 `<工具>/SecondaryMotion`；插件读的是 `<游戏目录>/SecondaryMotion`。
    两处都补齐，用户才不会因为选错一处又被要求重选。
    """
    roots: list[Any] = []
    tool = ports.layout.tool_dir(config)
    if tool is not None:
        roots.append(Path(str(tool)) / "SecondaryMotion")
    game = ports.layout.game_dir(config)
    if game is not None:
        roots.append(ports.layout.data_dir(game))
    unique: list[Any] = []
    seen: set[str] = set()
    for root in roots:
        key = str(root).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(root)
    return unique


def launch(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    exe = ports.layout.manager_exe(config)
    if not exe or not ports.files.is_file(exe):
        return {"ok": False, "message": msg("sbm.manager_exe_missing")}
    # 补数据失败**不能静默**（2026-12-13 反馈：点了没反应、日志里只有一行"requested from UI"）：
    # 上游首次运行判据是 <数据根>\SecondaryMotion\data 在不在，补不上就一定会弹
    # "请选择游戏目录"，用户只会以为按钮坏了。补不上照样打开，但要把原因带回去。
    # 补的是**管理器可能选到的那两处**：工具目录下的数据根 + 插件读的游戏目录那份。
    #    只补后者时，用户在管理器里被要求选"游戏数据文件夹"，选到工具目录下那份又空着 ——
    #    照样被要求重选（2026-12-13 反馈）。
    warning = ""
    for where in _data_roots(ports, config):
        try:
            _data.ensure_plugin_data(ports, config, where=where)
        except Exception as exc:  # noqa: BLE001 —— 补不齐也照样让用户打开管理器
            warning = msg("sbm.manager_data_warning", error=exc)
    try:
        ports.processes.spawn_detached(exe)
    except OSError as exc:
        return {"ok": False, "message": msg("sbm.launch_failed", error=exc)}
    result: dict[str, Any] = {"ok": True, "exe": str(exe)}
    if warning:
        result["warning"] = warning
    return result


__all__ = ["_data_roots", "launch"]
