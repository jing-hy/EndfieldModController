# SPDX-License-Identifier: AGPL-3.0-only
"""游戏进程的模块采样：这个进程里到底有没有 EFMI/3DMigoto 的 `d3d11.dll`。

复用 `watchsample` 的模块枚举（它已经把 `Windows\\System32` 那类系统目录过滤掉了），
本模块只负责"从模块列表里认出 EFMI"这一条判据，不自己开进程。
"""
from __future__ import annotations

from pathlib import Path


def injected_in_process(pid: int) -> bool:
    """这个游戏进程里有没有 EFMI/3DMigoto 的 d3d11.dll（非系统目录）。

    复用 `watchsample.sample()` 的模块枚举：它已经把 `Windows\\System32` 那类系统目录过滤掉了，
    所以系统自带的 d3d11.dll 不会被误判成"已注入"。读不到进程 ⇒ False（宁可不显示面板）。
    """
    if not pid:
        return False
    try:
        from .. import watchsample

        # ★ 2026-12-06：**先看「以前成功看到过」的证据**。现场（09:18:21 注入时间线成功、
        #   09:18:33 门禁采样却拿到空列表）：游戏加载反作弊之后 OpenProcess 拿不到模块，
        #   单次采样失败不代表没注入 —— 而模块一旦加载就不会卸载，见过一次就够。
        if watchsample.loader_seen(int(pid)):
            return True
        entry = watchsample.sample(int(pid))
    except Exception:  # noqa: BLE001
        return False
    if not entry:
        return False
    for path in entry.get("modules") or []:
        try:
            if Path(str(path)).name.lower() == "d3d11.dll":
                return True
        except Exception:  # noqa: BLE001
            continue
    return False


def forget() -> None:
    """游戏退出后清掉"见过注入"的证据（pid 会被复用，留着会误判下一趟）。"""
    try:
        from .. import watchsample

        watchsample.forget_process()
    except Exception:  # noqa: BLE001
        pass
