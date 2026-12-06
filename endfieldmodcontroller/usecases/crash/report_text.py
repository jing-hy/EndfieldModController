# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃/退出报告的正文渲染（纯字符串拼装）。

顺序与判断都在用例层：只经 ports 与外部打交道（不 import crash/ 的实现模块）。
"""
from __future__ import annotations

import json

from typing import Any, Callable

from .ports import Logger, Ports

from . import verdict as _verdict
from . import verdict as _verdict


def _render_report(ports: Ports, evidence: dict[str, Any]) -> str:
    """把 evidence 渲染成文本（write_report 与崩溃包共用）。"""
    e = evidence
    p = e.get("process", {})
    inj = e.get("injections", {})
    out: list[str] = []
    out.append("=" * 72)
    out.append(f"游戏崩溃/退出报告  {e.get('collected_at')}")
    out.append("=" * 72)
    out.append(f"进程      : {p.get('name')}  启动 {p.get('started_at') or '未知'}  退出 {p.get('exit_time') or '未知'}"
               + (f"  存活 {p.get('alive_seconds'):.0f} 秒" if p.get("alive_seconds") else ""))
    if _verdict.is_crash(e):
        verdict = "崩溃（本次运行期间 CrashSight 上传了崩溃转储 uploadCrash）"
        if e.get("normal_exit"):
            verdict += "；Player.log 里的卸载统计是崩溃后 Unity 补写的，不代表正常退出"
    elif e.get("normal_exit"):
        verdict = "正常退出（Player.log 有卸载统计，且本次运行期间没有 uploadCrash）"
    else:
        verdict = "未发现崩溃迹象（无卸载统计、无 uploadCrash，请人工确认）"
    out.append(f"崩溃判定  : {verdict}")
    # ⭐ 运行时采样时间线：看"哪一秒开始异常、崩前新加载了什么模块、内存/句柄怎么涨"
    _samples = e.get("watch_samples") or []
    if _samples:
        try:

            out.append("")
            out.append("── 运行时采样时间线（每 5 秒一次）──")
            out.append(ports.samples.summarise_samples(_samples))
        except Exception:  # noqa: BLE001
            pass
    cause = e.get("cause") or {}
    if cause:
        kind_text = {"mod_conflict": "Mod 资源冲突（自检记录）",
                     "crash": "其它原因（看下面的崩溃栈与模块列表）",
                     "exit": "未崩溃"}.get(str(cause.get("kind")), str(cause.get("kind")))
        out.append(f"归因      : {kind_text}" + (f" —— {cause.get('detail')}" if cause.get("detail") else ""))
        if cause.get("checked_at"):
            out.append(f"            自检时间 {cause.get('checked_at')}")
    out.append("")
    out.append("── 注入快照 ──")
    out.append(f"  游戏目录 : {inj.get('game_dir')}")
    for name, size in (inj.get("files") or {}).items():
        out.append(f"    {name:<22} {size} B{'' if size else '  (缺失)'}")
    out.append(f"  XXMI 注入库(enabled={inj.get('injection_enabled')}):")
    for line in (inj.get("extra_libraries") or "(空)").split("\n"):
        out.append(f"    {line}")
    out.append(f"  乳摇插件 : {json.dumps(inj.get('sbm') or {}, ensure_ascii=False)}")
    out.append("")
    out.append("── XXMI 注入记录 ──")
    for line in (e.get("xxmi_inject") or ["(无)"]):
        out.append(f"  {line[-200:]}")
    out.append("")
    out.append("── CrashSight ──")
    out.append("  （reportException = 游戏内被捕获的异常，每次运行都会出现，**不算崩溃**；"
               "uploadCrash = 崩溃转储上传，出现即崩溃）")
    for line in (e.get("crash_sight") or ["(无)"]):
        out.append(f"  {line}")
    if e.get("crash_upload"):
        out.append("  >> 本次运行期间**上传了崩溃转储** uploadCrash:")
        for line in e["crash_upload"]:
            out.append(f"     {line}")
    else:
        out.append("  >> 本次运行期间**没有** uploadCrash")
    out.append("")
    for section in (e.get("crashes") or []):
        out.append(f"── 游戏崩溃栈（{section.get('report_dir')}，共 {section.get('lines')} 行）──")
        if section.get("at") is None:
            out.append("  （该报告里没有 Crash!!! 标记）")
        else:
            out.append("  [崩溃前最后日志]")
            for line in (section.get("before") or [])[-20:]:
                out.append(f"    {line[:180]}")
        if section.get("modules"):
            out.append("  [进程里的相关模块]")
            for line in section["modules"]:
                out.append(f"    {line[:180]}")
        out.append("")
    if e.get("game_errors"):
        out.append("── 终末地自己的报错（[Error]/[Exception]，崩溃前后）──")
        for line in e["game_errors"]:
            out.append(f"  {line}")
        out.append("")
    if e.get("player_log_tail"):
        out.append("── 最新 Player.log 尾部 ──")
        for line in e["player_log_tail"]:
            out.append(f"  {line[:180]}")
        out.append("")
    return "\n".join(out) + "\n"
