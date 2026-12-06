# SPDX-License-Identifier: AGPL-3.0-only
r"""crash cause.py 的源码结构契约

从 tests/crash/test_crash_cause.py 拆出来的：断言的是**源码/清单的结构契约**（"某个调用点必须存在""不许出现某写法"），
不是可观察的行为 —— 按测试分层规范只能住在 architecture/。同一批的行为断言仍留在原组。
"""
from __future__ import annotations
from __future__ import annotations
import json
import os
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace
import pytest
from endfieldmodcontroller import crashwatch, diagnostics, runtime_assets
from endfieldmodcontroller.crash import bundle_game as _crash_bundle_game
from endfieldmodcontroller.crash import crashsight as _crash_crashsight
from endfieldmodcontroller.crash import game_errors as _crash_game_errors
from endfieldmodcontroller.crash import paths as _crash_paths
from endfieldmodcontroller.crash import snapshot as _crash_snapshot
from endfieldmodcontroller.config import AppConfig




def _api_source() -> str:
    """拆包后「api 模块」= `api/mixins` 包；扫源码时把各 mixin 拼起来。"""
    from pathlib import Path as _Path
    root = _Path(__file__).resolve().parents[2] / "endfieldmodcontroller" / "api" / "mixins"
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(root.glob("*.py")))


@pytest.fixture()
def env(tmp_path, monkeypatch):
    config = AppConfig()
    monkeypatch.setattr(AppConfig, "runtime_path", property(lambda self: tmp_path / "runtime"))
    monkeypatch.setattr(AppConfig, "dlss5_path", property(lambda self: tmp_path / "dlss5"))
    # staging 也要打桩：崩溃记忆会读当前 staging 里的 Mod 名单，不打桩就会读到
    # **开发机上真实的** `runtime\builtin\XXMI\EFMI\Mods`（同一个坑第三次踩到）。
    monkeypatch.setattr(AppConfig, "staging_mods_path",
                        property(lambda self: tmp_path / "runtime" / "EFMI" / "Mods"))
    (tmp_path / "runtime" / "logs").mkdir(parents=True, exist_ok=True)
    (tmp_path / "runtime" / "EFMI" / "Mods").mkdir(parents=True, exist_ok=True)
    dlss5 = tmp_path / "dlss5"
    dlss5.mkdir(parents=True, exist_ok=True)
    return SimpleNamespace(tmp=tmp_path, config=config, dlss5=dlss5)


def _crashed() -> dict:
    """CrashSight 上传了崩溃转储 = 真崩溃（见 crashwatch.is_crash 的判据）。"""
    return {"crash_upload": ["uploadCrash"], "normal_exit": False}


def test_stale_conflict_record_is_ignored(env):
    """很久以前的冲突记录不该给这次崩溃背锅（默认 6 小时窗口）。"""
    diagnostics.record_mod_conflicts(env.config, ok=False, detail="旧记录", conflicts=["旧记录"])
    path = diagnostics.mod_conflict_state_path(env.config)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["at"] = int(time.time() - 12 * 3600)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    cause = crashwatch.classify_cause(env.config, _crashed(), started_at=time.time())
    assert cause["kind"] == "crash"


def test_report_and_bundle_carry_the_cause(env, monkeypatch):
    monkeypatch.setattr(_crash_bundle_game, "collect_game_logs", lambda config, dest: [])
    monkeypatch.setattr(_crash_paths, "_crash_root", lambda: env.tmp / "no-crashes")
    monkeypatch.setattr(_crash_crashsight, "_crash_sight_lines", lambda config, since=None, limit=4: ["uploadCrash"])
    monkeypatch.setattr(_crash_crashsight, "_crash_sight_upload_lines", lambda config, since=None: ["uploadCrash"])
    monkeypatch.setattr(_crash_game_errors, "_extract_game_errors", lambda config, limit=20: [])
    diagnostics.record_mod_conflicts(env.config, ok=False, detail="「MC_A」与「MC_B」冲突", conflicts=["「MC_A」与「MC_B」冲突"])

    evidence = crashwatch.collect_evidence(env.config)
    text = crashwatch._render_report(evidence)
    assert "归因" in text and "Mod 资源冲突" in text

    result = crashwatch.make_bundle(env.config, evidence)
    assert result["cause"]["kind"] == "mod_conflict"
    cause_file = Path(result["dir"]) / "cause.json"
    assert cause_file.is_file()
    assert json.loads(cause_file.read_text(encoding="utf-8"))["kind"] == "mod_conflict"


def test_collect_crash_report_judges_by_uploadcrash_only():
    """`api.collect_crash_report` 的 `crashed` 不许再用 `crash_sight`（防回归）。

    它原本是 `bool(evidence.get("crash_sight"))` —— 于是"CrashSight 目录里有记录"就算崩溃，
    与包内报告、崩溃监控（两处都走 `is_crash`，只认 uploadCrash）判据不一致，
    会让用户在**根本没崩**的情况下被弹窗告知"崩溃 + Mod 资源冲突"。
    """
    root = Path(__file__).resolve().parents[2]
    source = _api_source()
    start = source.index("def collect_crash_report")
    end = source.index("\n    def ", start + 10)
    block = "\n".join(line.split("#", 1)[0] for line in source[start:end].splitlines())

    assert "crashwatch.is_crash(" in block, "collect_crash_report 必须用 crashwatch.is_crash 判崩溃"
    assert "crash_sight" not in block, "不许再用 crash_sight 判崩溃（reportException 会被误判成崩溃）"
