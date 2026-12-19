# SPDX-License-Identifier: AGPL-3.0-only
"""游戏进程监视：开始 / 停止 / 超时，退出判定与退出码解释。

**编排唯一**：这套"发现进程 → 就位运行时取证 → 每轮采样 → 判定退出 → 退出后取证"
的顺序只写在这里（以前分散在 `_monitor_process` 与崩溃域的 `start_watch`）。

⚠️ 两条判据顺序上的教训（改之前先读）：
1. **进程消失时也必须读退出码**（2026-10-05 反馈者 HUAWEI 那台暴露）：进程一退出，
   `process_ids` 下一次轮询就返回空 ⇒ 直接落到"进程名消失"分支 ⇒ 只会写
   `process_disappeared`，退出码永远拿不到。关键事实：**句柄在进程退出后依然有效**
   （只要没 close_handle），`exit_code` 照样读得出 —— 所以先读码，读不到才降级。
2. **拿不到句柄时必须降级为"进程名消失"判据**（2026-10-04）：游戏以管理员运行时
   非提权的我们 `open_handle` 会 Access denied ⇒ 句柄为 None ⇒ 原来的
   `if handle and …` 永远不成立，而 PID 一直非空 ⇒ 连降级分支也走不到 ⇒
   线程空转到超时（默认 1800 秒）才取证。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from ...diag.constants import STILL_ACTIVE
from ...messages import msg
from . import state
from .events import log_event, log_exception
from .exit_codes import describe_exit_code

#: 监视循环的轮询间隔（前 60 秒密一点，之后放宽 —— 游戏起来的前一分钟最要紧）。
FAST_POLL_SECONDS = 0.5
SLOW_POLL_SECONDS = 1.0
FAST_POLL_WINDOW = 60.0


def gone_reason(ports: Any, handle: int | None) -> tuple[str, int | None]:
    """进程**已经不在进程表里**时，尽量用句柄补一个退出码，返回 `(reason, code)`。

    抽成纯函数是为了能离线测：**句柄还在 ⇒ 必须给出 `exit_code=…`**。
    """
    code = ports.processes.exit_code(handle) if handle is not None else None
    if code is not None and code != STILL_ACTIVE:
        return f"exit_code={code}", code
    return "process_disappeared", None


def after_game_exit(ports: Any, config: Any, game_dir: Path | None, *, pid: int | None,
                    started_at: float | None, exit_time: float | None,
                    exit_code: int | None) -> None:
    """游戏退出后的**统一取证**（与崩溃域的监视器共用崩溃域那一个入口）。

    2026-10-05 加。这一整套 —— 采样收尾、注入时间线、证据采集、报告、崩溃归因、
    崩溃记忆与跑通台账、**"连续三次失败"计数**、崩溃包、崩溃后的建议 —— 原先**只挂在**
    崩溃域自己的监视器上，而主路径跑的是监视器 ⇒ 主路径下一次都没跑过。
    现在两个监视器都走这一个入口。
    """
    started = started_at if started_at is not None else (state.game_started_at() or None)
    try:
        ports.observe.on_game_exit(
            config, pid=pid, started_at=started, exit_time=exit_time, exit_code=exit_code,
            log=lambda message: log_event(ports, config, message, category="crash"))
    except Exception as exc:  # noqa: BLE001 —— 取证失败绝不能影响监视器收尾
        log_event(ports, config, f"游戏退出取证失败（忽略）: {exc}", category="crash", level="WARN")


def _arm_runtime(ports: Any, config: Any, pid: int, command_line: str) -> Any:
    """就位运行时取证（采样 + 注入时间线·启动后）。失败返回 None，绝不打断监视。"""
    try:
        return ports.observe.arm_runtime_watch(
            config, pid, command_line=command_line,
            log=lambda message: log_event(ports, config, message, category="crash"))
    except Exception as exc:  # noqa: BLE001 —— 取证失败绝不打断监视
        log_event(ports, config, f"运行时取证: 就位失败（忽略）: {exc}",
                  category="crash", level="WARN")
        return None


def _arm_nr(ports: Any, config: Any) -> None:
    """NR 自动开启：游戏进程刚出现 ⇒ 记下生效那份 ReShade.log 的当前位置。

    2026-10-05 定案：NR 若抢在「第一人称插件的相机 hook」之前激活，那个 hook 会
    error 8 装不上；启动前已把 NeuralUplift 压成 0，这里负责在相机 hook 装好后替用户按一次 NR 键。
    """
    try:
        ports.observe.arm_nr_autostart(
            config, log=lambda message: log_event(ports, config, message, category="dlss5"))
    except Exception as exc:  # noqa: BLE001 —— 补开失败不该影响崩溃取证
        log_event(ports, config, f"NR 自动开启: 就位失败（忽略）: {exc}",
                  category="dlss5", level="WARN")


def _poll_nr(ports: Any, config: Any) -> None:
    try:
        ports.observe.poll_nr_autostart(
            config, log=lambda message: log_event(ports, config, message, category="dlss5"))
    except Exception:  # noqa: BLE001 —— 补开失败绝不影响崩溃取证
        pass


def _poll_runtime(ports: Any, config: Any, pid: int, runtime_state: Any) -> None:
    try:
        ports.observe.poll_runtime_watch(
            config, pid, runtime_state,
            log=lambda message: log_event(ports, config, message, category="crash"))
    except Exception:  # noqa: BLE001 —— 采样失败绝不打断监视
        pass


def monitor_process(ports: Any, config: Any, game_dir: Path | None,
                    image_name: str, timeout: float) -> None:
    """监视游戏进程直到它退出 / 超时；退出后走退出后取证。"""
    from . import postmortem as _postmortem

    log_event(ports, config, "进程监视启动", category="monitor", image=image_name, timeout=timeout)
    found_pid: int | None = None
    game_started_at: float | None = None
    handle: int | None = None
    started = time.monotonic()
    # ★ 运行时取证（2026-10-05）：采样曲线 + 注入现场时间线 + 退出后的统一取证。
    #   ⚠️ 这三样原先**只挂在崩溃域自己的监视器身上**，而主路径跑的是这个函数 ⇒
    #   主路径下从来没有 5 秒采样、没有注入时间线、没有归因与崩溃记忆、
    #   **也没有"连续三次失败"计数**（反馈者的包里连 watch-samples.jsonl 都不存在，
    #   他崩了 5 次都没等到那个弹窗）。现在把它们装进这个**唯一在跑的监视器**里。
    runtime_state: dict[str, Any] | None = None
    degraded_logged = False
    try:
        while time.monotonic() - started < timeout:
            if state.stop_requested():
                log_event(ports, config, "进程监视被请求停止", category="monitor", image=image_name)
                ports.processes.close_handle(handle)
                return
            ids = ports.processes.process_ids(image_name)
            if ids:
                pid = ids[0]
                if found_pid != pid:
                    # 换了 PID（游戏退出后又被启动器拉起）：先把上一个进程句柄关掉再开新的，
                    # 否则每次重启都泄漏一个句柄（2026-10-01 修）。
                    ports.processes.close_handle(handle)
                    found_pid = pid
                    game_started_at = time.time()
                    handle = ports.processes.open_handle(pid)
                    command_line = ports.processes.command_line(pid)
                    # 记下"这次游戏是什么时候起来的" —— 采集层用它判断抓到的日志
                    # 是**本次现场**还是上一次留下的旧文件（2026-10-04 加）。
                    state.mark_game_started(game_started_at)
                    # ★ 注入时间线·**时机 3／5：终末地启动后** + 重置运行时采样
                    runtime_state = _arm_runtime(ports, config, pid, command_line)
                    log_event(ports, config, "检测到游戏进程", category="monitor", image=image_name,
                              pid=pid,
                              # 读不到就把原因写出来（否则"命令行是空的"永远是个谜 ——
                              # 原来那条 wmic 兜底在新系统上必然失败且不留痕迹）
                              command_line=command_line or (
                                  ports.processes.command_line_error() or "（读不到命令行）"))
                    _arm_nr(ports, config)
                # **NR 自动开启**：每轮顺带看一眼（轻量 —— 没有新增日志就立刻返回）。
                _poll_nr(ports, config)
                # ★ 运行时采样：每 5 秒一次（端口内部判间隔）。
                if runtime_state is not None:
                    _poll_runtime(ports, config, pid, runtime_state)
                if handle is None and found_pid is not None and not degraded_logged:
                    # ⚠️⚠️ **拿不到句柄时必须降级**（2026-10-04 修，见模块头的第 2 条）。
                    degraded_logged = True
                    log_event(ports, config, "拿不到游戏进程句柄（多半是它以管理员运行）——"
                                             "改用进程名消失作为退出判据", category="monitor",
                              level="WARN", pid=found_pid)
                if handle is not None and ports.processes.exited(handle):
                    code = ports.processes.exit_code(handle)
                    # 退出码必须**连同人话一起落盘**（2026-10-04）：光一个 3221225781，
                    # 事后要靠人工折成 0xC0000135 再查表才知道是"有 DLL 没加载起来"。
                    log_event(ports, config, "游戏进程已退出", category="crash", image=image_name,
                              pid=pid, exit_code=code, exit_text=describe_exit_code(code))
                    ports.processes.close_handle(handle)
                    _postmortem.capture_postmortem(ports, config, game_dir, f"exit_code={code}", pid=pid)
                    after_game_exit(ports, config, game_dir, pid=pid,
                                    started_at=game_started_at, exit_time=time.time(),
                                    exit_code=code)
                    return
            elif found_pid is not None:
                # ⚠️⚠️ **进程消失时也必须读退出码**（见模块头第 1 条）。
                reason, code = gone_reason(ports, handle)
                if code is not None:
                    extra: dict[str, Any] = {"exit_code": code,
                                             "exit_text": describe_exit_code(code)}
                else:
                    extra = {"note": msg("diag.monitor.exit_code_missing_note")}
                log_event(ports, config, "游戏进程已结束", category="crash", image=image_name,
                          pid=found_pid, **extra)
                ports.processes.close_handle(handle)
                _postmortem.capture_postmortem(ports, config, game_dir, reason, pid=found_pid)
                after_game_exit(ports, config, game_dir, pid=found_pid,
                                started_at=game_started_at, exit_time=time.time(),
                                exit_code=code)
                return
            ports.processes.sleep(FAST_POLL_SECONDS if time.monotonic() - started < FAST_POLL_WINDOW
                                  else SLOW_POLL_SECONDS)
        log_event(ports, config, "进程监视超时", category="monitor", image=image_name, timeout=timeout)
        _postmortem.capture_postmortem(ports, config, game_dir, "monitor_timeout", pid=found_pid)
    except Exception as exc:  # noqa: BLE001
        log_exception(ports, config, "进程监视异常", exc, category="monitor")


def start_process_monitor(ports: Any, config: Any, *, game_dir: Path | None = None,
                          image_name: str = "Endfield.exe", timeout: float = 1800.0) -> bool:
    """起一个后台监视线程（同一时刻只允许一个）。"""
    if not ports.processes.is_windows():
        log_event(ports, config, "非 Windows 平台，跳过进程监视", category="monitor")
        return False
    with state.MONITOR_LOCK:
        current = state.monitor_thread()
        if current is not None and ports.processes.thread_alive(current):
            log_event(ports, config, "进程监视已在运行，跳过重复启动", category="monitor")
            return False
        state.clear_stop()      # 上一轮可能被 stop_process_monitor() 置过位
        thread = ports.processes.start_thread(
            lambda: monitor_process(ports, config, game_dir, image_name, timeout),
            name="endfieldmodcontroller-process-monitor")
        state.set_monitor_thread(thread)
        return True


def stop_process_monitor(ports: Any) -> bool:
    """请求停掉进程监视线程（**关窗口时调**）。

    ⚠️ 这个函数曾经**不存在**，而 `api.shutdown()` 用
    `getattr(diagnostics, "stop_process_monitor", None)` 期望它存在 —— 于是那个
    "停掉后台任务"的动作是**空操作**：监视线程是 daemon、最长跑 1800 秒，
    用户关窗后若进程没真正退出，它还会继续跑完并生成诊断包（2026-10-04 审计发现）。
    """
    state.request_stop()
    thread = state.monitor_thread()
    if thread is not None and ports.processes.thread_alive(thread):
        ports.processes.join_thread(thread, 2.0)
    return True
