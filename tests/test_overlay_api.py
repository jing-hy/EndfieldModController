# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层 js_api 的回归测试。

钉住三件事（都是"看起来能用、实际会坑用户"的地方）：

  ① **游戏没在运行时点了按钮**：值要照写（下次启动生效），但不能表现成"已经生效了"；
  ② **连点多个动作只发一次 F10**：send_f10 一次要 0.4~0.6 秒，逐个发会让面板长时间排队；
  ③ 动作清单缺失时 `bootstrap` 要回一句人话而不是抛异常（面板白屏最差）。
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from endfieldmodcontroller import overlay_api

BS = chr(92)


class FakeGameApi:
    def __init__(self, config, running: bool = False) -> None:
        self.config = config
        self._running = running
        self.config_dir = config.controller_dir

    def game_running(self) -> dict:
        return {"running": self._running, "window": "Endfield" if self._running else ""}


def _config(tmp_path: Path):
    controller = tmp_path / "controller"
    controller.mkdir()
    user_ini = tmp_path / "d3dx_user.ini"
    return SimpleNamespace(controller_dir=controller, user_ini_path=user_ini), controller, user_ini


def _write_manifest(controller: Path, *actions: dict) -> None:
    (controller / "actions.json").write_text(
        json.dumps({"actions": list(actions)}, ensure_ascii=False), encoding="utf-8",
    )


def _action(wire_id: int = 1, key: str = "", **kwargs) -> dict:
    key = key or ("$" + BS + "mods" + BS + "a" + BS + "b.ini" + BS + "coat")
    base = {
        "id": f"a{wire_id}", "label": f"动作{wire_id}", "kind": "cycle",
        "char_group": "佩丽卡", "mod_name": "佩丽卡-外套",
        "values": ["0", "1"], "targets": [key], "option_values": [["0", "1"]],
        "wire_id": wire_id,
    }
    base.update(kwargs)
    return base


@pytest.fixture()
def no_f10(monkeypatch):
    calls: list[dict] = []

    def fake_send(config, log=None):
        calls.append({"config": config})
        if log:
            log("fake f10")
        return {"ok": True, "window": "Endfield"}

    monkeypatch.setattr(overlay_api.hot_reload, "send_f10", fake_send)
    return calls


def test_bootstrap_returns_groups_and_status(tmp_path: Path, monkeypatch) -> None:
    config, controller, _ = _config(tmp_path)
    _write_manifest(controller, _action())
    api = overlay_api.OverlayApi(FakeGameApi(config), hotkey="Ctrl+Alt+F9")

    payload = api.bootstrap()

    assert payload["ok"] is True
    assert payload["groups"][0]["char_group"] == "佩丽卡"
    assert payload["actions"][0]["wire_id"] == 1
    assert payload["status"]["actions_ready"] is True
    assert payload["status"]["hotkey"] == "Ctrl+Alt+F9"


def test_bootstrap_reports_missing_manifest(tmp_path: Path) -> None:
    config, _, _ = _config(tmp_path)
    api = overlay_api.OverlayApi(FakeGameApi(config))

    payload = api.bootstrap()

    assert payload["ok"] is False
    assert "动作清单" in payload["error"]


def test_apply_action_without_game_saves_and_skips_reload(
    tmp_path: Path, no_f10
) -> None:
    config, controller, user_ini = _config(tmp_path)
    action = _action()
    _write_manifest(controller, action)
    api = overlay_api.OverlayApi(FakeGameApi(config, running=False), reload_debounce=0)

    result = api.apply_action(1)

    assert result["ok"] is True
    assert result["reload"] == "skipped"
    assert "下次启动" in result["message"]
    assert action["targets"][0] + " = 1" in user_ini.read_text(encoding="utf-8")
    assert no_f10 == []          # 没运行就不该发 F10


def test_apply_action_with_game_queues_one_reload(tmp_path: Path, no_f10) -> None:
    config, controller, user_ini = _config(tmp_path)
    _write_manifest(controller, _action(key="$" + BS + "m" + BS + "x" + BS + "v"))
    api = overlay_api.OverlayApi(FakeGameApi(config, running=True), reload_debounce=0)

    result = api.apply_action("1")
    assert result["ok"] is True
    assert result["reload"] == "queued"

    deadline = time.time() + 3.0
    while not no_f10 and time.time() < deadline:
        time.sleep(0.02)
    assert len(no_f10) == 1


def test_apply_action_bad_wire_id(tmp_path: Path) -> None:
    config, _, _ = _config(tmp_path)
    api = overlay_api.OverlayApi(FakeGameApi(config))
    result = api.apply_action("not-a-number")
    assert result["ok"] is False
    assert "不合法" in result["error"]


def test_apply_action_unknown_wire_id(tmp_path: Path) -> None:
    config, controller, _ = _config(tmp_path)
    _write_manifest(controller, _action())
    api = overlay_api.OverlayApi(FakeGameApi(config))
    result = api.apply_action(99)
    assert result["ok"] is False
    assert "没有这个动作" in result["error"]


def test_apply_action_throttles_rapid_clicks(tmp_path: Path) -> None:
    config, controller, _ = _config(tmp_path)
    _write_manifest(controller, _action())
    api = overlay_api.OverlayApi(FakeGameApi(config), throttle_interval=5.0)
    assert api.apply_action(1)["ok"] is True
    second = api.apply_action(1)
    assert second["ok"] is False
    assert "太快" in second["error"]


def test_unsupported_action_reports_reason(tmp_path: Path) -> None:
    config, controller, _ = _config(tmp_path)
    _write_manifest(controller, _action(kind="command", targets=[], option_values=[]))
    api = overlay_api.OverlayApi(FakeGameApi(config))
    result = api.apply_action(1)
    assert result["ok"] is False
    assert "复位" in result["error"]


def test_reload_requires_running_game(tmp_path: Path) -> None:
    config, controller, _ = _config(tmp_path)
    _write_manifest(controller, _action())
    api = overlay_api.OverlayApi(FakeGameApi(config, running=False))
    assert api.reload()["ok"] is False


def test_status_reports_manifest_readiness(tmp_path: Path) -> None:
    config, controller, _ = _config(tmp_path)
    api = overlay_api.OverlayApi(FakeGameApi(config))
    assert api.status()["actions_ready"] is False
    _write_manifest(controller, _action())
    assert api.status()["actions_ready"] is True


def test_rescan_picks_up_new_manifest(tmp_path: Path) -> None:
    config, controller, _ = _config(tmp_path)
    api = overlay_api.OverlayApi(FakeGameApi(config))
    assert api.bootstrap()["ok"] is False
    _write_manifest(controller, _action())
    assert api.rescan()["ok"] is True
    assert api.bootstrap()["ok"] is True

def test_intro_pending_only_while_game_runs_and_unseen(tmp_path: Path) -> None:
    """首次使用提示：**游戏在跑 + 没看过** 才弹（游戏没开时调试呼出不消耗这次说明）。"""
    config, controller, _ = _config(tmp_path)
    _write_manifest(controller, _action())

    api = overlay_api.OverlayApi(FakeGameApi(config, running=False))
    assert api.status()["intro_pending"] is False

    api = overlay_api.OverlayApi(FakeGameApi(config, running=True))
    assert api.status()["intro_pending"] is True

    config.panel_intro_seen = True
    assert api.status()["intro_pending"] is False


def test_ack_intro_marks_seen_and_persists(tmp_path: Path) -> None:
    config, controller, _ = _config(tmp_path)
    _write_manifest(controller, _action())
    saved: list[bool] = []
    config.save = lambda: saved.append(True)   # SimpleNamespace 没有真的 save()
    api = overlay_api.OverlayApi(FakeGameApi(config, running=True))

    result = api.ack_intro()

    assert result["ok"] is True
    assert config.panel_intro_seen is True
    assert saved == [True], "确认后必须落盘一次，否则下次又弹"
    assert api.status()["intro_pending"] is False

def test_first_click_is_sent_without_waiting_for_the_debounce() -> None:
    """2026-11-29 用户：「感觉切换有点慢，直接 F10 只要 0.2 秒」。

    根因是原来 **先等 0.5 秒去抖再发 F10** ⇒ 单次点击白等半秒。现在改成领先触发：
    第一下立刻发，去抖窗口只用于合并"重载进行中又点了好几下"。
    这条用真实计时钉住"立即发送"，退回旧行为会变红。
    """
    import time as _time

    sent: list[float] = []

    def fake_send():
        sent.append(_time.monotonic())
        return {"ok": True}

    scheduler = overlay_api.ReloadScheduler(fake_send, debounce=0.5)
    started = _time.monotonic()
    scheduler.schedule()
    deadline = started + 0.30
    while not sent and _time.monotonic() < deadline:
        _time.sleep(0.01)
    scheduler.stop()

    assert sent, "第一次点击必须在去抖窗口（0.5s）之前就发出 F10"
    assert sent[0] - started < 0.30

def test_note_panel_shown_bumps_seq_and_records(tmp_path: Path, no_f10) -> None:
    """★ 2026-12-06：「每次开面板的时候就记录一次」。

    每次呼出推进 `open_seq`（前端据此重读），并把没落盘的动作档位补记一次；
    第二次呼出没有可补的项（幂等）。
    """
    config, controller, user_ini = _config(tmp_path)
    _write_manifest(controller, _action())
    api = overlay_api.OverlayApi(FakeGameApi(config))

    first = api.note_panel_shown()
    assert first["seq"] == 1, first
    assert first["recorded"] == 1, first
    assert "=" in user_ini.read_text(encoding="utf-8")
    assert api.status()["open_seq"] == 1

    second = api.note_panel_shown()
    assert second["seq"] == 2
    assert second["recorded"] == 0, "已有记录不该被反复写"
