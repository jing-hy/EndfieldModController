# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层服务的**生命周期编排**（2026-12-12 卡 #39）。

拆包前这段编排散在 `app.py` 四处（`_overlay_ready` / `_overlay_supervisor` /
`_overlay_create` / `_on_closing`），只有真机才能验；现在它是一类领域对象，
用假端口就能把"什么时候建窗 / 什么时候收起 / 退出时销毁"逐条钉住。

钉四件事（每件都是踩过或容易踩的点）：
  ① `start()` **不建窗**（管理器先起来时屏幕上不该多一个窗口）；
  ② 门禁过了才建窗，**只建一次**；
  ③ 游戏退出就收起；
  ④ `shutdown()` 必须销毁窗口 + 停监督线程（否则 pywebview 的 GUI 循环退不出去）。
"""
from __future__ import annotations

import time
from pathlib import Path
from types import SimpleNamespace

from endfieldmodcontroller.usecases.overlay import service as uc_service
from support.fakes_overlay import fake_overlay_ports

HWND = 4242
WINDOW = object()


def _config(**overrides):
    base = dict(
        controller_dir=Path("."), user_ini_path=Path("d3dx_user.ini"),
        panel_backend="overlay", panel_enabled=True, panel_hotkey="",
        panel_scale=1.0, theme="light", panel_x=0, panel_y=0,
        save=lambda: None,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


class FakePanelApi:
    """面板 js_api 的最小替身：只记录服务会调的那三个口。"""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.host = None

    def bind_host(self, host) -> None:
        self.calls.append("bind_host")
        self.host = host

    def note_panel_shown(self) -> dict:
        self.calls.append("note_panel_shown")
        return {"ok": True, "seq": len(self.calls)}

    def shutdown(self) -> None:
        self.calls.append("shutdown")


def _ports(state: dict, *, page_ready: bool = True, injected: bool = True):
    """带"活着"的屏幕/窗口/游戏状态的假端口（默认值都取真实形状）。"""
    return fake_overlay_ports(
        screen={
            "work_area_of_foreground": lambda: (0, 0, 1920, 1080),
            "virtual_screen": lambda: (0, 0, 1920, 1080),
            "cursor_pos": lambda: (100, 200),
            "dpi_scale": lambda hwnd: 1.0,
            "left_button_down": lambda: False,
        },
        windows={
            "resolve_hwnd": lambda window, timeout=3.0: HWND,
            "foreground": lambda: 99,
            "force_foreground": lambda hwnd: True,
            "style_panel": lambda hwnd, level, radius: {
                "ok": True, "toolwindow": True, "alpha": 0.82, "region": radius,
            },
            "apply_round_region": lambda hwnd, radius: radius,
            "window_rect": lambda hwnd: (10, 20, 384, 700),
        },
        hotkeys={"register": lambda mods, vk: True},
        process={
            "injected": lambda pid: injected,
            # 门禁现在多问"进程在不在 / 读不读得到模块"（2026-12-13）：读得到 ⇒ 注入结论可信。
            "probe": lambda pid: {"alive": True, "seen": injected,
                                  "readable": True, "injected": injected},
        },
        shell={
            "page_ready": lambda: page_ready,
            "html_path": lambda: Path("web/dist/overlay/overlay.html"),
            "create_window": lambda js_api, size: WINDOW,
        },
        games={
            "state": lambda: dict(state),
            "launch_intent_at": lambda: float(state.get("launch_intent_at", 0.0)),
            "xxmi_launched_at": lambda: float(state.get("xxmi_launched_at", 0.0)),
            "xxmi_running": lambda config: bool(state.get("xxmi_running", False)),
        },
    )


def _wait(predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


RUNNING = {
    "running": True, "pids": [4242], "launch_intent_at": 1.0,
    "xxmi_launched_at": 1.0, "xxmi_running": True,
}


def _service(ports, panel=None, **kwargs):
    panel = panel or FakePanelApi()
    return uc_service.OverlayService(
        _config(), ports, make_panel_api=lambda: panel,
        poll_seconds=0.01, ready_delay=0.0, **kwargs,
    ), panel


def test_start_stands_by_without_creating_a_window():
    """管理器先起来时屏幕上不该多一个窗口（2026-11-29 用户要求）。"""
    state = {"running": False}
    ports = _ports(state)
    service, panel = _service(ports)
    try:
        service.start()
        assert _wait(lambda: service.status()["started"])
        assert not ports.recorder.called("shell", "create_window")
        assert service.status()["window"] is False
        assert "bind_host" in panel.calls
    finally:
        service.shutdown()


def test_window_is_created_once_after_the_gate_passes():
    state = dict(RUNNING)
    ports = _ports(state)
    service, panel = _service(ports)
    try:
        service.start()
        # 建窗与"绑句柄/注册热键/首次显示"都在监督线程里，等到位再断言
        assert _wait(lambda: ports.recorder.called("hotkeys", "register")), service.status()
        assert ports.recorder.called("windows", "resolve_hwnd"), "建窗后必须绑句柄"
        assert _wait(lambda: "note_panel_shown" in panel.calls), "每次呼出都要记一次当前档位"
        assert service.status()["window"] is True
        assert service.status()["hwnd"] == HWND
        # 门禁只该成功一次：再等几轮也不该再建窗
        time.sleep(0.1)
        assert len(ports.recorder.calls[("shell", "create_window")]) == 1
    finally:
        service.shutdown()


def test_game_exit_hides_the_window():
    state = dict(RUNNING)
    ports = _ports(state)
    service, _panel = _service(ports)
    try:
        service.start()
        assert _wait(lambda: service.status()["window"])
        state["running"] = False
        assert _wait(lambda: ports.recorder.called("windows", "hide")), "游戏退出应收起面板"
    finally:
        service.shutdown()


def test_shutdown_destroys_the_window_and_stops_the_thread():
    """2026-11-29「管理器启动不起来」的根因：面板窗口还活着，GUI 循环退不出去。"""
    state = dict(RUNNING)
    ports = _ports(state)
    service, panel = _service(ports)
    service.start()
    assert _wait(lambda: service.status()["window"])

    service.shutdown()

    assert ports.recorder.called("shell", "destroy_window"), "shutdown 必须销毁面板窗口"
    assert "shutdown" in panel.calls, "shutdown 必须收掉面板 js_api 的后台合并器"
    assert service.status()["window"] is False
    assert service.status()["started"] is False


def test_missing_page_never_starts():
    ports = _ports({}, page_ready=False)
    service, panel = _service(ports)
    service.start()
    assert service.status()["started"] is False
    assert not ports.recorder.called("shell", "create_window")
    assert "bind_host" not in panel.calls


def test_gate_reason_is_visible_in_status():
    """没拉起过 XXMI ⇒ 不建窗，理由要能在 status() 里读到（日志只写变化，差一次就没了）。"""
    state = dict(RUNNING, xxmi_launched_at=0.0, xxmi_running=False)
    ports = _ports(state)
    service, _panel = _service(ports)
    try:
        service.start()
        assert _wait(lambda: "XXMI" in str(service.status()["gate_reason"])), service.status()
        assert not ports.recorder.called("shell", "create_window")
    finally:
        service.shutdown()


def test_disabled_backend_does_nothing():
    ports = _ports(dict(RUNNING))
    panel = FakePanelApi()
    service = uc_service.OverlayService(
        _config(panel_backend="reshade"), ports, make_panel_api=lambda: panel,
    )
    service.start()
    assert service.status()["started"] is False
    assert not ports.recorder.called("shell", "create_window")


def test_status_reports_the_whole_chain():
    ports = _ports(dict(RUNNING))
    service, _panel = _service(ports)
    try:
        service.start()
        status = service.status()
        for key in ("started", "page_ready", "window", "failed", "visible", "hwnd",
                    "hotkey", "gate_reason", "running_since", "xxmi_seen", "injected_seen"):
            assert key in status, "status() 少了 %s" % key
        assert status["page_ready"] is True
        assert status["hotkey"], "热键要能在诊断里看到"
    finally:
        service.shutdown()


# ─────────────── 按住 Alt 时重载要排队等松开（2026-12-13 用户要求）───────────────


def test_reload_waits_only_while_alt_is_held() -> None:
    """没按 Alt ⇒ 一秒都不等；按着 ⇒ 等到松开才发。"""
    from endfieldmodcontroller.usecases.panel import reload as uc_reload

    sent: list[float] = []
    held = {"value": False}
    scheduler = uc_reload.ReloadScheduler(
        lambda: sent.append(time.monotonic()) or {"ok": True},
        debounce=0.0,
        alt_held=lambda: held["value"],
        alt_poll=0.005,
        alt_wait_max=2.0,
    )
    try:
        scheduler.schedule()
        assert _wait(lambda: len(sent) == 1, 2.0), "没按 Alt 时不该拖"

        # 第 1 次可能还在收尾：按"按住前已发几条"记基线，避免把收尾当成新的一次
        baseline = len(sent)
        held["value"] = True
        scheduler.schedule()
        time.sleep(0.2)
        assert len(sent) == baseline, "按着 Alt 时不许发（发了会被游戏/注入器吞掉）"
        assert scheduler.waiting_alt is True, "界面靠它决定显不显示提示"

        held["value"] = False
        assert _wait(lambda: len(sent) > baseline, 2.0), "松开 Alt 之后应立刻发"
        assert scheduler.waiting_alt is False
    finally:
        scheduler.stop()


def test_reload_does_not_hang_forever_when_alt_stuck() -> None:
    """用户一直按着不放也要有尽头（到点照发，界面不再显示"在等"）。"""
    from endfieldmodcontroller.usecases.panel import reload as uc_reload

    sent: list[int] = []
    scheduler = uc_reload.ReloadScheduler(
        lambda: sent.append(1) or {"ok": True},
        debounce=0.0,
        alt_held=lambda: True,
        alt_poll=0.005,
        alt_wait_max=0.2,
    )
    try:
        scheduler.schedule()
        assert _wait(lambda: bool(sent), 3.0), "等到上限就该照发"
    finally:
        scheduler.stop()
