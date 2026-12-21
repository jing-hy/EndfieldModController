# SPDX-License-Identifier: AGPL-3.0-only
"""统一面板快捷键自定义的契约测试：校验、归一化、落盘与运行期热更新。"""
from __future__ import annotations

from types import SimpleNamespace

from endfieldmodcontroller.api.mixins.settings import SettingsMixin
from endfieldmodcontroller.usecases.overlay import host as uc_host
from endfieldmodcontroller.usecases.overlay import service as uc_service
from support.fakes_overlay import fake_overlay_ports


class _DummySettingsHost(SettingsMixin):
    def __init__(self, *, controller=None):
        self.saved = 0
        self.logs: list[str] = []
        self.config = SimpleNamespace(panel_hotkey="Ctrl+Alt+F9", save=self._save)
        self.session_ports = SimpleNamespace(observe=SimpleNamespace(log=self.logs.append))
        self._overlay_controller = controller

    def _save(self) -> None:
        self.saved += 1


def test_set_panel_hotkey_rejects_invalid_value() -> None:
    host = _DummySettingsHost()
    reply = host.set_panel_hotkey("Ctrl+未知键")
    assert reply["ok"] is False
    assert host.saved == 0
    assert host.config.panel_hotkey == "Ctrl+Alt+F9"


def test_set_panel_hotkey_normalizes_saves_and_reloads_controller() -> None:
    calls: list[str] = []

    class _Controller:
        def set_hotkey(self, value: str) -> str:
            calls.append(value)
            return value

    host = _DummySettingsHost(controller=_Controller())
    reply = host.set_panel_hotkey("shift+ctrl+f8")
    assert reply["ok"] is True
    assert reply["hotkey"] == "Ctrl+Shift+F8"
    assert reply["active"] == "Ctrl+Shift+F8"
    assert reply["instant"] is True
    assert host.config.panel_hotkey == "Ctrl+Shift+F8"
    assert host.saved == 1
    assert calls == ["Ctrl+Shift+F8"]


def test_set_panel_hotkey_reports_fallback_when_occupied() -> None:
    class _Controller:
        def set_hotkey(self, value: str) -> str:
            return "Ctrl+Alt+F8"

    host = _DummySettingsHost(controller=_Controller())
    reply = host.set_panel_hotkey("Ctrl+Alt+F10")
    assert reply["ok"] is True
    assert reply["hotkey"] == "Ctrl+Alt+F10"
    assert reply["active"] == "Ctrl+Alt+F8"
    assert "占用" in reply["message"]


def test_overlay_host_set_hotkey_reregisters_without_hiding() -> None:
    registered: list[tuple[int, int]] = []
    hidden = []
    ports = fake_overlay_ports(
        windows={"hide": lambda hwnd: hidden.append(hwnd)},
        hotkeys={
            "register": lambda mods, vk: registered.append((mods, vk)) or True,
            "run_loop": lambda on_hotkey, stop: stop.wait(0.2),
            "quit_thread": lambda tid: None,
        },
    )
    host = uc_host.OverlayHost(object(), ports=ports, hotkey="Ctrl+Alt+F9")
    host._hwnd = 123
    host._visible = True
    assert host.start_hotkey() == "Ctrl+Alt+F9"
    assert host.set_hotkey("Ctrl+Shift+F10") == "Ctrl+Shift+F10"
    host.stop_hotkey()
    assert len(registered) == 2
    assert hidden == []
    assert host.visible is True


def test_overlay_service_set_hotkey_updates_status() -> None:
    ports = fake_overlay_ports()
    cfg = SimpleNamespace(panel_backend="overlay", panel_enabled=True, panel_hotkey="Ctrl+Alt+F9")
    svc = uc_service.OverlayService(cfg, ports, make_panel_api=lambda: None)
    assert svc.set_hotkey("Ctrl+Alt+F8") == "Ctrl+Alt+F8"
    assert svc.status()["hotkey"] == "Ctrl+Alt+F8"
