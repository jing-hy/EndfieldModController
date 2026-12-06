# SPDX-License-Identifier: AGPL-3.0-only
"""`injecttrace`（注入现场时间线）与「资产展开的并发保护」的测试（2026-10-05）。

**为什么要有 `injecttrace`**：用户要求「在一键启动最开始和 xxmi 拉起后和终末地启动后和
终末地关闭和崩溃后**都要收注入列表**」。只抓崩溃那一刻分不出"本来是对的、中途被改坏"
和"一直都是这样" —— 而 `0xC0000135` 恰好有这两种来源（真缺依赖 / 进程内 `LoadLibrary`
失败后异常传播），`expect_missing`（该进进程的两条在不在）就是把它们分开的钥匙。

**为什么要有并发保护**：反馈者 23:50 的日志里出现
「`sha256 校验失败（得到 2d8b3e2f…，期望 e16bcf15…）`」—— 一键启动在两条路径上各展开一次，
而临时文件原先**固定名**，两个线程互踩：一个在算 sha256 时读到另一个正在写的内容。

**要守住的性质**：
* 临时文件路径**每个线程都不同**、且与目标**同目录**（跨盘 `os.replace` 会报 WinError 17）；
* `ensure_all` 与它的实现体分离、外面套着那把锁（第二次进来走"已就位"快路径）；
* 快照带 `phase`/`phase_label`/注入库逐条/游戏目录注入物/`runtime\\dlss5` 状态；
* `record` 增量落盘、`read_all` 能读回、`render` 里五时机与"该进却没进"都写得出来；
* **五个时机在源码里真的都接了**（静态钉住 —— 少接一个，那条时间线就断一节）。
"""
from __future__ import annotations

import inspect
import threading
from pathlib import Path

from endfieldmodcontroller import crashwatch, diagnostics, injecttrace, launcher, runtime_assets
from endfieldmodcontroller.usecases.crash import watch as crash_watch


def _api_source() -> str:
    """拆包后「api 模块」= `api/mixins` 包；扫源码时把各 mixin 拼起来。"""
    from pathlib import Path as _Path
    root = _Path(__file__).resolve().parents[1] / "endfieldmodcontroller" / "api" / "mixins"
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(root.glob("*.py")))

#: 「启动链」= `launch/` 包 + `usecases/` 包（门面只剩导出；编排已搬到用例层）。
LAUNCH_PKG = Path(__file__).resolve().parents[1] / "endfieldmodcontroller" / "launch"
USECASES_PKG = Path(__file__).resolve().parents[1] / "endfieldmodcontroller" / "usecases"


def _launch_source() -> str:
    files = sorted(LAUNCH_PKG.glob("*.py")) + sorted(USECASES_PKG.glob("*.py"))
    return "\n".join(p.read_text(encoding="utf-8") for p in files)


# --------------------------------------------------------------------------- 并发保护
def test_tmp_path_is_unique_and_same_dir(tmp_path):
    """★ 临时文件必须**每个线程都不同**、且与目标同目录。"""
    target = tmp_path / "nvngx_dlssnr.dll"
    seen: list[str] = []

    def worker() -> None:
        seen.append(str(runtime_assets._tmp_path(target)))

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(set(seen)) == len(seen), f"不同线程拿到的临时路径不能重复：{seen}"
    assert str(runtime_assets._tmp_path(target)) not in seen
    for item in seen:
        assert Path(item).parent == tmp_path, "临时文件必须与目标同目录（否则 os.replace 跨盘报错）"
        assert item.endswith(runtime_assets.TMP_SUFFIX)


def test_ensure_all_serializes_its_body():
    """★ `ensure_all` 必须包着那把锁调实现体（第二次进来才会走"已就位"快路径）。"""
    src = inspect.getsource(runtime_assets.ensure_all)
    assert "_ENSURE_ALL_LOCK" in src, "ensure_all 没有套锁"
    assert "_ensure_all_locked" in src, "ensure_all 没有委托给实现体"
    assert hasattr(runtime_assets, "_ensure_all_locked")
    # 实现体本身不该再**取**同一把锁（否则自死锁）。注意判据要精确到 `with` ——
    # 它的 docstring 里会提到这把锁的名字（"调用方必须已持有…"），那不算取锁。
    body = inspect.getsource(runtime_assets._ensure_all_locked)
    assert "with _ENSURE_ALL_LOCK" not in body, "实现体里不许再取同一把锁（会自死锁）"


def test_no_fixed_tmp_name_left():
    """旧的固定临时名写法不许残留（两处都改过）。"""
    src = Path(runtime_assets.__file__).read_text(encoding="utf-8")
    assert "target.name + TMP_SUFFIX)" not in src, "还有地方在用固定临时名"


# --------------------------------------------------------------------------- 时间线
class _Cfg:
    runtime_path = ""

    def __init__(self, root: Path) -> None:
        self.runtime_path = str(root / "runtime")
        self.dlss5_path = str(root / "runtime" / "dlss5")


def _isolate(monkeypatch, root: Path, *, libraries=("X:/a/d3d12.dll", "X:/a/EFMI/d3d11.dll"),
             injections=("d3dcompiler_47.dll", "plugin/poser.dll")) -> _Cfg:
    cfg = _Cfg(root)
    (root / "runtime" / "dlss5").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(injecttrace, "_injection_state",
                        lambda config: {"enabled": True, "extra_libraries": list(libraries),
                                        "signature_len": 12, "config_path": "X:/cfg.json"})
    monkeypatch.setattr(injecttrace, "_dlss5_state",
                        lambda config: {"d3d12.dll": 5592064, "ReShade.ini": 2259,
                                        "dlss5-feed.log": 927, "ReShade.log": 0,
                                        "addons": ["renodx-dlssx.addon64"]})
    from endfieldmodcontroller import game_clean, reshade_integration

    game_dir = root / "game"
    game_dir.mkdir(exist_ok=True)
    monkeypatch.setattr(reshade_integration, "detect_game_dir",
                        lambda config, prefer_actual=False: game_dir)
    monkeypatch.setattr(game_clean, "injection_snapshot", lambda config: set(injections))
    return cfg


def test_snapshot_fields(tmp_path, monkeypatch):
    cfg = _isolate(monkeypatch, tmp_path)
    monkeypatch.setattr(injecttrace, "_process_state",
                        lambda pid: {"pid": pid, "alive": True, "module_count": 40,
                                     "third_party_count": 3, "modules": ["d3d12.dll"],
                                     "expect_missing": ["d3d11.dll"]})
    snap = injecttrace.snapshot(cfg, phase="game-started", pid=1234, note="试试")
    assert snap["phase"] == "game-started"
    assert snap["phase_label"] == "终末地启动后"
    assert snap["note"] == "试试"
    assert snap["injection"]["extra_libraries"] == ["X:/a/d3d12.dll", "X:/a/EFMI/d3d11.dll"]
    assert snap["game_injections"], "游戏目录注入物要收到"
    assert snap["dlss5"]["d3d12.dll"] == 5592064
    assert snap["process"]["expect_missing"] == ["d3d11.dll"]


def test_snapshot_never_raises(tmp_path, monkeypatch):
    """取证失败绝不能反噬主流程：每一项都坏掉也要返回一个 dict。"""
    cfg = _Cfg(tmp_path)
    monkeypatch.setattr(injecttrace, "_injection_state",
                        lambda config: (_ for _ in ()).throw(RuntimeError("boom")))
    monkeypatch.setattr(injecttrace, "_dlss5_state",
                        lambda config: (_ for _ in ()).throw(RuntimeError("boom")))
    snap = injecttrace.snapshot(cfg, phase="crash")
    assert isinstance(snap, dict)
    assert "error" in snap["injection"]
    assert "error" in snap["dlss5"]


def test_record_and_read_roundtrip(tmp_path, monkeypatch):
    cfg = _isolate(monkeypatch, tmp_path)
    monkeypatch.setattr(injecttrace, "_process_state", lambda pid: {})
    logs: list[str] = []
    assert injecttrace.record(cfg, phase="launch-begin", log=logs.append)
    assert injecttrace.record(cfg, phase="xxmi-started", log=logs.append)
    entries = injecttrace.read_all(cfg)
    assert [item["phase"] for item in entries] == ["launch-begin", "xxmi-started"]
    assert injecttrace.trace_path(cfg).name == "injection-trace.jsonl"
    assert any("注入时间线[" in line for line in logs), logs


def test_render_shows_phases_and_missing(tmp_path, monkeypatch):
    cfg = _isolate(monkeypatch, tmp_path)
    monkeypatch.setattr(injecttrace, "_process_state",
                        lambda pid: {"pid": pid, "alive": True, "module_count": 9,
                                     "third_party_count": 2, "modules": ["d3d12.dll"],
                                     "expect_missing": ["d3d11.dll"]})
    injecttrace.record(cfg, phase="game-started", pid=99)
    text = injecttrace.render(config=cfg)
    assert "终末地启动后" in text
    assert "d3d11.dll" in text and "没进" in text, "「该进进程却没进」必须写出来"
    assert "X:/a/d3d12.dll" in text, "注入库要逐条列出"


def test_render_empty_is_explicit():
    text = injecttrace.render([])
    assert "没有记录" in text


# --------------------------------------------------------------------------- 五个时机
def test_five_phases_are_wired_in_source():
    """★ 五个时机**在源码里真的都接了** —— 少一个，那条时间线就断一节。"""
    launcher_src = _launch_source()
    # ⚠️ 实现在 crash/watch.py（crashwatch 只是 re-export 门面，源码里不再有这些字面量）
    crashwatch_src = inspect.getsource(crash_watch)
    diagnostics_src = inspect.getsource(diagnostics)
    # ⚠️ 启动链的编排在 `usecases/bootstrap.py`（经端口记时间线），所以这里认**阶段字面量**
    #    而不是某种调用写法 —— 判据是"这五张真的都接了"，不是"写成什么样"。
    assert '"launch-begin"' in launcher_src
    assert '"xxmi-started"' in launcher_src
    assert 'phase="game-started"' in crashwatch_src, "共用入口里要有启动后那一张"
    assert 'phase="game-exited"' in crashwatch_src
    assert 'phase="crash"' in crashwatch_src
    # 主路径那个监视器必须真的驱动它们（2026-10-05 修的正是"主路径下从来没跑过"）
    assert "arm_runtime_watch" in diagnostics_src
    assert "poll_runtime_watch" in diagnostics_src
    assert "on_game_exit" in diagnostics_src


def test_on_game_exit_is_shared_by_both_watchers():
    """两个监视器共用同一个退出取证入口（判据只有一处）。"""
    assert "on_game_exit" in inspect.getsource(crash_watch.start_watch)
    assert "_after_game_exit" in inspect.getsource(diagnostics)
    src = inspect.getsource(diagnostics._after_game_exit)
    assert "crashwatch.on_game_exit" in src


def test_phases_constant_matches_labels():
    assert set(injecttrace.PHASES) == set(injecttrace._PHASE_LABEL)
    assert len(injecttrace.PHASES) == 5


# --------------------------------------------------------------- 注入缺失提醒（2026-11-30）
def _reset_notice(monkeypatch):
    monkeypatch.setattr(injecttrace, "_WATCH_INFO", {}, raising=False)
    monkeypatch.setattr(injecttrace, "_NOTICE", None, raising=False)


def test_game_injection_notice_flags_official_launcher(tmp_path, monkeypatch):
    """★ 一键启动后从官方启动器进游戏 ⇒ 必须提醒（2026-11-30 现场）。

    判据与注入时间线同一套：注入库里写着 d3d12/d3d11，进程模块里却没有。
    宽限期内不许判 —— 注入是进程起来之后才做的，立刻判会误报。
    """
    cfg = _isolate(monkeypatch, tmp_path)
    _reset_notice(monkeypatch)
    monkeypatch.setattr(injecttrace, "_process_state", lambda pid: {
        "pid": pid, "alive": True, "module_count": 40,
        "modules": ["Endfield.exe", "EndfieldBase.dll"],
        "expect_missing": ["d3d12.dll", "d3d11.dll"]})
    injecttrace.arm_game_start(
        cfg, 4242,
        command_line="Endfield.exe -launcher_lang=zh-cn -force-d3d11 "
                     "-tracking_code=x -launcher_sub_channel=840")
    injecttrace.poll_game_start(cfg, 4242)          # 宽限期内：不许判
    assert injecttrace.pending_notice() is None
    injecttrace._WATCH_INFO["at"] -= injecttrace.INJECTION_GRACE_SECONDS + 1
    injecttrace.poll_game_start(cfg, 4242)
    notice = injecttrace.pending_notice()
    assert notice is not None, "缺了注入却没提醒 ⇒ 用户又只能看到「ReShade 没反应」"
    assert notice["kind"] == "official_launcher"
    assert notice["missing"] == ["d3d12.dll", "d3d11.dll"]
    # 取一次不清除（前端按 key 去重），弹完 dismiss 才不再弹
    assert injecttrace.pending_notice()["key"] == notice["key"]
    assert injecttrace.dismiss_notice(notice["key"]) is True
    assert injecttrace.pending_notice() is None


def test_game_injection_notice_silent_when_modules_present(tmp_path, monkeypatch):
    """注入确实进了进程 ⇒ 一条都不许弹（否则正常玩家天天挨提醒）。"""
    cfg = _isolate(monkeypatch, tmp_path)
    _reset_notice(monkeypatch)
    monkeypatch.setattr(injecttrace, "_process_state", lambda pid: {
        "pid": pid, "alive": True, "module_count": 40,
        "modules": ["Endfield.exe", "d3d12.dll", "d3d11.dll"], "expect_missing": []})
    injecttrace.arm_game_start(cfg, 7, command_line="Endfield.exe -force-d3d11")
    injecttrace._WATCH_INFO["at"] -= injecttrace.INJECTION_GRACE_SECONDS + 1
    injecttrace.poll_game_start(cfg, 7)
    assert injecttrace.pending_notice() is None
    assert injecttrace._WATCH_INFO["checked"] is True


def test_game_notice_when_injected_but_not_d3d11(tmp_path, monkeypatch):
    """★ 2026-12-05：注入都在进程里，但命令行没有 `-force-d3d11` ⇒ 必须弹"服装 Mod 不会生效"。

    用户原话：「现在不是已经有检查 xxmi 是否注入成功的吗，如果没成功可以弹个弹窗说明」。
    现场（用户机诊断包）：命令行只有 `-launcher_lang / -tracking_code / -launcher_sub_channel`
    （官方启动器拉起），游戏走 DX12/Vulkan ⇒ EFMI 的 d3d11.dll 白注入、皮肤一个都不加载，
    而界面上一句话都没有。
    """
    cfg = _isolate(monkeypatch, tmp_path)
    _reset_notice(monkeypatch)
    monkeypatch.setattr(injecttrace, "_process_state", lambda pid: {
        "pid": pid, "alive": True, "module_count": 40,
        "modules": ["Endfield.exe", "d3d12.dll", "d3d11.dll"], "expect_missing": []})
    injecttrace.arm_game_start(
        cfg, 99,
        command_line=('"D:\\game\\Endfield.exe" -launcher_lang=zh-cn '
                      '-tracking_code=x -launcher_sub_channel=840'))
    injecttrace._WATCH_INFO["at"] -= injecttrace.INJECTION_GRACE_SECONDS + 1
    injecttrace.poll_game_start(cfg, 99)

    notice = injecttrace.pending_notice()
    assert notice is not None, "注入成功但没走 DX11 也不提醒 ⇒ 用户永远只会问「为什么不生效」"
    assert notice["kind"] == "not_d3d11"
    assert notice["missing"] == []


def test_no_notice_when_injected_with_d3d11_flag(tmp_path, monkeypatch):
    """带 `-force-d3d11` 且模块齐全 ⇒ 一条都不许弹（否则正常玩家天天挨提醒）。"""
    cfg = _isolate(monkeypatch, tmp_path)
    _reset_notice(monkeypatch)
    monkeypatch.setattr(injecttrace, "_process_state", lambda pid: {
        "pid": pid, "alive": True, "module_count": 40,
        "modules": ["Endfield.exe", "d3d12.dll", "d3d11.dll"], "expect_missing": []})
    injecttrace.arm_game_start(cfg, 100, command_line="Endfield.exe -force-d3d11")
    injecttrace._WATCH_INFO["at"] -= injecttrace.INJECTION_GRACE_SECONDS + 1
    injecttrace.poll_game_start(cfg, 100)
    assert injecttrace.pending_notice() is None


def test_game_injection_notice_respects_turned_off_injection(tmp_path, monkeypatch):
    """用户自己关掉了注入（注入库空 / enabled=False）⇒ 不许弹。

    期望项必须按**注入库的实际内容**算 —— 硬编码两条会让关掉注入的人天天挨提醒。
    """
    cfg = _isolate(monkeypatch, tmp_path)
    _reset_notice(monkeypatch)
    monkeypatch.setattr(injecttrace, "_injection_state", lambda config: {
        "enabled": False, "extra_libraries": [], "signature_len": 0, "config_path": ""})
    monkeypatch.setattr(injecttrace, "_process_state", lambda pid: {
        "pid": pid, "alive": True, "modules": ["Endfield.exe"], "expect_missing": []})
    injecttrace.arm_game_start(cfg, 8)
    injecttrace._WATCH_INFO["at"] -= injecttrace.INJECTION_GRACE_SECONDS + 1
    injecttrace.poll_game_start(cfg, 8)
    assert injecttrace.pending_notice() is None
    assert injecttrace._WATCH_INFO["checked"] is True


def test_injection_notice_is_wired_into_the_shared_watch_entry():
    """★ 静态钉住接线：两个监视器共用的 arm/poll 必须真的接上它。

    少接一处，就会退回到"只有日志、界面上一句话都没有"的老现场。
    """
    arm_src = inspect.getsource(crash_watch.arm_runtime_watch)
    assert "ports.samples.arm_game_start(" in arm_src, "共用入口没接「注入时间线·启动后」那张"
    assert "command_line=command_line" in arm_src
    poll_src = inspect.getsource(crash_watch.poll_runtime_watch)
    assert "ports.samples.poll_game_start(" in poll_src
    # 主路径必须把命令行传进去（否则分不出"官方启动器拉起的"）
    monitor_src = inspect.getsource(diagnostics._monitor_process)
    assert "command_line=command_line" in monitor_src
    # 界面轮询的那条路上要能读到它，且弹完能清
    api_src = _api_source()
    assert "injection_notice" in api_src
    assert "dismiss_injection_notice" in api_src
