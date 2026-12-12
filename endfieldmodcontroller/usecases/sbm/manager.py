# SPDX-License-Identifier: AGPL-3.0-only
"""打开乳摇自己的管理器：**先补数据再打开**。

上游 `Manager/App.xaml.cs` 的首次运行判据是 `Directory.Exists(Path.Combine(GameDataDir, "data"))`
—— 启动前净化会把游戏目录的 `SecondaryMotion/` 整个搬走，用户在启动页点「启动插件界面」
就会被要求重新选目录。所以打开管理器前先把插件数据补齐（幂等、不联网）。
"""
from __future__ import annotations

from typing import Any

from . import data as _data
from . import ports as _ports


def launch(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    exe = ports.layout.manager_exe(config)
    if not exe or not ports.files.is_file(exe):
        return {"ok": False,
                "message": ("未找到 SecondaryMotion.Manager.exe —— 去依赖页装一下乳摇工具"
                            "（默认装到 <主路径>/runtime/secondary_motion）")}
    try:
        _data.ensure_plugin_data(ports, config)
    except Exception:  # noqa: BLE001 —— 补不齐也照样让用户打开管理器
        pass
    try:
        ports.processes.spawn_detached(exe)
    except OSError as exc:
        return {"ok": False, "message": f"启动失败: {exc}"}
    return {"ok": True, "exe": str(exe)}


__all__ = ["launch"]
