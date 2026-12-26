# SPDX-License-Identifier: AGPL-3.0-only
"""回归测试：
1. `poser.ensure_injection()` 在 `plugin\\poser.dll` 与 loader proxy 同时缺失
   （例如启动前净化后）时，必须先调 `ensure_loader()` 铺回自己的 proxy，再跑上游向导，
   否则向导看到官方原版 `d3dcompiler_47.dll` 会直接 exit 1 拒绝安装；
2. `--bridge` 模式（Tauri 壳后台）挂上覆盖层控制器并调用 `start()` / `shutdown()`。
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from endfieldmodcontroller import poser
from endfieldmodcontroller.usecases.app import bridge_mode


def test_poser_ensure_injection_runs_ensure_loader_even_when_dll_missing(
    tmp_path: Path, monkeypatch
) -> None:
    calls: list[str] = []
    game = tmp_path / "game"
    game.mkdir()
    pack = tmp_path / "poser"
    pack.mkdir()
    cfg = SimpleNamespace(poser_path=pack)

    monkeypatch.setattr(poser, "game_dir", lambda _cfg: game)
    monkeypatch.setattr(poser, "_game_running", lambda: 0)
    monkeypatch.setattr(poser, "pack_root", lambda _cfg: pack)
    monkeypatch.setattr(poser, "_payload_present", lambda _root: True)

    state_seq = iter([
        {"installed": False, "parked": False, "loader_kind": "", "record": None, "face_count": 0},
        {"installed": False, "parked": False, "loader_kind": "", "record": None, "face_count": 0},
        {"installed": False, "parked": False, "loader_kind": "poser", "record": None, "face_count": 0},
        {"installed": True, "parked": False, "loader_kind": "poser", "record": {"ok": True}, "face_count": 10},
    ])
    monkeypatch.setattr(poser, "status", lambda _cfg, include_web=False: next(state_seq))

    def _fake_ensure_loader(_cfg, log=None):
        calls.append("ensure_loader")
        return {"ok": True, "actions": ["部署 loader d3dcompiler_47.dll"], "warnings": []}

    def _fake_wizard(_cfg, action, log=None):
        calls.append(f"wizard:{action}")
        return {"ok": True}

    monkeypatch.setattr(poser, "ensure_loader", _fake_ensure_loader)
    monkeypatch.setattr(poser, "_run_wizard", _fake_wizard)

    result = poser.ensure_injection(cfg)  # type: ignore[arg-type]
    assert result["ok"] is True, result
    assert calls == ["ensure_loader", "wizard:Install"]


def test_bridge_mode_starts_automation_without_pywebview_overlay() -> None:
    events: list[str] = []

    api = SimpleNamespace(
        config=SimpleNamespace(single_instance=False, ui_api_enabled=True, ui_api_port=0),
        shutdown=lambda: events.append("api.shutdown"),
    )
    ports = SimpleNamespace(
        runtime=SimpleNamespace(
            stdout_utf8=lambda: None,
            managed_bridge=lambda: True,
            at_exit=lambda _fn: None,
            start_thread=lambda _name, _fn: None,
            print_line=lambda _line: None,
        ),
        config=SimpleNamespace(load=lambda: api.config),
        application=SimpleNamespace(create_api=lambda: api),
        temp=SimpleNamespace(drop_leaked_env=lambda: None, cleanup_stale_mei_dirs=lambda: None),
        logs=SimpleNamespace(auto_clear=lambda _cfg: None, append=lambda *_a: None),
        bridge=SimpleNamespace(serve_until_shutdown=lambda _api, watch_stdin=True: (events.append("bridge.serve"), 0)[1]),
        automation=SimpleNamespace(
            start=lambda *_a, **_kw: events.append("automation.start"),
            stop=lambda: events.append("automation.stop"),
        ),
    )

    code = bridge_mode.run(ports)
    assert code == 0
    assert events == [
        "automation.start",
        "bridge.serve",
        "automation.stop",
        "api.shutdown",
    ]


def test_tauri_overlay_call_uses_overlay_api_class(tmp_path: Path) -> None:
    """钉住 2.0.0-beta.122 现场：`_ensure_tauri_panel_api` 不得再调不存在的 `create_api`。"""
    from endfieldmodcontroller.api.mixins.settings import SettingsMixin
    from endfieldmodcontroller.config import AppConfig

    class _Dummy(SettingsMixin):
        def __init__(self) -> None:
            self.config = AppConfig(
                library_dir=str(tmp_path / "library"),
                runtime_dir=str(tmp_path / "runtime"),
                staging_mods_dir=str(tmp_path / "runtime" / "EFMI" / "Mods"),
            )
            self.session_ports = SimpleNamespace(observe=SimpleNamespace(log=lambda _m: None))

        def game_running(self) -> dict:
            return {"running": False, "pids": []}

    dummy = _Dummy()
    panel = dummy._ensure_tauri_panel_api()
    assert panel is not None
    assert callable(getattr(panel, "bootstrap", None))


def test_patch_mod_hotkeys_skips_mouse_buttons(tmp_path: Path) -> None:
    """Mod 快捷键锁定不得把鼠标左键/右键/中键/侧键锁成 VK_F23。"""
    from endfieldmodcontroller import core

    mod_dir = tmp_path / "mod"
    mod_dir.mkdir()
    ini = mod_dir / "test.ini"
    ini.write_text(
        "[KeyLeft]\nkey = VK_LBUTTON\n$x = 1\n\n"
        "[KeyRight]\nkey = no_modifiers RBUTTON\n$y = 1\n\n"
        "[KeyToggle]\nkey = k\n$z = 1\n",
        encoding="utf-8",
    )
    records = core.patch_mod_hotkeys(mod_dir)
    assert records
    text = ini.read_text(encoding="utf-8")
    assert "key = VK_LBUTTON" in text
    assert "key = no_modifiers RBUTTON" in text
    assert "key = no_modifiers VK_F23" in text


