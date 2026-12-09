# SPDX-License-Identifier: AGPL-3.0-only
"""退出后取证：**采集清单 + 时间线 + 取证条目装配**（游戏退出 / 崩溃包入口）。

⚠️ **正常退出不打完整诊断包**（2026-10-04 修）：原来无论什么原因都会走到
`create_diagnostic_bundle()` —— 于是"每次正常退出游戏"都在 logs 目录留下一个几十 MB 的
`diagnostics-<stamp>.zip`（而崩溃域在真崩溃时还会再打一个 `crash-*.zip`，
一次崩溃两个大包、正常退出也堆包）。现在：只有**异常退出/超时**才打包，
正常退出（`exit_code=0` 且没有崩溃特征）只写日志与尾巴文件。

⚠️ **2026-10-04 扩充**（用户原话：「日志包尽量多塞东西，**不要老是判据不够**」）：
  * 每条采集都进 `capture-manifest.txt`（"没有现场" vs "没去抓"必须能分开）；
  * `ReShade.log` **多候选**：它按 `RESHADE_BASE_PATH_OVERRIDE` 落在 `runtime\\reshade\\`，
    只抓游戏目录等于整条丢失（issue #13 缺陷三，2026-10-04 实测再次复现）；
  * 补 `Player.log`（Unity 侧最后几句话 —— 区分"崩了"与"被外部结束"的关键）；
  * EFMI 与 3DMigoto **两侧**日志都抓，并标出"是不是本次运行写过的"（旧日志
    被当现场用比没有更危险：那份 12.6 MB 的 `d3d11_log.txt` 半小时没变过）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import clocks
from .collect import capture_tail, manifest_text, new_manifest
from .events import log_event, log_exception
from .exit_codes import describe_reason, is_normal_exit_reason
from .ports import Ports


def try_capture(ports: Ports, config: Any, what: str, func: Any, *args: Any, **kwargs: Any) -> Any:
    """跑一段采集；**失败只记一条日志，绝不让它中断其余采集**。

    issue #13 的核心教训：`log_efmi_state` 整个函数体包在一个 `try` 里，
    `staging_root.iterdir()` 一处抛 `FileNotFoundError` ⇒ 后面 `loader_debug.log` /
    `d3d11_log.txt` 的采集**一行都没执行**，而在最需要现场的那一次崩溃包里，
    取证代码自己整段放弃了。
    """
    try:
        return func(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001
        log_exception(ports, config, f"采集失败: {what}", exc, category="diag")
        return None


def record_trace_phase(ports: Ports, config: Any, phase: str, pid: int | None, note: str) -> None:
    """记一张"注入现场照片"；失败绝不影响主流程。"""
    try:
        ports.observe.record_trace(config, phase, pid, note)
    except Exception as exc:  # noqa: BLE001
        log_event(ports, config, f"注入时间线: 记录 {phase} 失败（忽略）",
                  category="monitor", error=str(exc))


def capture_postmortem(ports: Ports, config: Any, game_dir: Path | None, reason: str,
                       *, pid: int | None = None) -> None:
    """游戏退出后收集现场（见模块头两条口径）。"""
    from . import bundle as _bundle
    from . import efmi as _efmi

    stamp = clocks.file_stamp()
    target_dir = ports.paths.logs_dir(config)
    manifest = new_manifest()
    lite = ports.observe.is_lite()

    # ⓪ 注入现场时间线·**时机 4/5：终末地关闭**（2026-10-07 补记）。
    #    ⚠️ **为什么要补在这里**：2026-10-07 两个反馈者（华硕 / issue #16 xingluo667）
    #    的诊断包里 `injection-trace.jsonl` 只有 `launch-begin` 与 `game-started` 两种时机，
    #    **`game-exited` / `crash` 一条都没有** —— 而这两张正是"游戏退出那一刻谁在进程里、
    #    注入库与游戏目录有没有被动过"的唯一现场。缺了它，`0xC0000135`（运行期某个
    #    `LoadLibrary` 失败）这类问题就只能一直猜，连"是不是中途被改坏了"都分不出来。
    #    根因是**取证走了两条路**：崩溃域 `postmortem()` 里那两个时机（步骤 ①/③）
    #    在实际生效的这条 monitor 路径上**从来没被调用过**，走的是这个函数。
    #    判据只该有一处 ⇒ 补在这里，与另一边共用同一个时间线记录入口。
    record_trace_phase(ports, config, "game-exited", pid, f"退出：{reason}")

    # ① ReShade 日志（多候选，文件名带来源标签，谁也不覆盖谁）
    #    轻量版不含 ReShade：候选函数在 Lite 下返回空，这里再包一层，避免"兼容旧名"那段
    #    把游戏目录里的 ReShade.log 采进包。
    if not lite:
        for label, source in try_capture(ports, config, "ReShade 候选路径",
                                         ports.files.reshade_log_candidates, config, game_dir) or []:
            arc = f"logs/ReShade-{label}-{stamp}.log"
            try_capture(ports, config, arc, capture_tail, ports, source,
                        target_dir / f"ReShade-{label}-{stamp}.log",
                        lines=800, manifest=manifest, arcname=arc)
        # 兼容旧名字 `ReShade-<stamp>.log`（issue #13 的反馈者按这个找过），仅在游戏目录那份存在时
        game_reshade = (Path(game_dir) / "ReShade.log") if game_dir else None
        if game_reshade is not None and ports.files.is_file(game_reshade):
            try_capture(ports, config, "ReShade-<stamp>", capture_tail, ports, game_reshade,
                        target_dir / f"ReShade-{stamp}.log", lines=800,
                        manifest=manifest, arcname=f"logs/ReShade-{stamp}.log")

    # ② EFMI / 3DMigoto 两侧的日志与 ini
    for label, source in try_capture(ports, config, "EFMI 日志候选",
                                     ports.files.efmi_log_candidates, config) or []:
        source = Path(source)
        arc = f"logs/{source.stem}-{label}-{stamp}{source.suffix}"
        try_capture(ports, config, arc, capture_tail, ports, source,
                    target_dir / f"{source.stem}-{label}-{stamp}{source.suffix}",
                    lines=500, manifest=manifest, arcname=arc)

    # ③ Unity 的 Player.log / Player-prev.log（游戏自己写的最后几句话）
    for path in try_capture(ports, config, "Player.log 候选",
                            ports.files.player_log_candidates) or []:
        path = Path(path)
        arc = f"player/{path.parent.name}-{path.name}"
        try_capture(ports, config, arc, capture_tail, ports, path,
                    target_dir / f"player-{path.parent.name}-{path.name}",
                    lines=400, manifest=manifest, arcname=arc)

    # ④ 游戏目录里的 loader 残留（System32 那份 loader_debug.log 也看一眼）
    probes = try_capture(ports, config, "EFMI 路径", ports.files.efmi_probe_paths, config) or {}
    loader_dir = probes.get("loader_dir")
    if loader_dir is not None:
        for name in ("loader_debug.log", "mc_bootstrap.log", "inject_order.txt"):
            arc = f"logs/{name}-{stamp}"
            try_capture(ports, config, arc, capture_tail, ports, Path(loader_dir) / name,
                        target_dir / f"{name}-{stamp}", lines=500,
                        manifest=manifest, arcname=arc)
    try_capture(ports, config, "loader_debug(System32)", capture_tail, ports,
                ports.paths.windir() / "System32" / "loader_debug.log",
                target_dir / f"loader_debug-system32-{stamp}.log", lines=500,
                manifest=manifest, arcname=f"logs/loader_debug-system32-{stamp}.log")

    # ⑤ EFMI 状态（路径以 config 为准；内部三路各自独立兜底）
    try_capture(ports, config, "EFMI 状态", _efmi.log_efmi_state, ports, config)

    # ⑥ 注入现场时间线·**时机 5/5：崩溃后**（事后状态：注入库/游戏目录有没有被动过）。
    #    放在"分叉（正常退出 / 打诊断包）之前"⇒ 两条路都会记上这一张。
    record_trace_phase(ports, config, "crash", pid, f"事后状态（{reason}）")

    if is_normal_exit_reason(reason):
        # 正常退出不打包，但**采集清单仍然落盘**（下次排查能看出"当时抓了什么"）
        try:
            ports.files.write_text(target_dir / f"capture-{stamp}.txt", manifest_text(manifest))
        except OSError:
            pass
        log_event(ports, config, "游戏正常退出（不生成诊断包）", category="monitor", reason=reason)
        return
    capture_windows_events(ports, config)
    bundle = _bundle.create_diagnostic_bundle(ports, config, game_dir=game_dir,
                                              note=f"auto-postmortem: {describe_reason(reason)}",
                                              manifest=manifest)
    log_event(ports, config, "已生成诊断包", category="crash", path=bundle, reason=reason)


def capture_windows_events(ports: Ports, config: Any) -> None:
    """把"游戏之外"的现场落一份到 `logs\\windows-events-<stamp>.log`。

    ⚠️ **2026-10-04 改**：原实现是"抓到内容才写文件、抓不到就静默 return" ——
    于是包里既没有事件文件、也没有任何说明，看包的人分不清"这台机器没有崩溃事件"
    和"我们没抓成功"。这两者在归因上完全相反（没有 WER/Application Error 事件
    恰恰能说明**进程不是自己崩的，而是被外部结束的**）。
    现在**永远写文件**：抓到就写事件，抓不到就写明原因或"近 60 分钟内没有相关事件"。
    """
    from .environment import collect_environment_report

    if not ports.processes.is_windows():
        return
    stamp = clocks.file_stamp()
    text, error = collect_environment_report(ports, config, None)
    target = ports.paths.logs_dir(config) / f"windows-events-{stamp}.log"
    try:
        ports.files.write_text(target, text + (f"\n[采集提示] {error}\n" if error else ""))
        log_event(ports, config, "已捕获 Windows 现场（事件/服务/转储）", category="crash",
                  path=target, error=error or "")
    except OSError:
        return
