# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃监视：等进程 → 采样与注入时间线 → 退出后统一取证（与 diagnostics 共用入口）。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import os
import threading
import time

from pathlib import Path
from typing import Any, Callable
from .. import edition
from ..config import AppConfig

from . import advice as _advice
from . import bundle as _bundle
from . import constants as _constants
from . import evidence as _evidence
from . import launch_failures as _launch_failures
from . import log as _log
from . import procs as _procs
from . import report_io as _report_io
from . import verdict as _verdict
from . import watch_state as _watch_state



def arm_runtime_watch(config: AppConfig, pid: int, *,
                      command_line: str = "",
                      log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """游戏进程**刚出现**时调用：重置采样 + 记一张"终末地启动后"的注入照片。

    返回的 state 要一路交给 `poll_runtime_watch()`（它记着"上次采样是什么时候、
    已经见过哪些模块"）。

    ⚠️ 为什么要抽出来：采样与注入时间线原先只长在 `crashwatch.start_watch` 身上，
    而**主路径跑的是 `diagnostics._monitor_process`** ⇒ 那两样在主路径下**从来没跑过**
    （反馈者的诊断包里连 `watch-samples.jsonl` 都不存在）。现在两个监视器都调这一对函数，
    **判据只有一处**。
    """
    emit: Callable[[str], None] = log or (lambda message: None)
    state: dict[str, Any] = {"known": set(), "last": 0.0}
    try:
        from .. import watchsample

        watchsample.reset(config)
    except Exception as exc:  # noqa: BLE001
        emit(f"崩溃监控: 重置采样失败（忽略）: {exc}")
    try:
        from .. import injecttrace

        # 「这局没带上 ReShade / Mod」提醒的计时起点就在这儿。命令行传下去是为了区分
        # "从官方启动器进的"还是"XXMI 注入了但没进进程"—— 两种给用户的话不一样。
        injecttrace.arm_game_start(config, pid, command_line=command_line, log=emit)
        injecttrace.record(config, phase="game-started", pid=pid, log=emit)
    except Exception as exc:  # noqa: BLE001 —— 取证失败绝不能打断跟踪
        emit(f"注入时间线: 记录失败（忽略）: {exc}")
    return state




def poll_runtime_watch(config: AppConfig, pid: int, state: dict[str, Any], *,
                       log: Callable[[str], None] | None = None,
                       interval: float = 5.0) -> bool:
    """监视循环里**每轮**调一次；内部按"距上次 ≥ `interval` 秒"决定是否真采。

    采到就返回 True。失败只记日志、绝不抛 —— 监视器不能因为取证而停摆。
    """
    emit: Callable[[str], None] = log or (lambda message: None)
    now = time.time()
    # ★ 「这局游戏没带上 ReShade / Mod」的提醒（2026-11-30）：每轮都问一次
    #   （没过宽限期时几乎零成本），过了宽限期且注入确实没进进程就生成一条给界面。
    #   放在采样门控**之前**：采样是 5 秒一次，而这个只要 15 秒后判一次。
    try:
        from .. import injecttrace

        injecttrace.poll_game_start(config, pid, log=emit)
    except Exception as exc:  # noqa: BLE001 —— 提醒算不出来不能影响采样
        emit(f"注入提醒: 判定失败（忽略）: {exc}")
    if now - float(state.get("last") or 0.0) < interval:
        return False
    state["last"] = now
    try:
        from .. import nr_autostart, watchsample

        # Lite 没有 feed / ReShade 日志 ⇒ 这两路行数不采样（传 None 即跳过）
        no_reshade = edition.is_lite()
        entry = watchsample.sample(
            pid,
            known_modules=state.get("known") or set(),
            feed_log=None if no_reshade else Path(config.dlss5_path) / "dlss5-feed.log",
            # ⚠️ **必须用生效那份的路径**（2026-10-06 修）：ReShade 按
            # `RESHADE_BASE_PATH_OVERRIDE` 把日志写在 `runtime\reshade\` 下，
            # 而这里原先写的是 `runtime\dlss5\ReShade.log`（那是**部署源**目录，
            # 通常根本没有这个文件）⇒ 采样里的 `reshade_lines` **恒为 0**，
            # 那条判据等于从没生效过（反馈者 1.0.15 的包里 8 条采样全是 0，实测抓到）。
            reshade_log=None if no_reshade else nr_autostart.reshade_log_path(config),
        )
        if not entry:
            return False
        watchsample.append(config, entry)
        state["known"] = {os.path.basename(m).lower() for m in (entry.get("modules") or [])}
        return True
    except Exception as exc:  # noqa: BLE001 —— 采样失败绝不打断跟踪
        emit(f"崩溃监控: 采样失败 {exc}")
        return False




def on_game_exit(
    config: AppConfig,
    *,
    pid: int | None = None,
    started_at: float | None = None,
    exit_time: float | None = None,
    alive_seconds: float | None = None,
    exit_code: int | None = None,
    log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """**游戏退出后的统一取证**：证据 → 报告 → 归因 → 记账 → 崩溃包 → 建议。

    ⚠️ **为什么必须收敛成一个入口**（2026-10-05 从反馈者的包里查出来的真问题）：
    项目里有**两套**进程监视器 ——

    * `diagnostics._monitor_process`：**主路径唯一在跑的那个**（能读退出码、带 NR 自动开启、
      命令行采集、句柄降级）；
    * `crashwatch.start_watch`：只在"以系统默认方式启动 XXMI"那条分支里被调用。

    而**取证这一整套只长在后者身上** ⇒ 主路径下从来没有 5 秒采样、没有注入时间线、
    没有崩溃归因、没有崩溃记忆与跑通台账、**也没有"连续三次失败"计数** ——
    反馈者连崩 5 次都没等到那个弹窗，就是这个原因（他的包里连
    `watch-samples.jsonl` 都不存在）。

    现在两条路径都调它，**判据只有一处**。返回值供调用方写回自己的状态：
    `{"evidence", "report", "crashed", "bundle", "advice", "launch_failure"}`。
    """
    emit: Callable[[str], None] = log or (lambda message: None)
    started = float(started_at if started_at is not None else time.time())
    ended = float(exit_time if exit_time is not None else time.time())
    alive = float(alive_seconds if alive_seconds is not None else max(ended - started, 0.0))
    result: dict[str, Any] = {"crashed": False}

    # ① 注入现场时间线·**时机 4／5：终末地关闭**（用户 2026-10-05 要求）。
    #    必须在"等 WER 落盘那 6 秒"**之前**记，时间戳才贴着真实退出时刻。
    code_note = f"，退出码 {exit_code}" if exit_code is not None else ""
    try:
        from .. import injecttrace

        injecttrace.record(config, phase="game-exited", pid=pid,
                           note=f"存活 {alive:.0f} 秒{code_note}", log=emit)
    except Exception as exc:  # noqa: BLE001 —— 取证失败绝不能影响主流程
        emit(f"注入时间线: 记录失败（忽略）: {exc}")

    # ② 等 **6 秒**（2026-10-05 由 3 秒加长）：Windows 的 WER 报告（`AppCrash_*.wer`，
    #    里面写着"故障模块 + 异常代码"）是崩溃取证里最硬的一手材料，而它由 WerFault 在
    #    进程终止后**几秒内**才落盘；等 3 秒时常还没写完 ⇒ "真崩了"被判成"未发现崩溃迹象"。
    time.sleep(6.0)
    try:
        evidence = _evidence.collect_evidence(config, started_at=started, exit_time=ended,
                                    alive_seconds=alive)
    except Exception as exc:  # noqa: BLE001
        emit(f"崩溃监控: 收集现场失败 {exc}")
        return result
    # 把调用方手里的退出码并进证据（`_monitor_process` 有、`start_watch` 没有）——
    # 归因、报告、包内证据都读这一份，避免两处各写一个。
    if exit_code is not None:
        try:
            from .. import diagnostics

            evidence.setdefault("process", {})
            evidence["process"]["exit_code"] = int(exit_code)
            evidence["process"]["exit_text"] = diagnostics.describe_exit_code(int(exit_code))
        except Exception:  # noqa: BLE001
            pass
    try:
        path = _report_io.write_report(config, evidence)
        crashed = _verdict.is_crash(evidence)
        emit(f"崩溃监控: {'检测到崩溃' if crashed else '未检测到崩溃（正常退出）'}，报告: {path.name}")
        result.update({"evidence": evidence, "report": str(path), "crashed": bool(crashed)})
    except Exception as exc:  # noqa: BLE001
        emit(f"崩溃监控: 写报告失败 {exc}")
        return result

    # ③ 注入现场时间线·**时机 5／5：崩溃后**（事后状态：注入库/游戏目录有没有被动过）
    try:
        from .. import injecttrace

        injecttrace.record(config, phase="crash", pid=pid,
                           note=("检测到崩溃" if crashed else "正常退出"), log=emit)
    except Exception as exc:  # noqa: BLE001
        emit(f"注入时间线: 记录失败（忽略）: {exc}")

    # ④ 记一笔"这次启动算成功还是失败"（2026-10-05 用户要求：连续 3 次失败 ⇒ 弹「强力修复」）。
    #    判据在 `record_launch_result` 里复用 `combo_succeeded`，所以**静默闪退也计数**
    #    （不能只数崩溃 —— 反馈者那台一条 WER 都没有，只数崩溃就永远等不到这个弹窗）。
    try:
        result["launch_failure"] = _launch_failures.record_launch_result(config, evidence, log=emit)
    except Exception as exc:  # noqa: BLE001 —— 记账失败绝不影响崩溃取证
        emit(f"崩溃监控: 记录启动结果失败（忽略）: {exc}")

    # ⑤ 崩溃包
    bundle: dict[str, Any] | None = None
    try:
        bundle = _bundle.make_bundle(config, evidence, log=emit)
        result["bundle"] = bundle
        emit(f"崩溃监控: 崩溃包已就绪（含终末地日志 {len(bundle.get('game_logs') or [])} 份）"
             + ("" if crashed else "，正常退出不提示"))
    except Exception as exc:  # noqa: BLE001
        emit(f"崩溃监控: 打包失败 {exc}")

    # ⑥ 崩溃后的**建议**（2026-10-05 用户要求：「崩溃不要卸掉功能，应该弹窗建议清空依赖并
    #    重新下载重试」）。这里**只产出建议、不动任何开关**；点不点由用户决定。
    try:
        advice = _advice.crash_advice(config, evidence)
        if advice:
            result["advice"] = advice
            if isinstance(bundle, dict):
                bundle["advice"] = advice
            emit("崩溃监控: 建议 —— " + str(advice.get("title") or ""))
    except Exception as exc:  # noqa: BLE001 —— 建议算不出来不该影响崩溃包本身
        emit(f"崩溃监控: 生成建议失败（忽略）: {exc}")
    return result




def start_watch(config: AppConfig, *, timeout: float = 6 * 3600.0,
                log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """后台等游戏进程出现→退出，然后自动收集现场并写报告。"""
    if _watch_state._WATCH.get("running"):
        return {"ok": True, "already": True, **_watch_state.watch_state()}

    def _emit(msg: str) -> None:
        _log._log(config, msg)
        if log:
            try:
                log(msg)
            except Exception:  # noqa: BLE001
                pass

    def _worker() -> None:
        _watch_state._WATCH["running"] = True
        deadline = time.time() + timeout
        try:
            # ① 等进程出现
            pid = None
            while time.time() < deadline:
                pids = _procs._process_ids()
                if pids:
                    pid = pids[0]
                    break
                time.sleep(1.0)
            if pid is None:
                _emit("崩溃监控: 等待游戏进程超时，未开始跟踪")
                return
            started = time.time()
            _watch_state._WATCH["pid"] = pid
            _watch_state._WATCH["started_at"] = started
            _emit(f"崩溃监控: 已跟踪 {_constants.GAME_PROCESS} pid={pid}")
            # ★ 采样 + 注入时间线·**时机 3／5：终末地启动后**。2026-10-05 收敛成共用入口：
            #   `arm_runtime_watch()` 重置采样并记下"**注入到底进没进进程**"的那张照片
            #   （看 `expect_missing` —— 非空就等于"XXMI 报告注入成功、进程里却没有它"，
            #   `0xC0000135` 的两种来源由此分开）。
            sample_state = arm_runtime_watch(config, pid, log=_emit)

            # ② 等进程退出 —— **每 5 秒采一次样**（2026-10-01 用户要求"日志包一次抓全"）：
            #    "跑四十多秒就闪退"这种问题，静态快照看不出任何东西；
            #    必须留下**时间线**（哪个模块在哪一秒才加载、内存/句柄怎么涨、日志有没有停）。
            #    采样增量落盘，即使进程被强杀也已写好前面几次。
            while time.time() < deadline:
                if not _procs._process_ids():
                    break
                poll_runtime_watch(config, pid, sample_state, log=_emit)
                time.sleep(1.0)
            exit_time = time.time()
            alive = exit_time - started
            _emit(f"崩溃监控: 游戏已退出（存活 {alive:.0f} 秒），正在收集现场…")
            # ★ 注入现场时间线·**时机 4／5：终末地关闭**（用户 2026-10-05 要求）。
            #   放在"等 WER 落盘那 6 秒"**之前**记，时间戳才贴着真实退出时刻。
            try:
                from .. import injecttrace

                injecttrace.record(config, phase="game-exited", pid=pid,
                                   note=f"存活 {alive:.0f} 秒", log=_emit)
            except Exception as exc:  # noqa: BLE001
                _emit(f"注入时间线: 记录失败（忽略）: {exc}")

            # ③ 收集现场 + 写报告 + 归因 + 记账 + 打崩溃包 + 出建议
            #    —— 全在 `on_game_exit()` 里，**与 `diagnostics._monitor_process` 共用
            #    同一个入口**（判据只有一处）。抽出来之前的教训：这一整套只挂在
            #    `start_watch` 身上，而它只在"以系统默认方式启动 XXMI"那条分支里被调用 ⇒
            #    主路径下从来没有采样/归因/记忆/计数，反馈者崩 5 次都没等到那个弹窗。
            outcome = on_game_exit(config, pid=pid, started_at=started, exit_time=exit_time,
                                   alive_seconds=alive, log=_emit)
            if outcome.get("launch_failure"):
                _watch_state._WATCH["launch_failure"] = outcome["launch_failure"]
            if outcome.get("crashed") and outcome.get("bundle"):
                _watch_state._WATCH["bundle"] = outcome["bundle"]
            if outcome.get("advice"):
                _watch_state._WATCH["advice"] = outcome["advice"]
        except Exception as exc:  # noqa: BLE001
            _emit(f"崩溃监控异常: {exc}")
        finally:
            _watch_state._WATCH["running"] = False
            _watch_state._WATCH["pid"] = None

    thread = threading.Thread(target=_worker, name="emc-crash-watch", daemon=True)
    thread.start()
    _watch_state._WATCH["thread"] = thread
    return {"ok": True, **_watch_state.watch_state()}
