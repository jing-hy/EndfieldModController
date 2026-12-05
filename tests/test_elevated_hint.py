# SPDX-License-Identifier: AGPL-3.0-only
"""管理员权限提示必须说**用户手上真有的那个文件**（2026-12-05 用户要求）。

现场：打包版用户点一键启动，报「请关闭本控制器，右键 run.vbs / run.bat 选「以管理员身份
运行」后重试」—— 他手上根本没有这两个文件（它们只存在于源码仓库）。用户原话：
「这里文案也要改，应该是提权exe文件」。
"""
from endfieldmodcontroller import launcher, selfupdate


def test_hint_points_at_exe_when_frozen(monkeypatch):
    monkeypatch.setattr(selfupdate, "is_frozen", lambda: True)
    hint = launcher.elevated_start_hint()
    assert "EndfieldModController.exe" in hint
    assert "run.bat" not in hint


def test_hint_points_at_run_bat_for_source_runs(monkeypatch):
    monkeypatch.setattr(selfupdate, "is_frozen", lambda: False)
    hint = launcher.elevated_start_hint()
    assert "run.bat" in hint
