# SPDX-License-Identifier: AGPL-3.0-only
"""**唯一的注入顺序**（改这里之前先读一遍，顺序错一步就是"插件自我禁用"）。

sbm.dll 是 IL2CPP 插件：解析 `GameAssembly.dll` 的 il2cpp 符号，用 MinHook 挂
`AnimatorMono.PreLateTick` / `NPCCPUAnimator.LateTick` / `CalcLayerMainStream`；
**解析不到 IL2CPP 就 DISABLED_SAFE 且不重试** ⇒ 必须等游戏进程里出现 GameAssembly.dll
之后再注入。它一个导出都没有（无 .edata），初始化全在 DllMain 起的 worker 线程里
⇒ 对它 LoadLibrary 就等于完整注入。

顺序：等游戏进程 → 等 GameAssembly.dll → 进程里已有 sbm.dll 就跳过 →
远程线程 LoadLibraryW → 轮询插件状态确认 → 结果落盘 + 记日志 + 记注入时间线。

失败/超时**只记日志与状态，绝不拦启动、不弹框**（异步跑在后台线程里，见
`start_injection`；线程与睡眠由适配器负责）。
"""
from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from . import models as _models
from . import ports as _ports


def _stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _persist(ports: _ports.Ports, config: Any, outcome: _models.InjectionOutcome,
             log: Callable[[str], None] | None) -> None:
    try:
        ports.state.write_json(ports.layout.state_path(config), outcome.to_dict())
    except OSError as exc:
        if log:
            log(f"WARN 乳摇注入结果落盘失败: {exc}")


def _wait_plugin_status(ports: _ports.Ports, game: Any, *, timeout: float,
                        interval: float = 1.0) -> str:
    """轮询插件自报状态（`runtime_status.json`）；超时返回最后读到的（可能空）。"""
    deadline = time.time() + max(0.0, float(timeout))
    status = ""
    while time.time() < deadline:
        runtime = ports.state.plugin_runtime(game)
        status = _models.plugin_status_of(runtime, ports.state.log_tail(game))
        if status:
            return status
        ports.processes.sleep(interval)
    return status


def run(ports: _ports.Ports, config: Any, *, log: Callable[[str], None] | None = None,
        process_timeout: float = 900.0, module_timeout: float = 180.0,
        status_timeout: float = 30.0) -> _models.InjectionOutcome:
    """跑完整条注入链（在后台线程里被调用）。"""
    def _log(message: str) -> None:
        if log:
            log(message)

    game = ports.layout.game_dir(config)
    if game is None:
        outcome = _models.InjectionOutcome(False, _models.RESULT_FAILED, "未定位到游戏目录",
                                           injected_at=_stamp())
        _persist(ports, config, outcome, log)
        return outcome
    target = ports.layout.plugin_target(game)
    if not ports.files.is_file(target):
        outcome = _models.InjectionOutcome(
            False, _models.RESULT_FAILED, "sbm.dll 不在游戏目录 plugin/ 下", injected_at=_stamp())
        _log("WARN 乳摇注入跳过: sbm.dll 不在位（部署失败？）")
        _persist(ports, config, outcome, log)
        return outcome

    _log("乳摇注入: 等待游戏进程…")
    pid = ports.inject.wait_for_process("Endfield.exe", process_timeout)
    if not pid:
        outcome = _models.InjectionOutcome(
            False, _models.RESULT_FAILED, "等待游戏进程超时", injected_at=_stamp())
        _log("乳摇注入: 等不到 Endfield.exe（这次不注入，不影响启动）")
        _persist(ports, config, outcome, log)
        return outcome

    bridge = Path(target).with_name("sbm_bootstrap.dll")
    if ports.files.is_file(bridge):
        # 进程内桥（XXMI 启动时注入）负责等 IL2CPP 就绪再 LoadLibrary sbm.dll；
        # 反作弊接管后外部远程注入必被 VirtualAllocEx 拒绝，这里只等插件自报状态。
        _log(f"乳摇注入: 游戏进程 pid={pid}，由进程内桥加载 sbm.dll，等插件自报状态…")
        status = _wait_plugin_status(ports, game, timeout=module_timeout + status_timeout)
        if status == _models.STATUS_DISABLED:
            outcome = _models.InjectionOutcome(
                False, _models.RESULT_DISABLED_SAFE, "插件自报 DISABLED_SAFE", pid=pid,
                injected_at=_stamp(), plugin_status=status)
        elif status:
            outcome = _models.InjectionOutcome(
                True, _models.RESULT_OK, "", pid=pid, injected_at=_stamp(),
                plugin_status=status)
        else:
            gone = not ports.inject.process_alive(pid)
            reason = ("游戏进程在启动阶段就结束了（等插件自报状态期间）" if gone
                      else "等不到插件自报状态（看 plugin\\sbm_bootstrap.log 与 plugin\\sbm_log.txt）")
            outcome = _models.InjectionOutcome(
                False, _models.RESULT_FAILED, reason, pid=pid, injected_at=_stamp())
        _log("乳摇注入: " + ("插件自报 " + status if status else "WARN " + outcome.reason))
        _persist(ports, config, outcome, log)
        ports.observe.record_timeline(config, "xxmi-started",
                                      f"乳摇注入: {outcome.result} pid={outcome.pid}")
        return outcome
    _log(f"乳摇注入: 游戏进程 pid={pid}，等 IL2CPP 就绪…")
    if not ports.inject.wait_for_il2cpp(pid, module_timeout):
        # 等不到 IL2CPP 有三种结局，**必须分开写**（2026-12-13 现场）：游戏被 ACE 在启动阶段
        # 结束；反作弊不让读模块（这时"读不到"不等于"没加载"）；或者确实还没就绪。
        # 以前一律只写"等不到 GameAssembly.dll（IL2CPP 未就绪）"，所有人都会先去查插件。
        gone = not ports.inject.process_alive(pid)
        unreadable = not gone and not ports.inject.modules_readable(pid)
        if gone:
            detail = "游戏进程在启动阶段就结束了（等 IL2CPP 期间）"
        elif unreadable:
            detail = ("读不到进程模块（反作弊拦枚举），也等不到游戏窗口"
                      " —— 这次不注入（不是插件的问题）")
        else:
            detail = "等不到 GameAssembly.dll（IL2CPP 未就绪）"
        outcome = _models.InjectionOutcome(
            False, _models.RESULT_FAILED, detail, pid=pid, injected_at=_stamp())
        if gone:
            _log(f"WARN 乳摇注入: pid={pid} 已经退出（启动阶段被结束，如 ACE 反作弊）"
                 " —— 这次没注入；看 Player.log 尾部与游戏退出码，不是插件的问题")
        elif unreadable:
            _log("WARN 乳摇注入: 读不到进程模块（反作弊），游戏窗口也还没出现"
                 " —— 这次不注入；下次启动会再试")
        else:
            _log("WARN 乳摇注入: 等不到 GameAssembly.dll —— 现在注入会被插件判 DISABLED_SAFE")
        _persist(ports, config, outcome, log)
        return outcome
    if not ports.inject.modules_readable(pid):
        # 说清这次的"就绪"是怎么判出来的：读不到模块时我们用的是游戏窗口，不是 GameAssembly。
        _log("乳摇注入: 进程模块读不到（反作弊拦枚举），改用「游戏窗口已出现」作为 IL2CPP 已就绪的证据"
             " —— 现在注入")

    if ports.inject.is_module_loaded(pid, "sbm.dll"):
        outcome = _models.InjectionOutcome(
            True, _models.RESULT_SKIPPED_ALREADY, "进程里已有 sbm.dll", pid=pid,
            injected_at=_stamp())
        _log(f"乳摇注入: 进程 {pid} 里已有 sbm.dll，跳过重复注入")
    else:
        try:
            ports.inject.inject_dll(pid, target)
        except Exception as exc:  # noqa: BLE001 —— 注入失败绝不拦启动
            outcome = _models.InjectionOutcome(
                False, _models.RESULT_FAILED, str(exc), pid=pid, injected_at=_stamp())
            _log(f"WARN 乳摇注入失败（不影响启动，下次启动会再试）: {exc}")
            _persist(ports, config, outcome, log)
            ports.observe.record_timeline(config, "xxmi-started",
                                          f"乳摇注入失败: {exc}")
            return outcome
        _log(f"乳摇注入: 已对 pid={pid} 调用 LoadLibraryW，等插件自报状态…")
        status = _wait_plugin_status(ports, game, timeout=status_timeout)
        ok = status != _models.STATUS_DISABLED
        result = (_models.RESULT_DISABLED_SAFE if status == _models.STATUS_DISABLED
                  else _models.RESULT_OK)
        outcome = _models.InjectionOutcome(
            ok, result, "" if ok else "插件自报 DISABLED_SAFE", pid=pid,
            injected_at=_stamp(), plugin_status=status)
        _log("乳摇注入: " + ("插件自报 " + status if status else "已注入（插件暂未自报状态）"))

    _persist(ports, config, outcome, log)
    ports.observe.record_timeline(config, "xxmi-started",
                                  f"乳摇注入: {outcome.result} pid={outcome.pid}")
    return outcome


def start_injection(ports: _ports.Ports, config: Any, *,
                    log: Callable[[str], None] | None = None,
                    process_timeout: float = 900.0) -> dict[str, Any]:
    """在后台线程里跑 `run`（**不阻塞启动**；线程由适配器起）。"""
    def _worker() -> None:
        try:
            run(ports, config, log=log, process_timeout=process_timeout)
        except Exception as exc:  # noqa: BLE001 —— 后台线程里的任何异常都不许反噬启动
            if log:
                log(f"WARN 乳摇注入线程异常（忽略）: {exc}")

    ports.processes.start_background(_worker)
    return {"ok": True, "started": True}


def inject_once_if_running(ports: _ports.Ports, config: Any, *,
                           log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """同步注入一次（仅在游戏**已经在跑**且 IL2CPP 就绪时；给自检用，绝不等待）。

    返回 `{"attempted": bool, "outcome": dict}`。
    """
    game = ports.layout.game_dir(config)
    if game is None:
        return {"attempted": False, "outcome": {}}
    pid = ports.inject.find_process_id("Endfield.exe")
    if not pid:
        return {"attempted": False, "outcome": {}, "actions": []}
    target = ports.layout.plugin_target(game)
    if ports.files.is_file(Path(target).with_name("sbm_bootstrap.dll")):
        # 桥由 XXMI 在进程启动时注入并负责加载 sbm.dll —— 这里不再做外部远程注入。
        return {"attempted": False, "outcome": {}, "actions": []}
    if not ports.inject.il2cpp_ready(pid):
        if log:
            # ⚠️ 进程已退出时**不能**再写"后台注入会等它"：后台那条线程盯着的是同一个 pid，
            #    它等不到任何东西（2026-12-13 现场正是这样：自检说"会等"、后台 180 秒后放弃）。
            if not ports.inject.process_alive(pid):
                log(f"乳摇: 进程 pid={pid} 已经退出（启动阶段被结束）—— 这次不注入")
            elif not ports.inject.modules_readable(pid):
                log("乳摇: 读不到进程模块（反作弊），游戏窗口也还没出现"
                    " —— 这次不注入（后台注入会等它）")
            else:
                log("乳摇: 游戏在跑但 IL2CPP 还没就绪 —— 这次不注入（后台注入会等它）")
        return {"attempted": False, "outcome": {}, "actions": []}
    target = ports.layout.plugin_target(game)
    if not ports.files.is_file(target):
        return {"attempted": False, "outcome": {}, "actions": []}
    if ports.inject.is_module_loaded(pid, "sbm.dll"):
        outcome = _models.InjectionOutcome(True, _models.RESULT_SKIPPED_ALREADY,
                                           "进程里已有 sbm.dll", pid=pid, injected_at=_stamp())
        _persist(ports, config, outcome, log)
        return {"attempted": True, "outcome": outcome.to_dict(),
                "actions": [_models.RESULT_SKIPPED_ALREADY]}
    try:
        ports.inject.inject_dll(pid, target)
    except Exception as exc:  # noqa: BLE001
        outcome = _models.InjectionOutcome(False, _models.RESULT_FAILED, str(exc),
                                           pid=pid, injected_at=_stamp())
        _persist(ports, config, outcome, log)
        if log:
            log(f"WARN 乳摇注入失败: {exc}")
        return {"attempted": True, "outcome": outcome.to_dict(),
                "actions": [_models.RESULT_FAILED]}
    outcome = _models.InjectionOutcome(True, _models.RESULT_OK, "", pid=pid,
                                       injected_at=_stamp())
    _persist(ports, config, outcome, log)
    return {"attempted": True, "outcome": outcome.to_dict(), "actions": [_models.RESULT_OK]}


__all__ = ["inject_once_if_running", "run", "start_injection"]
