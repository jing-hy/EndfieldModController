# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃取证的回归测试（v1.0.11 补的 WER 判据 + 「崩溃后给出下一步」）。

**为什么要单独一组**：2026-10-05 的一份诊断包里 **8 次真实崩溃全被判成"未发现崩溃迹象"** ——
因为终末地的崩溃处理器会把异常吞掉、CrashSight 只留 `reportException`，而我们原来只认
`uploadCrash`。同时按用户要求，崩溃之后**不许卸功能**，只能给出"清空依赖并重新下载"这条
可点的下一步。四条判据都要钉住：

1. WER 报告（`Sig[3]` = 故障模块）算**真崩溃**；
2. 但**有正常退出卸载统计时优先判正常**（别把"手动关窗口"说成崩溃）；
3. 建议**只在崩溃点落在图形 / 注入链**（dxgi / d3d11 / d3d12 / nvngx…）时给 —— 崩在
   `unityplayer` 这类游戏自己的模块上，重装依赖是白折腾；
4. 建议要**真的进崩溃包与崩溃报告**（前端弹窗与事后翻日志都靠它）。

全部离线：不联网、不碰真实游戏目录 / 真实 WER 目录，路径都指到 tmp_path。
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from endfieldmodcontroller import crashwatch, diagnostics
from endfieldmodcontroller.crash import bundle_env as _crash_bundle_env
from endfieldmodcontroller.crash import bundle_game as _crash_bundle_game
from endfieldmodcontroller.crash import bundle_side as _crash_bundle_side
from endfieldmodcontroller.crash import crashsight as _crash_crashsight
from endfieldmodcontroller.crash import game_errors as _crash_game_errors
from endfieldmodcontroller.crash import player_log as _crash_player_log
from endfieldmodcontroller.config import AppConfig


@pytest.fixture()
def env(tmp_path, monkeypatch):
    config = AppConfig()
    monkeypatch.setattr(AppConfig, "runtime_path", property(lambda self: tmp_path / "runtime"))
    monkeypatch.setattr(AppConfig, "dlss5_path", property(lambda self: tmp_path / "dlss5"))
    monkeypatch.setattr(AppConfig, "staging_mods_path",
                        property(lambda self: tmp_path / "runtime" / "EFMI" / "Mods"))
    for path in (tmp_path / "runtime" / "logs", tmp_path / "dlss5",
                 tmp_path / "runtime" / "EFMI" / "Mods"):
        path.mkdir(parents=True, exist_ok=True)
    return SimpleNamespace(tmp=tmp_path, config=config, dlss5=tmp_path / "dlss5")


def _wer_file(directory: Path, *, module: str, mtime: float, name: str = "AppCrash_x.wer") -> Path:
    """造一份真的 WER 报告（UTF-16LE，与 Windows 写出来的编码一致）。"""
    path = directory / name
    directory.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "Version=1\n"
        "EventType=APPCRASH\n"
        "Sig[0].Name=应用程序名\nSig[0].Value=Endfield.exe\n"
        "Sig[3].Name=故障模块名称\n"
        f"Sig[3].Value={module}\n"
        "Sig[6].Value=c0000005\n",
        encoding="utf-16",
    )
    os.utime(path, (mtime, mtime))
    return path


@pytest.fixture()
def wer_dir(tmp_path, monkeypatch):
    """把 WER 报告目录换成 tmp（绝不读这台机器真实的 WER 归档）。"""
    directory = tmp_path / "wer"
    directory.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(diagnostics, "wer_report_paths", lambda limit=8: sorted(directory.glob("*.wer")))
    return directory


# ---------------------------------------------------------------------------
# ① WER 判据
# ---------------------------------------------------------------------------
def test_wer_report_counts_as_crash():
    evidence = {"crash_upload": [], "normal_exit": False, "wer_crash": True}
    assert crashwatch.is_crash(evidence) is True


def test_normal_exit_beats_wer():
    """有卸载统计 ⇒ 正常退出，哪怕同一次运行里出现过 WER 记录。"""
    evidence = {"crash_upload": [], "normal_exit": True, "wer_crash": True}
    assert crashwatch.is_crash(evidence) is False


def test_wer_modules_parsed_and_time_filtered(env, monkeypatch, wer_dir):
    started = time.time()
    _wer_file(wer_dir, module=r"D:\Game\dxgi.dll", mtime=started + 1)          # 本次运行期间
    _wer_file(wer_dir, module="nvgpucomp64.dll", mtime=started - 3600, name="AppCrash_old.wer")

    assert crashwatch.wer_crash_modules(started) == ["dxgi.dll"], "只认本次运行时段的报告，且取 basename"


def test_wer_modules_empty_without_reports(env, wer_dir):
    assert crashwatch.wer_crash_modules(time.time()) == []


# ---------------------------------------------------------------------------
# ② 故障模块归并（DLSS5 插件自己的记录 + WER）
# ---------------------------------------------------------------------------
def test_fault_modules_merges_and_dedupes(env):
    evidence = {"dlss5_crash": {"module": "dxgi.dll"}, "wer_modules": ["DXGI.DLL", "d3d11.dll"]}
    assert crashwatch.fault_modules(env.config, evidence) == ["dxgi.dll", "d3d11.dll"]


def test_fault_modules_reads_dlss5_log_when_evidence_missing(env):
    """`evidence` 里没有时回落到读 `dlss5-feed.log` 的 CRASH RECORDED（真实格式就是一整行）。"""
    (env.dlss5 / "dlss5-feed.log").write_text(
        "11:47:05.434  ### CRASH RECORDED ###  exception 0xC0000005 (reading address FFFFFFFFFFFFFFFF)"
        " at 00007FFACD5BA816 in D:\\Game\\dxgi.dll; this add-on was last doing: nothing yet\n",
        encoding="utf-8")
    modules = crashwatch.fault_modules(env.config, {"_started_at": time.time()})
    assert modules and modules[0] == "dxgi.dll"


# ---------------------------------------------------------------------------
# ③ 建议：只在图形 / 注入链那层给
# ---------------------------------------------------------------------------
def _crashed_on(module: str, *, alive: float = 67.0) -> dict:
    return {
        "crash_upload": [], "normal_exit": False, "wer_crash": True,
        "wer_modules": [module], "dlss5_crash": {}, "process": {"alive_seconds": alive},
    }


def test_crash_advice_offered_for_graphics_layer(env):
    advice = crashwatch.crash_advice(env.config, _crashed_on("dxgi.dll"))
    assert advice["action"] == "reset_dependencies_and_redownload"
    assert advice["fault_modules"] == ["dxgi.dll"]
    assert "清空依赖" in advice["message"] and "Mod 库" in advice["message"]


def test_crash_advice_not_offered_for_game_modules(env):
    """崩在游戏自己的模块上 ⇒ 不给重装建议（那是白折腾，且会让用户以为能修好）。"""
    assert crashwatch.crash_advice(env.config, _crashed_on("unityplayer.dll")) == {}


def test_crash_advice_not_offered_for_normal_exit(env):
    evidence = dict(_crashed_on("dxgi.dll"), normal_exit=True)
    assert crashwatch.crash_advice(env.config, evidence) == {}


def test_crash_advice_does_not_touch_function_switches(env):
    """**不卸功能**：给建议的过程不许改任何插件开关（用户明确要求的红线）。"""
    before = (env.config.dlss5_addon_enabled, env.config.firstperson_addon_enabled)
    crashwatch.crash_advice(env.config, _crashed_on("dxgi.dll"))
    after = (env.config.dlss5_addon_enabled, env.config.firstperson_addon_enabled)
    assert before == after
    assert not hasattr(crashwatch, "apply_addon_guard"), "自动停用插件那条路必须已经撤掉"


# ---------------------------------------------------------------------------
# ④ 建议要真的进崩溃包与报告
# ---------------------------------------------------------------------------
def test_make_bundle_puts_advice_into_result_and_report(env, monkeypatch, wer_dir):
    started = time.time()
    _wer_file(wer_dir, module="dxgi.dll", mtime=started + 1)
    # 打桩掉所有"读这台机器真实环境"的收集步骤（本测试只关心 advice 有没有落地）
    # ⚠️ 补丁打在**真正被调用的那个模块**上（crashwatch 只是 re-export 门面）
    for module, names in (
        (_crash_bundle_game, ("_collect_crash_dumps", "_collect_full_game_logs",
                              "_collect_game_config")),
        (_crash_bundle_side, ("_collect_event_log", "_collect_mods_tree", "_collect_xxmi_log")),
        (_crash_bundle_env, ("_collect_extra_evidence",)),
    ):
        for name in names:
            monkeypatch.setattr(module, name, lambda *a, **k: None, raising=False)
    monkeypatch.setattr(_crash_bundle_game, "collect_game_logs", lambda *a, **k: [])   # 返回值要参与 len()
    monkeypatch.setattr(_crash_crashsight, "_crash_sight_lines", lambda *a, **k: [])
    monkeypatch.setattr(_crash_crashsight, "_crash_sight_upload_lines", lambda *a, **k: [])
    monkeypatch.setattr(_crash_player_log, "_normal_exit_marker", lambda: False)
    monkeypatch.setattr(_crash_game_errors, "_extract_game_errors", lambda *a, **k: [])

    evidence = crashwatch.collect_evidence(env.config, started_at=started,
                                          exit_time=started + 67, alive_seconds=67)
    assert evidence["wer_crash"] is True and evidence["wer_modules"] == ["dxgi.dll"]

    bundle = crashwatch.make_bundle(env.config, evidence)

    assert bundle["crashed"] is True
    assert bundle["advice"]["action"] == "reset_dependencies_and_redownload"
    report = Path(bundle["bundle"]) / "controller-crash-report.log"
    assert "崩溃后的建议" in report.read_text(encoding="utf-8")

    # 前端拿的是 `take_bundle()` 那一份 —— 它必须带着同一条建议
    crashwatch._WATCH["bundle"] = bundle
    assert (crashwatch.take_bundle() or {}).get("advice", {}).get("action") \
        == "reset_dependencies_and_redownload"


# ---------------------------------------------------------------------------
# ⑤ 「进程消失」也必须给出退出码（2026-10-05 反馈者 Intel Arc 那台暴露的判据缺口）
#
# 现场：那份包里 `note=auto-postmortem: process_disappeared`，而控制器**从头到尾握着
# 有效句柄**。根因是判据顺序 —— 退出码只挂在"句柄报退出"那条路径上，而进程一退出，
# `_find_process_ids` 下一次轮询就返回空，于是永远落到"进程名消失"分支。
# 关键事实：句柄在进程退出后**依然有效**（只要没 CloseHandle），`GetExitCodeProcess`
# 照样读得出退出码 —— 缺的不是能力，是顺序。
# ---------------------------------------------------------------------------


def test_gone_reason_prefers_exit_code(monkeypatch):
    monkeypatch.setattr(diagnostics, "_process_exit_code", lambda handle: 3221225781)
    reason, code = diagnostics._gone_reason(1234)
    assert reason == "exit_code=3221225781"
    assert code == 3221225781
    assert "0xC0000135" in diagnostics.describe_exit_code(code)


def test_gone_reason_treats_still_active_as_no_code(monkeypatch):
    """`259` = `STILL_ACTIVE`，**不是退出码** —— 竞态里读到它只能降级。"""
    monkeypatch.setattr(diagnostics, "_process_exit_code", lambda handle: diagnostics._STILL_ACTIVE)
    reason, code = diagnostics._gone_reason(1234)
    assert reason == "process_disappeared" and code is None


def test_gone_reason_without_handle_degrades(monkeypatch):
    """拿不到句柄（游戏以管理员运行、而我们没提权）时才允许降级。"""
    monkeypatch.setattr(diagnostics, "_process_exit_code",
                        lambda handle: pytest.fail("拿不到句柄时不该去读退出码"))
    reason, code = diagnostics._gone_reason(None)
    assert reason == "process_disappeared" and code is None


def test_monitor_reports_exit_code_when_process_vanishes(env, monkeypatch):
    """钉住**调用点**：走"进程名消失"那条路径时，取证收到的必须已经是退出码。"""
    calls = {"find": 0}

    def fake_find(image_name):
        calls["find"] += 1
        return [4242] if calls["find"] == 1 else []

    captured: dict[str, object] = {}
    monkeypatch.setattr(diagnostics, "_find_process_ids", fake_find)
    monkeypatch.setattr(diagnostics, "_process_command_line", lambda pid: "")
    monkeypatch.setattr(diagnostics, "_open_process_handle", lambda pid: 99)
    monkeypatch.setattr(diagnostics, "_process_exited", lambda handle: False)
    monkeypatch.setattr(diagnostics, "_process_exit_code", lambda handle: 0)
    monkeypatch.setattr(diagnostics, "_close_handle", lambda handle: None)
    monkeypatch.setattr(diagnostics.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(diagnostics, "_capture_postmortem",
                        lambda config, game_dir, reason, **kw:
                            captured.update({"reason": reason, "pid": kw.get("pid")}))

    diagnostics._monitor_process(env.config, env.tmp, "Endfield.exe", timeout=30.0)

    assert captured.get("reason") == "exit_code=0", captured
    # pid 也必须一路传下去（2026-10-07）：进程虽然已经退出，只要句柄还在，
    # 就仍能读到模块清单 —— 那是"退出那一刻谁在进程里"的唯一来源。
    assert captured.get("pid") == 4242, captured


# ---------------------------------------------------------------------------
# ⑦ 游戏日志目录的**厂商段**：国服 Hypergryph / 国际服 Gryphline 都要认（2026-10-07）
# ---------------------------------------------------------------------------


def test_endfield_local_low_accepts_both_vendors(tmp_path, monkeypatch):
    """★ 回归（2026-10-07 对照两个反馈者的包查出）：**两家厂商都要认**。

    项目里曾有四处把厂商写死成 `Hypergryph`，而国际服/其它渠道的游戏日志在
    `Gryphline\\Endfield` 下 ⇒ 那些判据在国际服机器上**全部静默失效**。实测后果：
    `crashwatch.streamline_manifest_broken()` 读不到 `Player.log` ⇒ "检测到 Streamline
    的 server manifest 报错就自动换新版运行库"这条**一次都没触发过**
    （issue #16 换上 v1.1.1 之后，包里仍然是 10 条 `parseServerManifest` 报错）。
    """
    from endfieldmodcontroller import crashwatch, fsutil

    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    only_global = tmp_path / "AppData" / "LocalLow" / "Gryphline" / "Endfield"
    only_global.mkdir(parents=True)

    dirs = fsutil.endfield_local_low_dirs()
    assert len(dirs) == 2, dirs                       # 两个都返回，调用方能区分"没读到"与"没去看"
    assert dirs[0] == only_global, dirs               # 存在的排前面
    assert crashwatch._endfield_local_low() == only_global


def test_streamline_judgement_works_on_gryphline_layout(tmp_path, monkeypatch):
    """同族：判据在国际服目录布局下**真的能命中**（不是只认路径、判据仍失效）。"""
    from endfieldmodcontroller import crashwatch
    from endfieldmodcontroller.config import AppConfig

    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    folder = tmp_path / "AppData" / "LocalLow" / "Gryphline" / "Endfield"
    folder.mkdir(parents=True)
    (folder / "Player.log").write_text(
        "[Error][streamline][error]ota.cpp:329[parseServerManifest] Unexpected line in manifest file: x\n",
        encoding="utf-8")

    config = AppConfig(runtime_dir=str(tmp_path / "runtime"))
    detail = crashwatch.streamline_manifest_broken(config)
    assert detail, "国际服布局下应当命中 Streamline 判据"