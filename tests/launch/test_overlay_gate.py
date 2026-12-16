# SPDX-License-Identifier: AGPL-3.0-only
"""统一面板的「出现门禁」（2026-12-04 用户要求）。

用户原话：「现在 emc 只要启动后看到有终末地，也不管有没有注入 xxmi 还有是不是 emc 启动的，
就直接开统一管理器，这个也要修」。

面板只有在「本次是从管理器启动的」+「XXMI 真注进了进程」+「游戏稳定运行够久」时才该出现；
这几条是纯逻辑，能离线算错，所以全部钉在这里。
"""

from __future__ import annotations

from endfieldmodcontroller import overlay_host


BASE = dict(
    running=True,
    running_since=1000.0,
    now=1020.0,          # 已经跑了 20 秒（> OVERLAY_READY_DELAY）
    launch_intent_at=990.0,
    xxmi_seen=True,
    injected=True,
)


def gate(**overrides):
    kwargs = dict(BASE)
    kwargs.update(overrides)
    return overlay_host.evaluate_overlay_gate(**kwargs)


def test_shows_when_every_condition_holds() -> None:
    decision = gate()
    assert decision["show"] is True
    assert decision["reason"]


def test_rejects_when_game_not_running() -> None:
    assert gate(running=False)["show"] is False


def test_rejects_while_game_is_still_starting() -> None:
    decision = gate(running_since=1015.0)   # 只跑了 5 秒
    assert decision["show"] is False
    assert "秒" in decision["reason"]


def test_rejects_when_not_launched_by_manager() -> None:
    decision = gate(launch_intent_at=0.0)   # 本次会话没点过一键启动
    assert decision["show"] is False
    assert "管理器" in decision["reason"]


def test_rejects_when_game_was_already_running_before_launch() -> None:
    # 游戏 1000 秒就在跑，1900 秒才点的一键启动 => 这是手动开的游戏
    decision = gate(running_since=1000.0, now=1920.0, launch_intent_at=1900.0)
    assert decision["show"] is False
    assert "之前" in decision["reason"]


def test_rejects_when_xxmi_never_started() -> None:
    """2026-12-06 用户纠正：XXMI 拉起游戏后会**自己退出** —— 判据是「本次启动期间见过它」，
    不是「此刻它还在跑」。从没拉起过它才该拒绝。"""
    decision = gate(xxmi_seen=False)
    assert decision["show"] is False
    assert "XXMI" in decision["reason"]


def test_rejects_when_injection_is_missing() -> None:
    decision = gate(injected=False)
    assert decision["show"] is False
    assert "d3d11" in decision["reason"]


def test_shows_when_modules_unreadable_but_manager_launched_xxmi() -> None:
    """反作弊让模块采样读不到时，本次由管理器拉起 XXMI 就按已注入处理（否则面板永不出现）。"""
    decision = gate(injected=False, injected_unreadable=True)
    assert decision["show"] is True
    assert "读不到" in decision["reason"] or "XXMI" in decision["reason"]


def test_unreadable_modules_still_do_not_bypass_manual_launch() -> None:
    assert gate(injected=False, injected_unreadable=True, launch_intent_at=0.0)["show"] is False
    assert gate(injected=False, injected_unreadable=True, xxmi_seen=False)["show"] is False


# ---------------------------------------------------------------------------
# 注入探测：只看**非系统目录**里有没有 EFMI 的 d3d11.dll
# ---------------------------------------------------------------------------


def test_injected_true_when_efmi_d3d11_is_loaded(monkeypatch) -> None:
    modules = [
        r"D:\zmdmod\modecontroller\runtime\builtin\XXMI\EFMI\d3d11.dll",
        r"D:\zmdmod\modecontroller\runtime\dlss5\d3d12.dll",
    ]
    monkeypatch.setattr(
        "endfieldmodcontroller.watchsample.sample",
        lambda pid, **kwargs: {"modules": modules},
    )
    assert overlay_host.injected_in_process(4242) is True


def test_injected_false_when_only_system_modules(monkeypatch) -> None:
    # watchsample 已经把 System32 那类目录过滤掉了 => 列表里没有 d3d11 就是没注入
    # （系统自带的 d3d11.dll 绝不能被当成「XXMI 注进去了」）
    monkeypatch.setattr(
        "endfieldmodcontroller.watchsample.sample",
        lambda pid, **kwargs: {"modules": ["D:/game/nvgpucomp64.dll"]},
    )
    assert overlay_host.injected_in_process(4242) is False


def test_injected_false_when_process_is_unreadable(monkeypatch) -> None:
    monkeypatch.setattr(
        "endfieldmodcontroller.watchsample.sample",
        lambda pid, **kwargs: None,
    )
    assert overlay_host.injected_in_process(4242) is False


def test_injected_false_when_sampling_raises(monkeypatch) -> None:
    def boom(pid, **kwargs):
        raise OSError("拒绝访问")

    monkeypatch.setattr("endfieldmodcontroller.watchsample.sample", boom)
    assert overlay_host.injected_in_process(4242) is False


def test_injected_false_without_pid() -> None:
    assert overlay_host.injected_in_process(0) is False


def test_injected_remembers_earlier_success_when_later_sampling_fails(monkeypatch) -> None:
    """★ 2026-12-06 现场：09:18:21 注入时间线采样成功、09:18:33 门禁采样却拿到空列表。

    模块一旦加载就不会卸载 ⇒ 成功见过一次就够，单次采样失败不该推翻它（否则面板永远
    等不到「注入成功」这一条）。
    """
    from endfieldmodcontroller import watchsample

    watchsample.forget_process()
    assert watchsample.remember_loader(4242, [r"D:\zmdmod\modtest\runtime\builtin\XXMI\EFMI\d3d11.dll"])
    monkeypatch.setattr("endfieldmodcontroller.watchsample.sample", lambda pid, **kwargs: None)
    try:
        assert overlay_host.injected_in_process(4242) is True
    finally:
        watchsample.forget_process()


def test_injection_failure_is_only_final_after_the_grace() -> None:
    """"还没注入"要有一段宽限（2026-12-13）。

    现场：管理器先拉起 XXMI、游戏十几秒后才起来，门禁第一次检查时模块还没进进程 ——
    以前这一条立刻否决并**本局不再检查**，面板因此整局都不出现。
    """
    early = gate(injected=False, running_since=1000.0, now=1015.0, injected_grace=30.0)
    assert early["show"] is False
    assert "注" in early["reason"], early["reason"]
    late = gate(injected=False, running_since=1000.0, now=1040.0, injected_grace=30.0)
    assert late["show"] is False and "d3d11" in late["reason"]
    # 宽限内注入到位 ⇒ 照常显示（不再因为最早那次"没注入"永久否决）
    assert gate(injected=True, running_since=1000.0, now=1012.0,
                injected_grace=30.0)["show"] is True


def test_probe_reports_unreadable_modules_separately(monkeypatch) -> None:
    """读不到模块 ≠ 没注入：`probe` 要把两件事分开报（2026-12-13 现场）。"""
    from endfieldmodcontroller import watchsample
    from endfieldmodcontroller.overlay import process as overlay_process

    monkeypatch.setattr(watchsample, "forget_process", lambda pid=None: None)
    monkeypatch.setattr(watchsample, "loader_seen", lambda pid: False)
    monkeypatch.setattr(watchsample, "sample",
                        lambda pid, **kw: {"modules": [], "modules_ok": False})
    monkeypatch.setattr("endfieldmodcontroller.injector.process_alive", lambda pid: True)
    facts = overlay_process.probe(4242)
    assert facts == {"alive": True, "seen": False, "readable": False, "injected": False}

# ---------------------------------------------------------------------------
# 窗口观感相关的常量 / 无句柄时的安全性
# ---------------------------------------------------------------------------


def test_panel_alpha_is_semi_transparent() -> None:
    assert 0.5 < overlay_host._PANEL_ALPHA < 1.0
    # 浅色面板在亮背景上要更实一点，但也不能实到看不出半透明
    assert overlay_host._PANEL_ALPHA < overlay_host._PANEL_ALPHA_LIGHT < 1.0


def test_panel_radius_matches_css() -> None:
    # overlay.css 的 .ov 是 border-radius: 20px；Region 半径跟着它走
    assert overlay_host._PANEL_RADIUS == 20


def test_style_overlay_window_without_handle_is_safe() -> None:
    info = overlay_host.style_overlay_window(0)
    assert info["ok"] is False
    assert info.get("error")


def test_apply_round_region_without_handle_returns_zero() -> None:
    assert overlay_host.apply_round_region(0) == 0




# ---------------------------------------------------------------------------
# 句柄就绪与 DPI：pywebview 的 window.native 是异步填的，抢跑会让面板没有样式
# ---------------------------------------------------------------------------


def test_resolve_hwnd_returns_handle() -> None:
    class Native:
        Handle = 4242

    class Window:
        native = Native()

    assert overlay_host.resolve_hwnd(Window(), timeout=0.2) == 4242


def test_resolve_hwnd_gives_up_on_timeout() -> None:
    class Window:
        native = None

    # 2026-12-04 实测：start() 回调里立刻取 native 是 None ⇒ 必须等，但等不到要返回 0（不静默崩）
    assert overlay_host.resolve_hwnd(Window(), timeout=0.15) == 0


def test_dpi_scale_without_window_is_one() -> None:
    assert overlay_host._dpi_scale(0) == 1.0


def test_toolwindow_style_constant() -> None:
    # 面板不该出现在任务栏（用户侧观感：「任务栏有图标」）
    assert overlay_host.WS_EX_TOOLWINDOW == 0x80
