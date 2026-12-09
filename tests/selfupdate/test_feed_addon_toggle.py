# SPDX-License-Identifier: AGPL-3.0-only
"""喂帧组件（dlss5-feed）启停。

2026-10-02 反馈者 31002 的现场：`runtime\\dlss5\\` 与 `_disabled\\` 里**各有一份**
`dlss5-feed.addon64` ⇒ 状态判据说"启用中"、停用函数说"无需停用"，互相矛盾、什么都没做 ⇒
ReShade 一直加载着 feed，与 `renodx-dlss5` 抢同一条 NGX 链路 ⇒ 游戏 42 秒静默退出。
"""

from __future__ import annotations
import pytest

from pathlib import Path
from tempfile import TemporaryDirectory

from endfieldmodcontroller import launcher
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.launch import addons as launch_addons


# ---------------------------------------------------------------------------
# 2026-10-03：判据必须是「文件 + 运行时证据」两条，不能只看文件
# （用户转来的反馈：XXMI/EFMI 强制 -force_d3d11 时游戏建不出 DLSS 特性，
#   停用 feeder 等于把 DLSS5 关掉 —— v0.9.5 就是这么坏的。）
# ---------------------------------------------------------------------------

def _feed_check(monkeypatch, tmp_path, *, present, enabled, render_api):
    """跑一次 _check_dlss5_feed_redundant，返回 (report, 是否调用了停用/启用)。"""
    from endfieldmodcontroller import initialize, launcher, reshade_integration
    from endfieldmodcontroller.config import AppConfig

    config = AppConfig()
    config.auto_disable_feed_on_native_dlss = True
    calls = []

    monkeypatch.setattr(launcher, "feed_addon_status",
                        lambda cfg: {"present": present, "on": enabled})
    monkeypatch.setattr(launcher, "set_feed_addon_enabled",
                        lambda cfg, on, log=None: (calls.append(on), {"ok": True, "moved": True})[1])
    # ⚠️ 打桩签名必须匹配**真实调用**：自检现在经端口 `files.game_dir()` 转调，
    #    会同时传 allow_scan 与 prefer_actual（2026-12 卡 #26 拆包）。
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda cfg, **kw: tmp_path)
    monkeypatch.setattr(reshade_integration, "native_dlss_present",
                        lambda game_dir: {"present": present, "files": ["nvngx_dlss.dll"] if present else []})
    monkeypatch.setattr(reshade_integration, "detect_render_api", lambda game_dir: render_api)

    report = initialize.Report()
    initialize._check_dlss5_feed_redundant(config, report, None)
    entries = [e for e in report.checks if e.get("key") == "dlss5:feed"]
    return (entries[0] if entries else None), calls


def test_feed_kept_when_running_d3d11(monkeypatch, tmp_path):
    """★ 核心回归：游戏目录里有 DLSS 文件，但运行时是 d3d11 ⇒ **绝不能停用** feeder。"""
    entry, calls = _feed_check(monkeypatch, tmp_path, present=True, enabled=True, render_api="d3d11")
    assert calls == [], f"d3d11 下不许停用喂帧组件，却调用了 {calls}"
    assert entry is not None and "保持启用" in entry["message"]


def test_feed_kept_when_render_api_unknown(monkeypatch, tmp_path):
    """证据不足时保守：不确定就留着 feeder（停错等于 DLSS5 全废）。"""
    entry, calls = _feed_check(monkeypatch, tmp_path, present=True, enabled=True, render_api="unknown")
    assert calls == []


def test_feed_disabled_only_on_d3d12(monkeypatch, tmp_path):
    """真的跑 D3D12、用得上游戏自己的 DLSS 时，才停用。"""
    entry, calls = _feed_check(monkeypatch, tmp_path, present=True, enabled=True, render_api="d3d12")
    assert calls == [False]
    assert entry is not None and "已自动停用" in entry["message"]


def test_feed_restored_when_misdisabled_on_d3d11(monkeypatch, tmp_path):
    """★ 自愈：被 v0.9.5 那个只看文件的判据误停用的机器，自检要把它放回来。"""
    entry, calls = _feed_check(monkeypatch, tmp_path, present=True, enabled=False, render_api="d3d11")
    assert calls == [True], "d3d11 下被停用的 feeder 必须自动放回"
    assert entry is not None and "放回" in entry["message"]


class _Env_FeedAddonToggleTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = TemporaryDirectory()
        self.base = Path(self.tmp.name) / "dlss5"
        self.base.mkdir(parents=True)
        self.disabled = self.base / launcher.ADDON_DISABLED_DIR
        self.config = AppConfig(dlss5_dir=str(self.base))

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()

    def _status(self) -> dict:
        return launch_addons.feed_addon_status(self.config)


@pytest.fixture()
def env_feed_addon_toggle():
    env = _Env_FeedAddonToggleTests()
    yield env
    env._teardown()


def test_disable_removes_the_duplicate_copy(env_feed_addon_toggle) -> None:
    """两处各有一份时，停用必须**真的把根目录那份清掉**（而不是"无需停用"）。"""
    (env_feed_addon_toggle.base / "dlss5-feed.addon64").write_bytes(b"x")
    env_feed_addon_toggle.disabled.mkdir(parents=True, exist_ok=True)
    (env_feed_addon_toggle.disabled / "dlss5-feed.addon64").write_bytes(b"x")
    assert (env_feed_addon_toggle._status()["on"]), "前提：根目录那份在位 ⇒ 状态判据认为启用中"

    result = launch_addons.set_feed_addon_enabled(env_feed_addon_toggle.config, False)

    assert (result["ok"]), result
    assert ("dlss5-feed.addon64" in result.get("removed") or [])
    assert (not (env_feed_addon_toggle.base / "dlss5-feed.addon64").exists()), "根目录那份要被清掉"
    assert ((env_feed_addon_toggle.disabled / "dlss5-feed.addon64").is_file()), "_disabled 那份留着，可还原"
    assert (not env_feed_addon_toggle._status()["on"]), "清完之后状态判据必须一致地说：已停用"


def test_disable_then_enable_round_trip(env_feed_addon_toggle) -> None:
    """正常的一次搬运（只有一份）仍旧要能来回。"""
    (env_feed_addon_toggle.base / "dlss5-feed.addon64").write_bytes(b"x")
    off = launch_addons.set_feed_addon_enabled(env_feed_addon_toggle.config, False)
    assert (off["ok"] and off.get("moved")), off
    assert (not (env_feed_addon_toggle.base / "dlss5-feed.addon64").exists())
    on = launch_addons.set_feed_addon_enabled(env_feed_addon_toggle.config, True)
    assert (on["ok"] and on.get("moved")), on
    assert ((env_feed_addon_toggle.base / "dlss5-feed.addon64").is_file())
    assert (env_feed_addon_toggle._status()["on"])
