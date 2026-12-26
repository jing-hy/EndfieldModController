# SPDX-License-Identifier: AGPL-3.0-only
"""启动顺序（**唯一一处**）：时间线打点 → 数据根搬迁 → 抢锁 → 命令行分流 → 环境清理
→ 建窗 → 覆盖层待命 → 后台任务 → 就绪。

⚠️ 这里的**步骤顺序不能重排**（错一步就会复现真实事故）：
   * 搬迁必须赶在**抢单实例锁、建窗口之前** —— 搬成功了本进程就直接收工；
   * 抢锁必须在建窗之前 —— 否则两个实例都会先弹出窗口再互相退出；
   * 覆盖层只**待命**、不建窗 —— 建窗在覆盖层域的 `service` 里等游戏起来。
每一步都单独吞异常（`# noqa: BLE001`）：任何一项失败都不许挡住用户开程序。
"""
from __future__ import annotations

import json

from ...version import WINDOW_TITLE
from . import bridge_mode as _bridge_mode
from . import lock as _lock
from . import overlay_wiring as _overlay
from . import ports as _ports
from . import shutdown as _shutdown
from . import trace as _trace


def run(ports: _ports.Ports, argv: list[str] | None = None) -> int:
    """跑完整条启动链路；返回退出码（GUI 起来的那些分支走 `shutdown` 里的硬退出）。"""
    argv = list(ports.runtime.command_line() if argv is None else argv)
    # 启动时间线第一点（2026-11-05）：此处距**进程创建**的差值 = onefile 解压 + Python 引导。
    # 之后的点见 api.ui_ready() / api.get_state()，整行由 startup_trace.report_line() 汇总。
    _trace.mark(ports, "entry")
    # 受管 Bridge 后端（由 Tauri 壳先建窗后拉起）必须在搬迁与抢单实例锁之前直接分流：
    # 否则 startup 会把父进程自己的 EndfieldModController 窗口误判成“已有实例”直接退出。
    if "--bridge" in argv:
        return _bridge_mode.run(ports)
    # ① 桌面启动 ⇒ 自动搬到 D 盘（回退 C 盘）、建桌面快捷方式、在那里重启（用户 2026-10-26 要求）。
    #    数据根就是 exe 所在目录，放桌面等于把 config.json / runtime / assets 全铺在桌面。
    #    必须赶在**抢单实例锁、建窗口之前**——搬成功了本进程就直接收工，桌面那份不再运行。
    try:
        _moved = ports.desktop.relocate_if_needed()
        if _moved is not None and _moved.get("ok"):
            return 0
    except Exception:  # noqa: BLE001
        pass
    # ② 被搬过来的新实例：把桌面上那份旧 exe 收掉（用户 2026-10-26 追加要求）。
    #    后台线程带重试地删 —— 桌面那个进程此刻可能还没松手，绝不阻塞界面。
    try:
        ports.desktop.schedule_source_cleanup()
    except Exception:  # noqa: BLE001
        pass
    # 防多开：工具自身也只允许一个实例（用户要求「防多开」）
    try:
        if getattr(ports.config.load(), "single_instance", True) and _lock.already_running(ports):
            if "--cli" in argv:
                ports.runtime.print_line(json.dumps(
                    {"ok": False, "message": "另一个 EndfieldModController 实例正在运行"},
                    ensure_ascii=False,
                ))
            else:
                _lock.warn_already_running(ports)
            return 1
    except Exception:  # noqa: BLE001
        pass

    # 抢到锁之后的任何正常退出都要还锁（`os._exit` 那条路已在下面显式调用）
    ports.runtime.at_exit(lambda: _lock.release(ports))

    api = ports.application.create_api()
    _trace.mark(ports, "api")

    if "--cli" in argv:
        # 控制台默认是 GBK：`get_state` 里带 "⇒" 这类字符会让 print 直接抛 UnicodeEncodeError
        #（2026-10-26 实测：exe --cli 崩在 position 9833，一个箭头就把诊断命令干掉了）。
        # 诊断输出本来就是给人看的，切 UTF-8 + replace，宁可显示成"?"也别崩。
        ports.runtime.stdout_utf8()
        ports.runtime.print_line(json.dumps(api.get_state(), ensure_ascii=False, indent=2))
        _lock.release(ports)
        return 0

    if not ports.webview.available():
        ports.runtime.print_line("pywebview is not installed. Run: pip install -r requirements.txt")
        _lock.release(ports)
        return 1

    # **清理 onefile 的环境变量残留**（2026-10-01 用户实测到弹窗
    # `Warning / Failed to remove temporary directory: …\Temp\_MEI0002b002`）：
    # ① 从本进程环境里删掉 `_MEIxxxx` / `_PYI_*` → 之后启动的子进程不再继承（一处修全部）；
    # ② 清掉以前没删掉、堆在 %TEMP% 里的 `_MEI*` 目录（删不掉就跳过）。
    # 两段的完整说明见 `shell/temp.py` 的模块文档与 `cleanup_stale_mei_dirs`。
    try:
        leaked = ports.temp.drop_leaked_env()
        if leaked:
            ports.logs.append(api.config, f"启动自检: 已清理 onefile 环境变量残留 {leaked}")
        # 历史 _MEI* 目录清理放到后台线程，避免大量残留阻塞出窗
        def _bg_cleanup_mei() -> None:
            try:
                stale = ports.temp.cleanup_stale_mei_dirs()
                if stale:
                    ports.logs.append(
                        api.config,
                        f"启动自检: 清理了 {len(stale)} 个上次没删掉的 PyInstaller 临时目录（{', '.join(stale[:4])}…）",
                    )
            except Exception:  # noqa: BLE001
                pass

        ports.runtime.spawn(_bg_cleanup_mei, name="cleanup-mei") if hasattr(ports.runtime, "spawn") else _bg_cleanup_mei()
    except Exception:  # noqa: BLE001
        pass

    # 窗口的初始背景色：按主题给（WebView2 初始化那 1~2 秒的空窗期直接就是主题色，
    # 详见 `shell/webview.py` 的注释与 `background_color()`）。
    theme = str(getattr(api.config, "theme", "light") or "light")

    # Lite 的窗口标题加「（轻量版）」后缀（`WINDOW_TITLE` 本身不动，Universal 照旧）。
    window_title = f"{WINDOW_TITLE}（轻量版）" if ports.environment.is_lite() else WINDOW_TITLE
    window = ports.webview.create_main_window(
        window_title,
        str(ports.paths.index_html()),
        api,
        ports.webview.background_color(theme),
    )

    # ── 统一面板（外部覆盖层，2026-11-29）─────────────────────────────────────
    # 待命只**构造控制器**（不建窗）；支持开关热启停，生命周期编排在 service.py 一处。
    overlay_service = _overlay.create_controller(ports, api)

    _trace.mark(ports, "window")

    # ── 启动时清理过期的运行日志（2026-11-28 用户要求：「自动清理运行日志」）──
    #    开关 / 保留天数在 设置 → 通用 → 运行日志；只动 runtime\logs 下的文件。
    #    放到后台执行，避免目录遍历推迟 webview.start() 启动渲染进程。
    def _bg_auto_clear_logs() -> None:
        try:
            cleaned = ports.logs.auto_clear(api.config)
            if cleaned.get("removed"):
                ports.logs.append(
                    api.config,
                    f"启动清理：删除 {len(cleaned['removed'])} 个超过 "
                    f"{cleaned.get('kept_days')} 天的运行日志",
                )
        except Exception as exc:  # noqa: BLE001 —— 清理失败绝不能挡住启动
            try:
                ports.logs.append(api.config, f"WARN 启动清理旧日志失败（忽略）: {exc}")
            except Exception:  # noqa: BLE001
                pass

    try:
        if hasattr(ports.runtime, "spawn"):
            ports.runtime.spawn(_bg_auto_clear_logs, name="cleanup-logs")
        else:
            _bg_auto_clear_logs()
    except Exception:  # noqa: BLE001
        pass

    # ── 本机无障碍 / 自动化通道（2026-11-17 用户要求：「能有个 api 或者命令行，
    #    允许 ai 操作 ui，比如切换页面，点击开关，滑动这种」）──────────────
    # 2026-11-28 用户要求「那个 api 接口要留个开关，默认关闭」⇒ 只有 ui_api_enabled=true
    # 才监听端口；端口 0 = 随机。只绑 127.0.0.1 + 随机 token（写进
    # runtime/_state/ui_api.json，`scripts/ui_ctl.py` 读它）。
    # 端口被占 / 起不来只写一条日志，**绝不能挡住用户开程序**。
    try:
        if bool(getattr(api.config, "ui_api_enabled", False)):
            ports.automation.start(
                api.config,
                log=lambda message: ports.logs.append(api.config, message),
                port=int(getattr(api.config, "ui_api_port", 0) or 0),
            )
        else:
            ports.logs.append(
                api.config,
                "本机 Web 服务（UI 自动化）未启用 —— 设置 → Web 服务 里可以打开",
            )
    except Exception as exc:  # noqa: BLE001
        try:
            ports.logs.append(api.config, f"WARN 无障碍通道没能启动（忽略）: {exc}")
        except Exception:  # noqa: BLE001
            pass

    # ⚠️ 关窗口的语义与两版卡死的来龙去脉见 `overlay_wiring.on_closing` 的注释。
    ports.webview.attach_closing(window, _overlay.on_closing(overlay_service))

    if overlay_service is not None:
        # GUI 起来之后再启动监督线程（与拆包前 `_overlay_ready` 的时机一致）
        ports.webview.start(overlay_service.start)
    else:
        ports.webview.start()
    # 关闭窗口后必须真的退出：后台还可能有下载/监控类工作线程，
    # 用 os._exit 兜底，避免 pythonw 变成关不掉的僵尸进程（占着端口）。
    _shutdown.run(ports, api, overlay_service)
    return 0
