# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层接线（**原样搬家**）：待命 / 建窗 / 监督 / 就绪四段。

⚠️ 本文件是从 `app.py` **原样搬**出来的（卡 #38）：注释与语句顺序一字未改，仍然调用现有
   `overlay_host` / `overlay_api` 的符号（经 `ports.overlay` 薄转发）。覆盖层域自己的分层
   由另一路并行做，**这里不提前改成新服务对象** —— 那一步由主控合卡后统一接线。
   **函数名沿用拆包前的 `_overlay_create` / `_overlay_supervisor` / `_overlay_ready`**：
   这样注释里的互相引用（「见下面的 `_overlay_supervisor`」）不需要改写，#39 合并后由主控统一接线。

为什么面板不随管理器启动（用户要求：「同一面板应该在游戏启动后再启动」）：
   * 准备好 js_api 与宿主对象（此时**还没有窗口**）；
   * 真正的透明置顶窗口留到监督线程检测到终末地在跑、且门禁通过再创建，
     所以管理器先起来时屏幕上不会多一个窗口，也没有常驻的 WebView2 实例。
"""
from __future__ import annotations

from typing import Any

from . import ports as _ports


class OverlaySession:
    """待命中的覆盖层：把原来 `main()` 里的几个闭包变量收成一处（**纯数据，无判断**）。"""

    __slots__ = ("html", "api", "host", "stop", "window", "failed")

    def __init__(self, ports: _ports.Ports) -> None:
        self.html: Any = None
        self.api: Any = None
        self.host: Any = None
        self.stop = ports.runtime.new_event()
        self.window: Any = None
        self.failed = False


def standby(ports: _ports.Ports, api: Any) -> OverlaySession:
    """待命段：**只**准备 js_api 与宿主对象（不建窗、不起线程）。"""
    # ── 统一面板（外部覆盖层，2026-11-29）─────────────────────────────────────
    # 面板不再住在 ReShade 里；而且**不随管理器启动**（用户要求：「同一面板应该在游戏启动后
    # 再启动」，参考 Poser 那种"跟着游戏走"的形态）。这里只做待命：
    #   * 准备好 js_api 与宿主对象（此时**还没有窗口**）；
    #   * 真正的透明置顶窗口留到监督线程检测到终末地在跑再创建（见下面的 _overlay_supervisor），
    #     所以管理器先起来时屏幕上不会多一个窗口，也没有常驻的 WebView2 实例。
    session = OverlaySession(ports)
    backend = str(getattr(api.config, "panel_backend", "overlay") or "overlay").strip().lower()
    if backend == "overlay" and bool(getattr(api.config, "panel_enabled", True)):
        try:
            session.html = ports.overlay.html_path()
            if ports.overlay.html_ready():
                panel_hotkey = str(
                    getattr(api.config, "panel_hotkey", "") or ports.overlay.default_hotkey()
                )
                session.api = ports.overlay.create_api(
                    api,
                    hotkey=panel_hotkey,
                    scale=float(getattr(api.config, "panel_scale", 1.0) or 1.0),
                )

                def _save_panel_position(x: int, y: int) -> None:
                    """拖动结束把位置记住（下次呼出还在原处）。"""
                    try:
                        api.config.panel_x = int(x)
                        api.config.panel_y = int(y)
                        api.config.save()
                    except Exception:  # noqa: BLE001
                        pass

                session.host = ports.overlay.create_host(
                    None,   # 窗口等游戏起来再建（2026-11-29）
                    hotkey=panel_hotkey,
                    # 浅色面板在深色游戏画面上需要更实一点，否则透出来的画面会压过文字
                    alpha=(
                        ports.overlay.panel_alpha_light()
                        if str(getattr(api.config, "theme", "light") or "light") == "light"
                        else ports.overlay.panel_alpha()
                    ),
                    # 面板宽度按逻辑像素设计，显示时再乘显示器 DPI（见 overlay_host._dpi_scale）
                    scale=float(getattr(api.config, "panel_scale", 1.0) or 1.0),
                    log=lambda message: ports.logs.append(api.config, message),
                    on_moved=_save_panel_position,
                )
                # 上次拖到的位置（0/0 = 还没拖过，按屏幕右侧自动摆放）
                session.host.set_fixed_position(
                    int(getattr(api.config, "panel_x", 0) or 0),
                    int(getattr(api.config, "panel_y", 0) or 0),
                )
                session.api.bind_host(session.host)
            else:
                ports.logs.append(
                    api.config, f"统一面板未构建（缺 {session.html}），本次不提供游戏内面板"
                )
        except Exception as exc:  # noqa: BLE001 - 面板不可用绝不能挡住主程序
            session.window = None
            session.host = None
            session.api = None
            try:
                ports.logs.append(api.config, f"统一面板初始化失败（忽略）：{exc}")
            except Exception:  # noqa: BLE001
                pass
    return session


# ⚠️⚠️ **关窗口不再做任何拦截**（2026-10-03 用户拍板：「**如果难搞就直接不要那个弹窗了**」）。
#
# 这个功能前后试了两版，**两版都会卡死**，所以按用户的话直接砍掉：
#   ① 第一版：`closing` 返回 False 取消关闭 + `evaluate_js("window.mcAskExit()")`
#      让前端弹确认框。实测「点了关闭没反应、也没弹窗」——因为前端当时**根本没定义**
#      `window.mcAskExit`（后端一直在等一个不存在的回调）。
#   ② 第二版：补上前端弹窗 + 后端超时放行。实测**仍然卡死** ——
#      `closing` 一旦返回 False，pywebview 就进入收尾流程，此刻前端再
#      `await call("confirm_exit")`，桥可能已经断了、永远等不到返回，
#      而窗口又处在"被拒绝关闭"的状态。
# 结论：**在 pywebview 的 `closing` 里做异步交互本身就不稳**。
# 代价说明：下载中关窗口**不再提示**（已下载的部分会保留，下次从断点继续），
# 换来的是**任何时候都关得掉**——这个取舍是用户定的。
#
# （保留 `active_download_count` / `confirm_exit` 等能力，将来若要用原生
#  `MessageBoxW` 同步弹框可以接上；本次不接，见 app.py 里的 `_ask_native` 注释。）
def _on_closing_handler(session: OverlaySession):
    """关主窗时的收尾：**先停监督线程、再销毁面板窗口**，然后才允许关闭。"""

    def _on_closing():
        # ⚠️⚠️ 2026-11-29 用户实测「管理器启动不起来」的根因就在这里：
        #   面板窗口（hidden）还活着时关主窗口，pywebview 的 GUI 循环**不会退出**
        #   ⇒ 进程留在后台、继续持有 `.mc.lock` ⇒ 下一次启动被防多开挡掉
        #   （日志原文：`已有实例在运行 → 本次启动退出（防多开）`，用户看到的就是"点了没反应"）。
        #   所以关主窗口这一下，必须先把面板窗口销毁、把监督线程停掉。
        try:
            session.stop.set()
        except Exception:  # noqa: BLE001
            pass
        try:
            panel_window = session.window
            if panel_window is not None:
                panel_window.destroy()
                session.window = None
        except Exception:  # noqa: BLE001
            pass
        try:
            if session.host is not None:
                session.host.stop()
        except Exception:  # noqa: BLE001
            pass
        # ⚠️ pywebview 的语义（event.py `Event.set()`）：`return len(false_values) != 0`
        #   ⇒ **回调返回 False 才表示"取消关闭"**；返回 True / 不返回 = 允许关闭。
        #   所以这里必须返回 True（2026-11-29 一度改成 False，反而把 × 变成了"点了没反应"）。
        return True

    return _on_closing


def _overlay_create(session: OverlaySession, ports: _ports.Ports, api: Any) -> bool:
    """终末地起来后再创建覆盖层窗口（只建一次），建完绑句柄 + 注册热键。"""
    if session.window is not None:
        return True
    try:
        window = ports.webview.create_overlay_window(
            "统一面板", str(session.html), session.api
        )
        session.window = window
        session.host.attach(window)
        info = session.host.bind()
        if not info.get("ok"):
            ports.logs.append(api.config, f"统一面板窗口不可用：{info.get('error')}")
            return False
        session.host.start_hotkey()
        # 2026-11-29 用户要求「进游戏应该默认显示」：建窗/绑好后**直接显示**一次，
        # 不用先按热键；之后热键仍然是显示↔隐藏的切换。
        try:
            session.host.show()
        except Exception as exc:  # noqa: BLE001
            ports.logs.append(api.config, f"统一面板首次显示失败（忽略）：{exc}")
        ports.logs.append(
            api.config,
            "统一面板已随游戏启动（"
            f"{getattr(api.config, 'panel_hotkey', '') or ports.overlay.default_hotkey()} 呼出）",
        )
        return True
    except Exception as exc:  # noqa: BLE001
        try:
            ports.logs.append(api.config, f"统一面板创建失败（忽略）：{exc}")
        except Exception:  # noqa: BLE001
            pass
        return False


def _overlay_supervisor(session: OverlaySession, ports: _ports.Ports, api: Any) -> None:
    """等游戏启动 + **门禁通过** → 建面板；游戏退出 → 收起。

    用户要求：「同一面板应该在游戏启动后再启动」——管理器先起来时**不该**在屏幕上
    多一个窗口/WebView2 实例；终末地一启动，面板才创建（隐藏待命），热键同时可用。
    轮询 2 秒一次（`game_running` 是枚举窗口，开销小）。

    ⚠️ 只"进程出现"还不够（用户 2026-11-29：「学一下 poser，现在统一管理器出现太早了」）：
    Poser 要找到 GameAssembly 且 runtime ready（约 9 秒）才起 GUI —— 我们也一样，
    **游戏连续运行够 `OVERLAY_READY_DELAY` 秒**才建窗；加载界面阶段按热键不会有反应。

    ⚠️ 只"够久"也还不够（用户 2026-12-04：「现在 emc 只要启动后看到有终末地，不管有没有
    注入 xxmi、是不是 emc 启动的，就直接开统一管理器」）：**手动双击游戏**、或者 XXMI 没注入
    成功时，面板切档和发 F10 全是空转。所以还要过 `overlay_host.evaluate_overlay_gate`：
    必须有本次「一键启动」记录 + XXMI 在跑 + 进程里真注入了 d3d11.dll 才建窗。
    """

    def _note(message: str) -> None:
        try:
            ports.logs.append(api.config, "统一面板：" + message)
        except Exception:  # noqa: BLE001 - 记日志失败不能挡监督线程
            pass

    running_since = 0.0
    gate_reason = ""            # 上一次的门禁理由（只在变化时写日志，避免每 2 秒刷一条）
    # ★ 2026-12-06：门禁的两条证据都改成「**本次启动期间见过就算**」——
    #   XXMI 拉起游戏后会自己退出；注入也在游戏早期的才能顺利采到模块。
    xxmi_seen = False
    injected_seen = False
    last_gate_check = 0.0       # 门禁节流：枚举模块 + tasklist 不该每 2 秒都做一次
    gate_interval = 5.0
    while not session.stop.is_set():
        running = False
        pids: list[int] = []
        try:
            state = api.game_running()
            running = bool(state.get("running"))
            pids = [int(pid) for pid in (state.get("pids") or [])]
        except Exception:  # noqa: BLE001
            running = False
            pids = []
        now = ports.runtime.monotonic()
        if running and not running_since:
            running_since = now
        elif not running:
            running_since = 0.0
            gate_reason = ""
            xxmi_seen = False
            injected_seen = False
            try:
                ports.launch.forget_watch_evidence()   # pid 会复用，游戏退出就清证据
            except Exception:  # noqa: BLE001
                pass
        ready = running and ports.overlay.ready(running_since, now)
        if ready and session.window is None and not session.failed:
            if (now - last_gate_check) >= gate_interval:
                last_gate_check = now
                if any(ports.overlay.injected_in_process(pid) for pid in pids):
                    injected_seen = True
                if not xxmi_seen:
                    # 先看「这一趟拉起过 XXMI」的记录；再兜底轮询进程（XXMI 可能还没退出）。
                    if float(getattr(api, "_xxmi_launched_at", 0.0) or 0.0) > 0.0:
                        xxmi_seen = True
                    else:
                        try:
                            xxmi_seen = bool(ports.launch.xxmi_process_running(api.config))
                        except Exception:  # noqa: BLE001
                            xxmi_seen = False
                decision = ports.overlay.evaluate_gate(
                    running=running,
                    running_since=running_since,
                    now=now,
                    launch_intent_at=float(getattr(api, "_launch_intent_at", 0.0) or 0.0),
                    xxmi_seen=xxmi_seen,
                    injected=injected_seen,
                )
                reason = str(decision.get("reason") or "")
                if decision.get("show"):
                    gate_reason = ""
                    if not _overlay_create(session, ports, api):
                        session.failed = True
                elif reason != gate_reason:
                    gate_reason = reason
                    _note("本次不显示面板 —— " + reason)
        elif not running and session.window is not None:
            try:
                session.host.hide()
            except Exception:  # noqa: BLE001
                pass
        session.stop.wait(2.0)


def _overlay_ready(session: OverlaySession, ports: _ports.Ports, api: Any) -> None:
    """GUI 就绪：**不建窗**，只起监督线程等游戏起来。

    窗口要等游戏运行时才创建（`_overlay_create`），这是 2026-11-29 用户要求
    「同一面板应该在游戏启动后再启动」的落点。
    """
    if session.host is None:
        return
    try:
        ports.logs.append(
            api.config,
            "统一面板待命：只有从管理器启动、且 XXMI 注入生效后才创建（游戏内按热键呼出）",
        )
    except Exception:  # noqa: BLE001
        pass
    ports.runtime.start_thread(
        "mc-overlay-supervisor", lambda: _overlay_supervisor(session, ports, api)
    )
