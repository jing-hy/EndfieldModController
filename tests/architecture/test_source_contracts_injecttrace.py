# SPDX-License-Identifier: AGPL-3.0-only
"""injecttrace.py 的源码结构契约

从 tests/launch/test_injecttrace.py 拆出来的：断言的是**源码/清单的结构契约**（"某个调用点必须存在""不许出现某写法"），
不是可观察的行为 —— 按测试分层规范只能住在 architecture/。同一批的行为断言仍留在原组。
"""
from __future__ import annotations
from __future__ import annotations
import inspect
import threading
from pathlib import Path
from endfieldmodcontroller import crashwatch, diagnostics, injecttrace, launcher, runtime_assets
from endfieldmodcontroller.usecases.crash import watch as crash_watch

LAUNCH_PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller" / "launch"

USECASES_PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller" / "usecases"


def _api_source() -> str:
    """拆包后「api 模块」= `api/mixins` 包；扫源码时把各 mixin 拼起来。"""
    from pathlib import Path as _Path
    root = _Path(__file__).resolve().parents[2] / "endfieldmodcontroller" / "api" / "mixins"
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(root.glob("*.py")))


def _launch_source() -> str:
    files = sorted(LAUNCH_PKG.glob("*.py")) + sorted(USECASES_PKG.glob("*.py"))
    return "\n".join(p.read_text(encoding="utf-8") for p in files)


def test_no_fixed_tmp_name_left():
    """旧的固定临时名写法不许残留（两处都改过）。

    拆包后暂存路径在接口层（assets/packing.py），门面只剩转发 —— 两处都扫。
    """
    from endfieldmodcontroller.assets import packing as asset_packing

    for path in (Path(runtime_assets.__file__), Path(asset_packing.__file__)):
        src = path.read_text(encoding="utf-8")
        assert "target.name + TMP_SUFFIX)" not in src, f"还有地方在用固定临时名：{path.name}"


def test_ensure_all_lock_is_a_composition_root_singleton():
    """★ 串行锁必须是**组合根里唯一的一个**（每次新建 ⇒ 两个线程各拿各的 ⇒ 并发展开）。

    这条是源码结构契约，所以住在 architecture/：判据是"接口层只建一次锁、
    端口返回它、编排层用的就是端口给的"，不依赖跑起来才能看出的时序。
    """
    from endfieldmodcontroller.adapters import assets_ports as assets_ports_mod
    from endfieldmodcontroller.usecases.assets import expand as uc_expand

    adapter_src = Path(assets_ports_mod.__file__).read_text(encoding="utf-8")
    assert adapter_src.count("threading.Lock()") == 1, "锁必须是模块级单例（只能建一次）"
    assert "return _ENSURE_ALL_LOCK" in adapter_src, "端口必须返回那个单例"
    assert runtime_assets._ENSURE_ALL_LOCK is assets_ports_mod._ENSURE_ALL_LOCK, (
        "门面导出的兼容名必须就是组合根那把锁")
    body = inspect.getsource(uc_expand.ensure_all)
    assert "ports.concurrency.ensure_all_lock()" in body, "编排层必须用注入的锁"


def test_five_phases_are_wired_in_source():
    """★ 五个时机**在源码里真的都接了** —— 少一个，那条时间线就断一节。"""
    launcher_src = _launch_source()
    # ⚠️ 实现在 crash/watch.py（crashwatch 只是 re-export 门面，源码里不再有这些字面量）
    crashwatch_src = inspect.getsource(crash_watch)
    # ⚠️ 启动链的编排在 `usecases/bootstrap.py`（经端口记时间线），所以这里认**阶段字面量**
    #    而不是某种调用写法 —— 判据是"这五张真的都接了"，不是"写成什么样"。
    assert '"launch-begin"' in launcher_src
    assert '"xxmi-started"' in launcher_src
    assert 'phase="game-started"' in crashwatch_src, "共用入口里要有启动后那一张"
    assert 'phase="game-exited"' in crashwatch_src
    assert 'phase="crash"' in crashwatch_src
    # 主路径那个监视器必须真的驱动它们（2026-10-05 修的正是"主路径下从来没跑过"）
    # ⚠️ 拆包后那段编排在 §usecases/diag/monitor.py§，经端口驱动（门面只注入端口）
    monitor_source = _diag_monitor_source()
    assert "arm_runtime_watch" in monitor_source
    assert "poll_runtime_watch" in monitor_source
    assert "on_game_exit" in monitor_source


def _diag_monitor_source() -> str:
    """主路径监视器的编排现在住在 §usecases/diag/monitor.py§（门面只剩注入端口）。"""
    from endfieldmodcontroller.usecases.diag import monitor as uc_monitor

    return inspect.getsource(uc_monitor)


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
    from endfieldmodcontroller.usecases.diag import monitor as uc_monitor

    monitor_src = inspect.getsource(uc_monitor.monitor_process)
    assert "command_line=command_line" in monitor_src
    # 界面轮询的那条路上要能读到它，且弹完能清
    api_src = _api_source()
    assert "injection_notice" in api_src
    assert "dismiss_injection_notice" in api_src
