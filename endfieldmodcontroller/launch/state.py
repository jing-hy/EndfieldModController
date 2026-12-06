# SPDX-License-Identifier: AGPL-3.0-only
"""启动阶段的展示状态（界面轮询用）与日志出口；只写内存、不做判断。"""
from __future__ import annotations
import time
from typing import Any

from .. import diagnostics
from ..config import AppConfig

def _append_log(config: AppConfig, message: str) -> None:
    diagnostics.log_event(config, message, category="launch")


_LAUNCH_STAGE: dict[str, Any] = {}


_LAUNCH_STAGE_TTL = 300.0


def set_launch_stage(text: str) -> None:
    """记录"一键启动**当前走到哪一步**"，供界面显示进度（2026-10-07 用户要求）。

    用户原话：「**启动到扫除mod还是很慢，要是要时间就显示加载页面**」——
    启动链上有几处天然要花时间（随包资产校验、`stage_and_prepare` 重建 3.5 GB 的 Mods 目录、
    游戏目录净化…），而界面上只显示按钮文字「正在启动…」⇒ 用户不知道是在干活还是卡死了。

    ⚠️ 这是**纯展示**用的状态：只写内存、不做任何判断、失败也不抛
    （界面读不到就退回原来的按钮文字）。前端已经在按 1~2 秒轮询 `get_state()`，
    所以不需要新增任何通道。
    """
    global _LAUNCH_STAGE
    _LAUNCH_STAGE = {"text": str(text or ""), "at": time.time()}


def current_launch_stage() -> dict[str, Any]:
    """给 `api.get_state()` 用：当前阶段文案 + 开始时刻（空 = 没在启动 / 已过期）。"""
    stage = _LAUNCH_STAGE
    try:
        if stage and (time.time() - float(stage.get("at") or 0)) > _LAUNCH_STAGE_TTL:
            return {}
    except (TypeError, ValueError):
        return {}
    return dict(stage)


def elevated_start_hint() -> str:
    """告诉用户「怎么用管理员身份重开本程序」。

    2026-12-05 用户（原话）：「这里文案也要改，应该是提权 exe 文件」—— 打包版的用户手上
    只有 `EndfieldModController.exe`，`run.vbs` / `run.bat` 只存在于源码仓库里，
    照着旧提示去找是找不到的。
    """
    from .. import selfupdate

    try:
        frozen = selfupdate.is_frozen()
    except Exception:  # noqa: BLE001 —— 判不出来就按源码版说
        frozen = False
    if frozen:
        return "右键 EndfieldModController.exe 选「以管理员身份运行」"
    return "右键 run.bat（或 run.vbs）选「以管理员身份运行」"


def missing_modules_block(missing_modules: list[str]) -> dict[str, Any] | None:
    """净化后缺系统模块 ⇒ 返回「停止启动 + 交给下载页补回」的结果（**不是异常**）。

    2026-12-05 用户要求：这里以前 `raise LaunchError(...)`，界面上就是一句
    「launch failed: 游戏目录缺系统模块（…）—— 修复方式：设置页 →「获取官方基线」→
    「还原游戏本体」」的死路红框。现在只如实说**缺哪些 dll**，由前端自动跳到
    「下载」页从官方 CDN 补回，补完回启动页继续启动。

    返回 None 表示不缺（照常往下走）。
    """
    modules = [str(name) for name in missing_modules if str(name or "").strip()]
    if not modules:
        return None
    return {
        "ok": False,
        "code": "system_module_missing",
        "missing_modules": modules,
        "message": ("缺少系统模块：" + "、".join(modules)
                    + "（游戏目录里已被净化移走，需要从官方 CDN 补回）"),
    }
