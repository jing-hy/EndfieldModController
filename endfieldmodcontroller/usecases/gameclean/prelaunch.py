# SPDX-License-Identifier: AGPL-3.0-only
"""一键启动前的自动净化：**什么时候跳过、什么时候无论如何都要做**。

用户 2026-10-04 原话：「在设置做个开关，一键还原终末地清除所有第三方注入，
**默认开**，开了之后**不管是不是管理器注入的，都要去掉（要备份）**」。

为什么"清干净"与"功能还在"可以同时成立：清理**只搬走**并写一份可还原的备份
（`clean.backup_and_clean` 的既有语义），随后启动流程里的 `ensure_injections()`
会按**当前开关**把我们自己要用的注入重新铺好。因此顺序必须是
**先净化 → 后补齐**（反了会把刚铺好的当成残留清掉）。

游戏正在跑时**跳过**：proxy 被游戏进程占用，动它既可能失败，也会毁掉用户
正在用的那次会话。
"""
from __future__ import annotations

from typing import Any, Callable

from ...messages import msg
from . import clean as _clean
from .ports import Logger, Ports

#: `backup_and_clean` 的协作者（门面注入自己的那一份：测试按门面属性打桩才生效）。
CleanFn = Callable[..., dict[str, Any]]


def _log(log: Logger, message: str) -> None:
    if log:
        log(message)


def auto_clean_before_launch(ports: Ports, config: Any, *, log: Logger = None,
                             clean: CleanFn | None = None) -> dict[str, Any]:
    """一键启动前的自动净化（设置页开关 `clear_game_injections_on_launch`，**默认开**）。"""
    # ★★ **总闸开着时无视上面那个设置**（2026-10-09）：「禁用所有 ReShade 注入」对用户的
    #    承诺是"就算之前有 reshade 注入，也能清理出终末地" —— 那是**保险**，不该被另一个
    #    开关关掉。
    # ★ 判据走 `edition.effective_reshade_disabled()`（经环境端口）：Lite 恒为 True ⇒ 每次
    #   启动都强制净化（游戏目录里不许留 ReShade 残留，也不许被"启动前清除"那个设置关掉）。
    forced = ports.environment.reshade_disabled(config)
    if not forced and not getattr(config, "clear_game_injections_on_launch", True):
        return {"ok": True, "skipped": "switch_off", "moved": [], "backup_dir": "",
                "message": msg("gameclean.prelaunch_switch_off")}
    if ports.processes.game_running():
        _log(log, "游戏正在运行 —— 跳过启动前净化（文件被占用，也不该动你正在用的游戏）")
        return {"ok": True, "skipped": "game_running", "moved": [], "backup_dir": "",
                "message": msg("gameclean.prelaunch_game_running")}
    run_clean = clean or (
        lambda cfg, log=None: _clean.backup_and_clean(
            ports, cfg, log=log, preserve_enabled_plugins=True, restore_modules=False))
    report = run_clean(config, log=log)
    moved = report.get("moved") or []
    if moved:
        _log(log, f"启动前净化：已备份并移走 {len(moved)} 项第三方注入 → {report.get('backup_dir')}")
    elif report.get("ok"):
        _log(log, "启动前净化：游戏目录本来就是干净的（没有第三方注入）")
    return report
