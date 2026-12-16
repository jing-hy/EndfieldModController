# SPDX-License-Identifier: AGPL-3.0-only
"""面板的「该不该出现」判据（**纯函数，零 IO**）。

两条判据各自回答一个问题：
  * `overlay_ready` —— 游戏**稳定运行够久**了吗（太早出现会在加载界面被误触）；
  * `evaluate_overlay_gate` —— 这一趟是不是**从管理器启动、且 XXMI 真注进去了**
    （手动双击游戏 / 注入失败时，面板切档和发 F10 全是空转）。
"""
from __future__ import annotations

from typing import Any

from ...messages import msg

# 游戏起来多久之后才建面板（学 Poser：它要等 GameAssembly 找到 + 约 9 秒 runtime ready
# 才起 GUI。用户 2026-11-29：「学一下 poser，现在统一管理器出现太早了」——
# 只在"进程刚出现"就建窗，加载界面阶段就按得开，观感太早）。
#: 2026-11-29 用户：「20 秒太长了」→ 20 秒降到 10 秒（Poser 的 runtime ready 约 9 秒，
#: 这个量级和它一致；再短就会在加载界面阶段就能呼出，又变回"出现太早"）。
OVERLAY_READY_DELAY = 10.0

#: 「还没看到 d3d11.dll」要宽限多久才算真的没注入。注入发生在进程起来之后（XXMI 实测
#: 0.5~1.5 秒内完成，读不到模块时更久）；上一局残留的 XXMI 记录会让门禁一上来就查注入，
#: 那一刻还没注进去 —— 不宽限就会把这一局的面板永久判死（2026-12-13 现场）。
INJECTION_GRACE = 30.0


def overlay_ready(running_since: float, now: float, delay: float = OVERLAY_READY_DELAY) -> bool:
    """游戏连续运行够久了吗（`running_since` = 首次检测到运行的时刻，0 = 没在跑）。"""
    if running_since <= 0:
        return False
    return (now - running_since) >= float(delay)


def evaluate_overlay_gate(
    *,
    running: bool,
    running_since: float,
    now: float,
    launch_intent_at: float,
    xxmi_seen: bool,
    injected: bool,
    injected_unreadable: bool = False,
    delay: float = OVERLAY_READY_DELAY,
    injected_grace: float = 0.0,
) -> dict[str, Any]:
    """面板到底该不该出现（2026-12-04 用户要求：
    「现在 emc 只要启动后看到有终末地，也不管有没有注入 xxmi、是不是 emc 启动的，就直接开统一管理器」）。

    三个条件必须同时成立才建窗：
      * 这一趟是**从管理器启动的**：点过一键启动、游戏在它之后才出现、
        **启动时确实拉起过 XXMI**（2026-12-06：XXMI 拉起游戏后会自己退出，所以判据是
        "本次启动期间见过它"，不是"此刻它还在跑" —— 后者会让面板永远不出现）；
      * XXMI/EFMI **真的注进了进程**（有非系统目录的 d3d11.dll）—— 没注入时面板切档、发 F10 都是空转；
      * 游戏已经稳定运行够久（沿用 OVERLAY_READY_DELAY，上轮「出现太早」的结论）。
    返回 {"show": bool, "reason": str}；reason 是人话，调用方按变化去重后写日志。
    """
    if not running:
        return {"show": False, "reason": msg("overlay.gate_game_not_running")}
    if running_since <= 0:
        return {"show": False, "reason": msg("overlay.gate_waiting_stable")}
    if (now - running_since) < float(delay):
        return {"show": False,
                "reason": msg("overlay.gate_delay", seconds=int(delay))}
    if launch_intent_at <= 0:
        return {"show": False, "reason": msg("overlay.gate_no_launch_intent")}
    if running_since < launch_intent_at - 1.0:
        return {"show": False, "reason": msg("overlay.gate_running_before_launch")}
    if not xxmi_seen:
        return {"show": False, "reason": msg("overlay.gate_xxmi_not_seen")}
    # ⚠️ 先跑过 XXMI、再进游戏（管理器还在等游戏，用户自己点开游戏）时，门禁看到的可能是
    #    **上一局残留的 XXMI**；那一刻模块还没进进程 —— 以前这一条会把面板永久判死。
    #    所以「还没注入」只在这段宽限内成立（与 `OVERLAY_READY_DELAY` 同一量级），
    #    宽限一过仍读不到才真的不显示（调用方传 0 = 保持旧的"立刻否决"）。
    if not injected:
        # 反作弊接管后读不到进程模块（2026-12-15 现场：XXMI 日志显示 d3d11.dll 注入成功，
        # 管理器采样却一直拿不到模块列表）。只要本次确实由管理器拉起过 XXMI，就按已注入处理，
        # 否则面板会在这一局永远不出现。手动开的游戏仍会被上面的启动记录判据挡掉。
        if injected_unreadable:
            return {"show": True, "reason": msg("overlay.gate_ready_unreadable")}
        grace = max(float(injected_grace), float(delay))
        if injected_grace > 0 and (now - running_since) < grace:
            return {"show": False, "reason": msg("overlay.gate_waiting_injection",
                                                 seconds=int(grace))}
        return {"show": False, "reason": msg("overlay.gate_not_injected")}
    return {"show": True, "reason": msg("overlay.gate_ready")}
