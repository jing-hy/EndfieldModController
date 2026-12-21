# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层服务的**生命周期编排**：待命 → 等游戏 + 过门禁 → 建窗 → 退出收尾。

这是整条覆盖层流程**唯一**的一份编排（以前散在 `app.py` 的 `_overlay_ready` /
`_overlay_supervisor` / `_overlay_create` / `_on_closing` 四处）。门面 `create_service`
只负责注端口，顺序全在这里。
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable, Protocol

from . import gate as _gate
from . import host as _host
from . import hotkey as _hotkey
from . import ports as _ports
from . import style as _style

#: 监督线程轮询间隔（`game_running` 是枚举窗口，开销小）。
POLL_SECONDS = 2.0


class PanelApi(Protocol):
    """覆盖层窗口上挂的那个 js_api（形状由 `usecases/panel/api.py` 实现）。

    服务只需要三个口：接宿主、每次呼出记一次、退出收尾 —— 其余方法由前端调。
    """

    def bind_host(self, host: Any) -> None: ...

    def note_panel_shown(self) -> dict[str, Any]: ...

    def shutdown(self) -> None: ...


class OverlayService:
    """盖在游戏上的一层窗口：谁在什么时候建窗、什么时候收起，只看这一个对象。"""

    def __init__(
        self,
        config: Any,
        ports: _ports.Ports,
        *,
        make_panel_api: Callable[[], PanelApi],
        log: Callable[[str], None] | None = None,
        poll_seconds: float = POLL_SECONDS,
        ready_delay: float = _gate.OVERLAY_READY_DELAY,
        injection_grace: float = _gate.INJECTION_GRACE,
    ) -> None:
        self._config = config
        self._ports = ports
        self._make_panel_api = make_panel_api
        self._log = log or (lambda message: None)
        self._poll = max(0.05, float(poll_seconds))
        #: 「游戏稳定运行够久」的判据（默认沿用 OVERLAY_READY_DELAY，见 usecases/overlay/gate.py）
        self._ready_delay = float(ready_delay)
        #: 「还没看到注入」要等多久才算真没注入（见 gate.evaluate_overlay_gate）
        self._injection_grace = float(injection_grace)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._panel: PanelApi | None = None
        self._host: _host.OverlayHost | None = None
        self._window: Any = None
        self._failed = False
        self._hotkey = str(getattr(config, "panel_hotkey", "") or _hotkey.DEFAULT_HOTKEY)
        # 门禁状态（监督线程里读写）
        self._running_since = 0.0
        self._gate_reason = ""
        self._xxmi_seen = False
        self._injected_seen = False
        self._injection_unreadable = False
        self._last_gate_check = 0.0
        self._shown_this_session = False

    # -- 生命周期 ------------------------------------------------------------

    def start(self) -> None:
        """待命：**不建窗**，只把面板 js_api 与宿主对象准备好，然后起监督线程。

        2026-11-29 用户要求「同一面板应该在游戏启动后再启动」：管理器先起来时屏幕上
        不该多一个窗口，也没有常驻的 WebView2 实例 —— 真正的透明置顶窗口留到监督线程
        检测到终末地在跑、且过了门禁再创建。
        """
        if self._thread is not None:
            return
        backend = str(getattr(self._config, "panel_backend", "overlay") or "overlay").strip().lower()
        if backend != "overlay" or not bool(getattr(self._config, "panel_enabled", True)):
            self._log(f"统一面板未启用（backend={backend or '空'}），本次不提供游戏内面板")
            return
        try:
            self._prepare()
        except Exception as exc:  # noqa: BLE001 - 面板不可用绝不能挡住主程序
            self._panel = None
            self._host = None
            self._window = None
            self._log(f"统一面板初始化失败（忽略）：{exc}")
            return
        if self._host is None:
            return
        self._log("统一面板待命：只有从管理器启动、且 XXMI 注入生效后才创建（游戏内按热键呼出）")
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._supervise, name="mc-overlay-supervisor", daemon=True,
        )
        self._thread.start()

    def shutdown(self) -> None:
        """停监督线程 + 销毁窗口 + 注销热键。

        ⚠️⚠️ 2026-11-29 用户实测「管理器启动不起来」的根因就在这里：
          面板窗口（hidden）还活着时关主窗口，pywebview 的 GUI 循环**不会退出**
          ⇒ 进程留在后台、继续持有 `.mc.lock` ⇒ 下一次启动被防多开挡掉
          （日志原文：`已有实例在运行 → 本次启动退出（防多开）`，用户看到的就是"点了没反应"）。
          所以关主窗口这一下，必须先把面板窗口销毁、把监督线程停掉。
        """
        self._stop.set()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=self._poll + 1.0)
        window = self._window
        self._window = None
        if window is not None:
            try:
                self._ports.shell.destroy_window(window)
            except Exception:  # noqa: BLE001
                pass
        if self._host is not None:
            try:
                self._host.stop()
            except Exception:  # noqa: BLE001
                pass
        if self._panel is not None:
            try:
                self._panel.shutdown()
            except Exception:  # noqa: BLE001
                pass

    def set_hotkey(self, hotkey: str) -> str:
        """热更新面板呼出/收起热键（若宿主已建窗并挂着热键则立刻重注册）。"""
        self._hotkey = str(hotkey or _hotkey.DEFAULT_HOTKEY)
        host = self._host
        if host is not None:
            return host.set_hotkey(self._hotkey)
        return self._hotkey

    def status(self) -> dict[str, Any]:
        """诊断用：这条链上每一步的实况（日志里那条"面板没出来"要能一眼定位到哪一步）。"""
        host = self._host
        page_ready = False
        page_path = ""
        try:
            page_ready = bool(self._ports.shell.page_ready())
            page_path = str(self._ports.shell.html_path())
        except Exception:  # noqa: BLE001
            pass
        return {
            "started": self._thread is not None,
            "page_ready": page_ready,
            "page": page_path,
            "window": self._window is not None,
            "failed": self._failed,
            "visible": bool(host.visible) if host is not None else False,
            "hwnd": int(host.hwnd) if host is not None else 0,
            "hotkey": self._hotkey,
            "gate_reason": self._gate_reason,
            "running_since": self._running_since,
            "xxmi_seen": self._xxmi_seen,
            "injected_seen": self._injected_seen,
            "injection_unreadable": self._injection_unreadable,
        }

    # -- 内部 ----------------------------------------------------------------

    def _prepare(self) -> None:
        """建好面板 js_api 与宿主（此时**还没有窗口**）。"""
        if not self._ports.shell.page_ready():
            self._log(
                f"统一面板未构建（缺 {self._ports.shell.html_path()}），本次不提供游戏内面板"
            )
            return
        self._panel = self._make_panel_api()
        config = self._config
        self._host = _host.OverlayHost(
            None,   # 窗口等游戏起来再建（2026-11-29）
            ports=self._ports,
            hotkey=self._hotkey,
            # 浅色面板在深色游戏画面上需要更实一点，否则透出来的画面会压过文字
            alpha=(
                _style._PANEL_ALPHA_LIGHT
                if str(getattr(config, "theme", "light") or "light") == "light"
                else _style._PANEL_ALPHA
            ),
            # 面板宽度按逻辑像素设计，显示时再乘显示器 DPI（见 overlay.screen.dpi_scale）
            scale=float(getattr(config, "panel_scale", 1.0) or 1.0),
            log=self._log,
            on_moved=self._save_position,
            on_shown=self._note_shown,
        )
        # 上次拖到的位置（0/0 = 还没拖过，按屏幕右侧自动摆放）
        self._host.set_fixed_position(
            int(getattr(config, "panel_x", 0) or 0),
            int(getattr(config, "panel_y", 0) or 0),
        )
        self._panel.bind_host(self._host)

    def _create(self) -> bool:
        """终末地起来后再创建覆盖层窗口（只建一次），建完绑句柄 + 注册热键。"""
        if self._window is not None:
            if self._host is not None:
                try:
                    active_key = self._host.start_hotkey()
                    if isinstance(active_key, str) and active_key:
                        self._hotkey = active_key
                except Exception:  # noqa: BLE001
                    pass
                try:
                    self._host.show()
                except Exception as exc:  # noqa: BLE001
                    self._log(f"统一面板再次显示失败（忽略）：{exc}")
            self._shown_this_session = True
            return True
        try:
            window = self._ports.shell.create_window(self._panel, _style.DEFAULT_SIZE)
            self._window = window
            self._host.attach(window)
            info = self._host.bind()
            if not info.get("ok"):
                self._log(f"统一面板窗口不可用：{info.get('error')}")
                try:
                    window.destroy()
                except Exception:  # noqa: BLE001
                    pass
                self._window = None
                return False
            active_key = self._host.start_hotkey()
            if isinstance(active_key, str) and active_key:
                self._hotkey = active_key
            # 2026-11-29 用户要求「进游戏应该默认显示」：建窗/绑好后**直接显示**一次，
            # 不用先按热键；之后热键仍然是显示↔隐藏的切换。
            try:
                self._host.show()
            except Exception as exc:  # noqa: BLE001
                self._log(f"统一面板首次显示失败（忽略）：{exc}")
            self._log(f"统一面板已随游戏启动（{self._hotkey} 呼出）")
            self._shown_this_session = True
            return True
        except Exception as exc:  # noqa: BLE001
            self._log(f"统一面板创建失败（忽略）：{exc}")
            return False

    def _supervise(self) -> None:
        """等游戏启动 + **门禁通过** → 建面板；游戏退出 → 收起。

        用户要求：「同一面板应该在游戏启动后再启动」—— 管理器先起来时**不该**在屏幕上
        多一个窗口/WebView2 实例；终末地一启动，面板才创建（隐藏待命），热键同时可用。
        轮询 2 秒一次（`game_running` 是枚举窗口，开销小）。

        ⚠️ 只"进程出现"还不够（用户 2026-11-29：「学一下 poser，现在统一管理器出现太早了」）：
        Poser 要找到 GameAssembly 且 runtime ready（约 9 秒）才起 GUI —— 我们也一样，
        **游戏连续运行够 `OVERLAY_READY_DELAY` 秒**才建窗；加载界面阶段按热键不会有反应。

        ⚠️ 只"够久"也还不够（用户 2026-12-04：「现在 emc 只要启动后看到有终末地，不管有没有
        注入 xxmi、是不是 emc 启动的，就直接开统一管理器」）：**手动双击游戏**、或者 XXMI 没注入
        成功时，面板切档和发 F10 全是空转。所以还要过 `gate.evaluate_overlay_gate`：
        必须有本次「一键启动」记录 + XXMI 在跑 + 进程里真注入了 d3d11.dll 才建窗。
        """
        gate_interval = 5.0       # 门禁节流：枚举模块 + tasklist 不该每 2 秒都做一次
        while not self._stop.is_set():
            running = False
            pids: list[int] = []
            try:
                state = self._ports.games.state()
                running = bool(state.get("running"))
                pids = [int(pid) for pid in (state.get("pids") or [])]
            except Exception:  # noqa: BLE001
                running = False
                pids = []
            now = time.monotonic()
            if running and not self._running_since:
                self._running_since = now
            elif not running:
                self._running_since = 0.0
                self._gate_reason = ""
                self._xxmi_seen = False
                self._injected_seen = False
                self._injection_unreadable = False
                # pid 会复用，游戏退出就清证据
                try:
                    self._ports.process.forget()
                except Exception:  # noqa: BLE001
                    pass
            ready = running and _gate.overlay_ready(self._running_since, now, self._ready_delay)
            if ready and not self._shown_this_session and not self._failed:
                if (now - self._last_gate_check) >= gate_interval:
                    self._last_gate_check = now
                    self._injected_seen = self._injected_seen or any(
                        self._probe_injected(pid) for pid in pids)
                    if not self._xxmi_seen:
                        # 先看「这一趟拉起过 XXMI」的记录；再兜底轮询进程（XXMI 可能还没退出）。
                        if self._ports.games.xxmi_launched_at() > 0.0:
                            self._xxmi_seen = True
                        else:
                            try:
                                self._xxmi_seen = bool(self._ports.games.xxmi_running(self._config))
                            except Exception:  # noqa: BLE001
                                self._xxmi_seen = False
                    decision = _gate.evaluate_overlay_gate(
                        running=running,
                        running_since=self._running_since,
                        now=now,
                        launch_intent_at=self._ports.games.launch_intent_at(),
                        xxmi_seen=self._xxmi_seen,
                        injected=self._injected_seen,
                        injected_unreadable=(self._injection_unreadable
                                             and not self._injected_seen),
                        delay=self._ready_delay,
                        # 注入在进程起来之后才发生（XXMI 0.5~1.5 秒内做完，读不到模块时更久）
                        # ⇒ 给一段宽限，别让"还没注进去"在第一次门禁就判死（2026-12-13）
                        injected_grace=self._injection_grace,
                    )
                    reason = str(decision.get("reason") or "")
                    if decision.get("show"):
                        self._gate_reason = ""
                        if not self._create():
                            self._failed = True
                    elif reason != self._gate_reason:
                        self._gate_reason = reason
                        self._log("统一面板：本次不显示面板 —— " + reason)
            elif not running and self._window is not None:
                try:
                    self._host.stop_hotkey()
                except Exception:  # noqa: BLE001
                    pass
                try:
                    self._host.hide()
                except Exception:  # noqa: BLE001
                    pass
                self._shown_this_session = False
            self._stop.wait(self._poll)

    def _probe_injected(self, pid: int) -> bool:
        """这个 pid 里有没有 EFMI 的 d3d11.dll；真去问进程的那一步失败就只按旧判据算。"""
        try:
            facts = self._ports.process.probe(int(pid)) or {}
        except Exception:  # noqa: BLE001 —— 采样失败不能反噬面板流程
            return bool(self._ports.process.injected(int(pid)))
        if facts.get("injected"):
            self._injection_unreadable = False
            return True
        if facts.get("alive") and not facts.get("readable"):
            # ⚠️ 一个模块都读不到 ≠ 没注入（ACE 起来后 OpenProcess 拿不到模块，2026-12-06 实测）。
            #    门禁日志要能看出"读不到"，别把权限问题写成"XXMI 没注入"（2026-12-13）。
            self._log(f"统一面板：pid={pid} 的模块这次读不到（句柄权限 / 反作弊），不算没注入")
            self._injection_unreadable = True
            return False
        if facts.get("readable"):
            self._injection_unreadable = False
        return False

    def _note_shown(self) -> Any:
        """面板每次呼出：补记当前档位 + 推进 open_seq（失败不能挡显示）。"""
        if self._panel is None:
            return None
        try:
            return self._panel.note_panel_shown()
        except Exception as exc:  # noqa: BLE001
            self._log(f"面板打开：记录当前档位失败（忽略）：{exc}")
            return None

    def _save_position(self, x: int, y: int) -> None:
        """拖动结束把位置记住（下次呼出还在原处）。"""
        try:
            self._config.panel_x = int(x)
            self._config.panel_y = int(y)
            self._config.save()
        except Exception:  # noqa: BLE001
            pass
