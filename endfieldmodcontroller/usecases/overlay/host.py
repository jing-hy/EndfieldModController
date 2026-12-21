# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层窗口宿主：绑句柄、显隐、切换、拖动钳制（**状态机，不碰 Win32**）。

## 为什么是"外部窗口"而不是 ReShade addon

addon 面板必须跟着 ReShade 一起注入；Lite 版根本不含 ReShade，于是 Lite 用户没有面板
（`reshade_integration.deploy_panel` 在 Lite 下整段跳过）。把窗口搬到管理器进程里，
两版就都能用，ReShade 只负责画质。

## 2026-11-29 的窗口实验结论（`_tmp/p0/`，全部真机采样）

① `focus=False` 会让 pywebview 给窗口设 `WS_EX_NOACTIVATE`（实测 exstyle 含 0x08000000）；
② **窗口第一次 Show 仍会抢一次前台**（pywebview 内部用 Form.Show，等价 SW_SHOW）；
③ 把前台还给原窗口是可行的：`AttachThreadInput` + `SetForegroundWindow` 实测成功；
④ 归还之后，再用 `ShowWindow(SW_SHOWNOACTIVATE)` 显隐，**连续两次都不再抢前台**；
⑤ 归还之后点击面板按钮，前台不动（NOACTIVATE 在点击路径上确实生效）。

所以显隐策略是：**首次显示后无条件归还一次前台**，之后一律 `SW_SHOWNOACTIVATE` / `SW_HIDE`。
不把宝押在"第一次也不抢"上 —— 那取决于 WebView2 初始化时序（v2 抢了、v4 没抢）。

## 线程模型

热键消息循环跑在专用线程；显隐只调 Win32（不碰 GUI 线程），
所以这个类可以在任何线程被调用。
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

from . import geometry as _geometry
from . import hotkey as _hotkey
from . import ports as _ports
from . import style as _style


class OverlayHost:
    """持有覆盖层窗口句柄、全局热键与显隐状态。

    线程模型：热键消息循环跑在专用线程；显隐只调 Win32（不碰 GUI 线程），
    所以这个类可以在任何线程被调用。
    """

    def __init__(
        self,
        window: Any = None,
        *,
        ports: _ports.Ports,
        hotkey: str = _hotkey.DEFAULT_HOTKEY,
        log: Callable[[str], None] | None = None,
        on_moved: Callable[[int, int], None] | None = None,
        on_shown: Callable[[], Any] | None = None,
        alpha: float | None = None,
        scale: float = 1.0,
    ) -> None:
        self._window = window
        self._ports = ports
        self._hotkey_text = hotkey or _hotkey.DEFAULT_HOTKEY
        self._log = log or (lambda message: None)
        self._hwnd = 0
        self._hotkey_thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._visible = False
        self._restored_once = False
        self._previous_foreground = 0
        # 拖动后的固定位置（None = 还没拖过，按屏幕右侧自动摆放）
        self._fixed: tuple[int, int] | None = None
        self._dragging = False
        self._on_moved = on_moved
        # ★ 2026-12-06 用户要求：「每次开面板的时候就记录一次」—— 每次 show() 都回调
        #   一次（补记动作当前档位 + 推进 open_seq 让前端重读），不是只在建窗时记。
        self._on_shown = on_shown
        # 整窗透明度：深色主题用默认档，浅色主题由调用方传更实的一档（见 _PANEL_ALPHA_LIGHT）
        self._alpha = _style.clamp_alpha(alpha)
        # 用户可调的面板缩放（config.panel_scale）；实际显示还要再乘显示器的 DPI 比例
        self._scale = _style.clamp_scale(scale)

    # -- 生命周期 ------------------------------------------------------------

    def attach(self, window: Any) -> None:
        """把迟到的窗口接进来。

        2026-11-29 用户要求：「同一面板应该在游戏启动后再启动」—— 管理器启动时**不建窗**，
        等检测到终末地在跑再创建，创建完通过这里交给宿主。
        """
        self._window = window

    def bind(self) -> dict[str, Any]:
        """在 GUI 就绪后取句柄、补 NOACTIVATE、先藏起来。返回自检信息。"""
        info: dict[str, Any] = {"ok": False}
        if self._window is None:
            info["error"] = "面板窗口还没创建（终末地未运行）"
            return info
        try:
            self._hwnd = self._ports.windows.resolve_hwnd(self._window)
        except Exception as exc:  # noqa: BLE001
            info["error"] = f"拿不到窗口句柄：{exc!r}"
            return info
        if not self._hwnd:
            info["error"] = "窗口句柄还没就绪（3 秒内没等到 window.native）"
            return info

        # 2026-11-29 用户实测：「面板不会默认在前台，在任务栏点了也不出来」。
        # 根因就是这里原来给它挂了 WS_EX_NOACTIVATE —— 那个样式会让窗口**永不激活**，
        # 于是点任务栏图标时系统 SetForegroundWindow 被拒，窗口既不前置也不显示。
        # 现在改成：**不设 NOACTIVATE**；呼出时用 SWP_NOACTIVATE 只做到"显示到最前面
        # 但不抢键盘焦点"（游戏输入不断），用户主动点面板/点任务栏时才正常激活。
        self._ports.windows.drop_noactivate(self._hwnd)
        # 2026-11-29 用户要求「这个页面也不能拖动」：去掉标题栏与可缩放边框。
        # pywebview 在 Windows 后端的 easy_drag 不生效（只有 GTK/Qt 实现），
        # 所以这里在 Win32 层把样式钉死：无 WS_CAPTION / WS_THICKFRAME 就没有拖动热区，
        # 也不能被鼠标拖边改大小。改完必须 SWP_FRAMECHANGED 让系统重算非客户区。
        self._ports.windows.pin_frame(self._hwnd)
        # 2026-12-04：整窗半透明 + 圆角 + 不进任务栏（用户要求「学那个外部的，半透明圆角还能自由拖」）。
        # 回读结果写进日志 —— 「设置了」不等于「生效了」。
        look = self._ports.windows.style_panel(
            self._hwnd, _style.alpha_level(self._alpha), self._radius(),
        )
        info["look"] = look
        if look.get("ok"):
            parts = [f"圆角 {look.get('region')}px", f"整窗透明度 {look.get('alpha')}"]
            if look.get("toolwindow"):
                parts.append("不进任务栏")
            self._log("面板样式：" + " / ".join(parts))
        else:
            self._log(
                "面板半透明不可用（" + str(look.get("error") or "系统拒绝")
                + "）—— 面板仍可用，只是退回不透明"
            )
        self._previous_foreground = int(self._ports.windows.foreground() or 0)
        # 先挪到屏幕外再藏：pywebview 的 `hidden=True` 是"Show 一下再 Hide"，
        # 某些显卡/缩放下会闪一帧；玩家在加载界面阶段完全不该看到它。
        self._ports.windows.park_offscreen(self._hwnd, _style.DEFAULT_SIZE)
        self._ports.windows.hide(self._hwnd)
        self._visible = False
        info.update({"ok": True, "hwnd": self._hwnd})
        self._log(f"面板窗口就绪（hwnd={self._hwnd}）")
        return info

    def hide(self) -> None:
        if not self._hwnd:
            return
        self._ports.windows.hide(self._hwnd)
        self._visible = False

    def show(self) -> None:
        if not self._hwnd:
            return
        bounds = _geometry.compute_bounds(
            self._ports.screen.work_area_of_foreground(),
            scale=self._scale * self._ports.screen.dpi_scale(self._hwnd),
        )
        x, y = self._fixed if self._fixed else (bounds.x, bounds.y)
        # 呼出就**置顶**（用户 2026-11-29：「面板不会默认在前台」）：
        #   `HWND_TOPMOST` 保证它压在游戏画面之上；`SWP_NOACTIVATE` 保证这次显示
        #   不把键盘焦点从游戏手里抢走（游戏输入不断）。
        #   之后用户主动点面板/点任务栏，窗口会正常激活 —— 那是他自己要操作面板。
        self._ports.windows.place(self._hwnd, x, y, bounds.width, bounds.height)
        # 尺寸变了，圆角 Region 要按新尺寸重画（不同缩放下半径也要跟着变）
        self._ports.windows.apply_round_region(self._hwnd, self._radius())
        self._ports.windows.show_no_activate(self._hwnd)
        self._visible = True
        # 每次呼出都回调一次（记录当前档位 + 让前端重读），失败不能挡显示。
        if self._on_shown is not None:
            try:
                self._on_shown()
            except Exception as exc:  # noqa: BLE001
                self._log(f"面板打开回调失败（忽略）：{exc}")
        # 首次显示兜底：pywebview 的 Form.Show 会把窗口激活成前台，这里立刻还回去。
        if not self._restored_once:
            self._restored_once = True
            target = self._previous_foreground
            if not target or not self._ports.windows.force_foreground(target):
                self._log("面板首次显示后没能把前台还回去（游戏可能失焦一次）")

    def set_fixed_position(self, x: int, y: int) -> None:
        """记住用户拖到的位置（0/0 视为"还没拖过"）。"""
        if int(x) <= 0 and int(y) <= 0:
            self._fixed = None
            return
        self._fixed = (int(x), int(y))

    def drag_move(self) -> bool:
        """开始一次拖动（后台跟手），**立即返回**。

        2026-11-29 用户实测「界面还是不能拖动」。原来用
        `ReleaseCapture + WM_NCLBUTTONDOWN/HTCAPTION` 让系统接管移动循环 —— 但 js_api 调用是
        异步的、窗口又带 `WS_EX_NOACTIVATE` 且无边框，这条路径在真机上不生效。
        现在改成**自己跟手**：记下窗口与光标起点，后台每 8ms 读一次光标、把窗口挪到
        「起点 + 位移」；左键一松就停（不依赖前端 mouseup，鼠标拖到窗口外同样有效）。
        拖完把最终位置回调出去（`on_moved`）并记成固定位置。
        """
        if not self._hwnd:
            return False
        if self._dragging:
            return True
        rect = self._ports.windows.window_rect(self._hwnd)
        if rect is None:
            return False
        start_cursor = self._ports.screen.cursor_pos()
        if start_cursor is None:
            return False
        self._dragging = True
        self._log(
            f"面板拖动开始：窗口=({rect[0]},{rect[1]}) 光标={start_cursor} "
            f"尺寸=({rect[2]}x{rect[3]})"
        )
        threading.Thread(
            target=self._drag_loop,
            args=((rect[0], rect[1]), start_cursor, (rect[2], rect[3])),
            name="mc-overlay-drag",
            daemon=True,
        ).start()
        return True

    def _drag_loop(self, start_win, start_cursor, size) -> None:
        hwnd = self._hwnd
        width, height = size
        try:
            while True:
                if not self._ports.screen.left_button_down():
                    break
                cursor = self._ports.screen.cursor_pos()
                if cursor is None:
                    break
                x, y = _geometry.clamp_drag(
                    self._ports.screen.virtual_screen(), size, start_win, start_cursor, cursor,
                )
                self._ports.windows.set_position(hwnd, x, y, width, height)
                time.sleep(0.008)
        except Exception as exc:  # noqa: BLE001
            self._log(f"面板拖动中断：{exc}")
        finally:
            self._dragging = False
            rect = self._ports.windows.window_rect(hwnd)
            if rect is not None:
                self._fixed = (rect[0], rect[1])
                self._log(f"面板拖动结束：({rect[0]},{rect[1]})")
                if self._on_moved is not None:
                    try:
                        self._on_moved(rect[0], rect[1])
                    except Exception:  # noqa: BLE001
                        pass

    def toggle(self) -> bool:
        """热键回调：显示 ↔ 隐藏。返回切换后是否可见。

        ⚠️ 2026-11-29 事故：重写 `drag_move` 时替换块把本方法**一起删掉**了，
        热键回调于是抛 `AttributeError: no attribute 'toggle'`，面板永远显示不出来
        （用户看到"任务栏有图标、但按快捷键没反应"）。现在有测试钉住它必须存在。
        """
        with self._lock:
            if self._visible:
                self.hide()
            else:
                self.show()
            return self._visible

    @property
    def visible(self) -> bool:
        return self._visible

    @property
    def hwnd(self) -> int:
        return self._hwnd

    # -- 全局热键 ------------------------------------------------------------

    def start_hotkey(self) -> str:
        """注册全局热键并起消息循环。返回最终生效的组合（可能是备用键）。"""
        parsed_candidates = _hotkey.candidates(self._hotkey_text)
        if not parsed_candidates:
            self._log(f"热键写得有问题，解析不出任何组合：{self._hotkey_text!r}")
            return ""

        self._stop.clear()
        result: dict[str, str] = {"active": ""}
        ready = threading.Event()

        def _loop() -> None:
            for text, (candidate_mods, candidate_vk) in parsed_candidates:
                if self._ports.hotkeys.register(candidate_mods, candidate_vk):
                    result["active"] = text
                    break
            ready.set()
            if not result["active"]:
                return
            self._ports.hotkeys.run_loop(self._on_hotkey, self._stop)

        self._hotkey_thread = threading.Thread(target=_loop, name="mc-overlay-hotkey", daemon=True)
        self._hotkey_thread.start()
        ready.wait(timeout=2.0)
        active = result.get("active") or ""
        if active:
            self._log(f"面板热键：{active}")
        else:
            self._log(f"热键注册失败（{self._hotkey_text} / 备用组合都被占用），只能从主窗口入口打开面板")
        return active

    def stop_hotkey(self) -> None:
        """只停热键消息循环并注销热键，不改变窗口显隐。"""
        self._stop.set()
        self._ports.hotkeys.unregister()
        thread = self._hotkey_thread
        if thread is not None and thread.is_alive():
            # 用 PostThreadMessage 唤醒 GetMessage，让它退出
            self._ports.hotkeys.quit_thread(thread.ident or 0)
            thread.join(timeout=1.0)
        self._hotkey_thread = None

    def set_hotkey(self, hotkey: str) -> str:
        """更新全局热键；若消息循环已在跑则立刻重注册，返回最终生效的组合。"""
        self._hotkey_text = str(hotkey or _hotkey.DEFAULT_HOTKEY)
        if self._hotkey_thread is None:
            return self._hotkey_text
        self.stop_hotkey()
        return self.start_hotkey()

    def stop(self) -> None:
        self.stop_hotkey()
        self.hide()

    # -- 内部 ----------------------------------------------------------------

    def _on_hotkey(self) -> None:
        """消息循环收到热键：切一次显隐（**异常不能打死循环**）。"""
        try:
            self.toggle()
        except Exception as exc:  # noqa: BLE001
            self._log(f"热键切换面板失败：{exc!r}")

    def _radius(self) -> int:
        """当前窗口该用的圆角像素（跟着它所在显示器的 DPI 走）。"""
        return _style.scaled_radius(self._ports.screen.dpi_scale(self._hwnd))
