# SPDX-License-Identifier: AGPL-3.0-only
"""崩没崩、这套组合算不算跑通（纯判断，无 IO）。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

from typing import Any, Callable
from ...crash import constants as _constants

from .ports import Logger, Ports


def is_crash(evidence: dict[str, Any]) -> bool:
    """判定这次游戏退出算不算崩溃。

    判据（2026-09-27 第二次修订，依据用户实测反馈「刚才是我直接关了终末地的窗口」）：
      * **`reportException` 不等于崩溃。** 用户手动关窗口的正常退出，CrashSight 里
        同样留下 5~6 条 reportException —— 因为游戏自己在反复打
        `[Error] [Scope] Failed to fallback to main scope : [ItemBag] Main` 这类
        **被捕获、并不致命**的异常，CrashSight 把它们也上报了。拿它当崩溃信号，
        就是"正常退出也弹异常退出"的根因。
      * **`uploadCrash` 才是崩溃证据**（会上传崩溃转储）。实测：真崩溃 18:13/18:16
        有 uploadCrash，用户关窗口 18:21/18:25 没有。
      * **WER 报告也是崩溃证据**（2026-10-05 补）：进程真崩时 Windows 会在
        `%LOCALAPPDATA%\\Microsoft\\Windows\\WER\\ReportArchive\\AppCrash_*` 留一份报告，
        里面直接写着"故障模块 + 异常代码"。这条补上的直接原因：2026-10-05 那份诊断包里
        8 次真崩（`dxgi.dll` + `0xA816`，WER 齐全）却**每次都被判成"未发现崩溃迹象"** ——
        因为终末地的崩溃处理器把异常吞了、CrashSight 没上传转储，而我们只看 uploadCrash。

    判定顺序：uploadCrash → 正常退出统计 → WER 报告 → Player.log 崩溃标记。
    （"有正常退出统计"排在 WER 之前：真崩不会有卸载统计，反过来能挡住时间窗没卡准的旧报告。）
    """
    # ① 真正上传了崩溃转储 —— 最可靠的崩溃证据
    if evidence.get("crash_upload"):
        return True
    # ② 有正常退出卸载统计 —— 正常退出优先于 WER（挡住时间窗没卡准的旧报告）
    if evidence.get("normal_exit"):
        return False
    # ③ 本次运行时段里留下了 WER 应用程序错误报告
    if evidence.get("wer_crash"):
        return True
    # ④ Player.log 里出现明确崩溃标记
    if evidence.get("player_log_crash"):
        return True
    return False


def combo_succeeded(evidence: dict[str, Any]) -> bool:
    """这次这套 Mod 到底有没有跑通（见上面两条判据）。"""
    if is_crash(evidence):
        return False
    if evidence.get("normal_exit"):
        return True
    try:
        alive = float((evidence.get("process") or {}).get("alive_seconds") or 0)
    except (TypeError, ValueError):
        return False
    return alive >= _constants.COMBO_SUCCESS_ALIVE_SECONDS


def _same_combo(history: list[str], now: list[str]) -> bool:
    """历史那套 Mod 与现在这套算不算"同一套"：互为子集，且两边都至少 2 个。

    用子集而不是完全相等：用户常常只是多勾/少勾一个 —— 少一个照样会崩、
    多一个也逃不掉那对冲突，所以两个方向都算命中；单 Mod 的组合不参与
    （一个 Mod 自己崩通常是别的原因，提示了反而是噪音）。
    """
    a, b = {str(x) for x in history}, {str(x) for x in now}
    if len(a) < 2 or len(b) < 2:
        return False
    return a <= b or b <= a


# 公开别名：initialize / 崩溃记忆比对都按这个名字取（与拆分前一致）。
same_combo = _same_combo
