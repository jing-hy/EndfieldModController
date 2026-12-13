# SPDX-License-Identifier: AGPL-3.0-only
"""游戏进程的模块采样：这个进程里到底有没有 EFMI/3DMigoto 的 loader（d3d11 / d3d12）。

复用 `watchsample` 的模块枚举（它已经把 `Windows\\System32` 那类系统目录过滤掉了），
本模块只负责"从模块列表里认出 EFMI"这一条判据，不自己开进程。
"""
from __future__ import annotations

from pathlib import Path


#: EFMI / 3DMigoto 会把自家的一份改名成这两个名字之一塞进游戏目录。
#: ⚠️ **只认 d3d11.dll 会误判**（2026-12-13，诊断包 `20261213-183943`）：游戏走 DX12 时
#:    加载的是 EFMI 的 `d3d12.dll`，`d3d11.dll` 根本不会出现 —— 面板门禁于是永远认为
#:    "XXMI 没注入"。判据只该是"进程里加载了 loader"，与走哪条图形管线无关。
_LOADER_MODULES = ("d3d11.dll", "d3d12.dll")


def _is_loader(path: str) -> bool:
    """这个模块路径是不是 EFMI / 3DMigoto 的 loader（**按文件名判**）。"""
    try:
        return Path(str(path)).name.lower() in _LOADER_MODULES
    except Exception:  # noqa: BLE001
        return False


def injected_in_process(pid: int) -> bool:
    """这个游戏进程里有没有 EFMI/3DMigoto 的 loader（d3d11.dll 或 d3d12.dll）。

    复用 `watchsample.sample()` 的模块枚举：它已经把 `Windows\\System32` 那类系统目录过滤掉了，
    所以系统自带的那份不会被误判成"已注入"。读不到进程 ⇒ False（宁可不显示面板）。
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
            if _is_loader(str(path)):
                return True
        except Exception:  # noqa: BLE001
            continue
    return False


def _pid_alive(pid: int) -> bool:
    """进程还在不在（只问存在性；枚举不到模块**不等于**不在）。"""
    try:
        from .. import injector

        return injector.process_alive(int(pid))
    except Exception:  # noqa: BLE001
        return False


def probe(pid: int) -> dict[str, bool]:
    """面板门禁用：把"进程在不在 / 见过注入没 / 此刻读不读得到模块"一次报清楚。

    为什么要分开（2026-12-13 现场）：面板迟迟不出现时，日志里只有一句"没注入"——
    而真相可能只是**这次采样读不到模块**（句柄权限 / 反作弊）。两件事的下一步完全不同：
    读不到就该过几秒再试，而不是永远不出现。
    """
    alive = _pid_alive(pid)
    if not alive:
        return {"alive": False, "seen": False, "readable": False, "injected": False}
    try:
        from .. import watchsample

        seen = watchsample.loader_seen(int(pid))
        entry = watchsample.sample(int(pid))
    except Exception:  # noqa: BLE001
        return {"alive": True, "seen": False, "readable": False, "injected": False}
    readable = bool(entry) and bool(entry.get("modules_ok"))
    injected = seen or any(
        _is_loader(str(path)) for path in ((entry or {}).get("modules") or []))
    return {"alive": True, "seen": seen, "readable": readable, "injected": bool(injected)}


def forget() -> None:
    """游戏退出后清掉"见过注入"的证据（pid 会被复用，留着会误判下一趟）。"""
    try:
        from .. import watchsample

        watchsample.forget_process()
    except Exception:  # noqa: BLE001
        pass
