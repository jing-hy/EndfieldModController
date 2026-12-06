# SPDX-License-Identifier: AGPL-3.0-only
"""把 PyInstaller onefile 留下的临时目录清干净（用户实测到弹窗
`Warning / Failed to remove temporary directory: …\\Temp\\_MEI0002b002`）。

`app._cleanup_stale_mei_dirs()` 的行为约定：
* **只认 `_MEI` 开头的目录**（PyInstaller 的命名），别的一律不碰；
* **跳过当前进程正在用的那个**（`sys._MEIPASS`）；
* **跳过不够老的**（2026-10-08 加）：太新的目录可能正是**另一个实例正在解压**的 ——
  删掉它，对方会在 import 标准库时报 `FileNotFoundError: …\\_MEIxxxxxx\\base_library.zip`
  （用户实测：连点两次 exe，第二个实例崩在 `Unhandled exception in script`）；
* 删不掉（正被别的进程占用）就静默跳过 —— 绝不报错、绝不打扰用户。
"""
from __future__ import annotations
import pytest

import os
import sys
import tempfile
import time
from pathlib import Path

from endfieldmodcontroller.app import _cleanup_stale_mei_dirs


class _Env_StaleTempCleanupTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-mei-")
        self.root = Path(self.tmp.name)
        self.current = self.root / "_MEI000001"
        self.current.mkdir()
        self.old_a = self.root / "_MEI123456"
        self.old_a.mkdir()
        (self.old_a / "some.dll").write_bytes(b"x")
        self.old_b = self.root / "_MEI999999"
        self.old_b.mkdir()
        # ★ 另一个实例"刚解压到一半"的样子：目录很新、里面才落了几个 bootstrap 文件
        self.fresh = self.root / "_MEI777777"
        self.fresh.mkdir()
        (self.fresh / "python314.dll").write_bytes(b"x")
        (self.root / "别动我").mkdir()
        (self.root / "_MEIish.txt").write_text("x", encoding="utf-8")   # 文件，不是目录
        self._age(self.old_a, 3600 * 2)
        self._age(self.old_b, 3600 * 2)
        # 1 秒前：远小于 300 秒阈值（★ 回归要的正是这一点），但已明确"不是未来" ——
        # 否则 Windows 上 `time.time()` 的粗粒度会把"刚创建"的目录偶尔算成负年龄。
        self._age(self.fresh, 1)
        self._saved = getattr(sys, "_MEIPASS", None)
        sys._MEIPASS = str(self.current)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        if self._saved is None:
            try:
                del sys._MEIPASS
            except AttributeError:
                pass
        else:
            sys._MEIPASS = self._saved
        self.tmp.cleanup()

    @staticmethod
    def _age(path: Path, seconds: float) -> None:
        """把目录的 mtime 调老 —— 真正的残留都是"上一次运行"留下的。"""
        stamp = time.time() - seconds
        os.utime(path, (stamp, stamp))


@pytest.fixture()
def env_stale_temp_cleanup():
    env = _Env_StaleTempCleanupTests()
    yield env
    env._teardown()


def test_removes_only_stale_mei_dirs(env_stale_temp_cleanup) -> None:
    removed = _cleanup_stale_mei_dirs([str(env_stale_temp_cleanup.root)])
    assert (sorted(removed) == ["_MEI123456", "_MEI999999"])
    assert (env_stale_temp_cleanup.current.is_dir()), "当前进程正在用的那个绝不能删"
    assert (env_stale_temp_cleanup.fresh.is_dir()), "太新的目录（可能是别的实例正在解压）绝不能删"
    assert ((env_stale_temp_cleanup.root / "别动我").is_dir()), "不相干的目录绝不能碰"
    assert ((env_stale_temp_cleanup.root / "_MEIish.txt").is_file()), "只删目录，不动同名文件"


def test_fresh_dirs_are_never_removed(env_stale_temp_cleanup) -> None:
    """★ 回归（2026-10-08）：连点两次 exe 时，先起来的实例**不许**删掉另一个实例
        正在解压的 `_MEIxxxxxx` —— 那会让对方 import 标准库时报
        `FileNotFoundError: …\\_MEIxxxxxx\\base_library.zip`（用户贴出来的那个崩溃）。
        """
    removed = _cleanup_stale_mei_dirs([str(env_stale_temp_cleanup.root)])
    assert ("_MEI777777" not in removed)
    assert ((env_stale_temp_cleanup.fresh / "python314.dll").is_file()), "对方正在写的文件必须还在"


def test_age_threshold_is_configurable(env_stale_temp_cleanup) -> None:
    """阈值可调：给 0 就退回"不看年龄"的老行为（只给显式调用用）。"""
    removed = _cleanup_stale_mei_dirs([str(env_stale_temp_cleanup.root)], min_age_seconds=0)
    assert ("_MEI777777" in removed)
    assert ("_MEI123456" in removed)


def test_missing_base_is_harmless(env_stale_temp_cleanup) -> None:
    removed = _cleanup_stale_mei_dirs([str(env_stale_temp_cleanup.root / "不存在的目录"), ""])
    assert (removed == [])


def test_source_run_touches_nothing(env_stale_temp_cleanup) -> None:
    """源码方式启动（没有 `sys._MEIPASS`）时**一个都不许动**：看不出谁在跑，
        删错会让正在运行的打包实例当场崩（比启动崩更糟）。"""
    saved = getattr(sys, "_MEIPASS", None)
    try:
        del sys._MEIPASS
    except AttributeError:
        pass
    try:
        removed = _cleanup_stale_mei_dirs([str(env_stale_temp_cleanup.root)])
        assert (removed == [])
        assert (env_stale_temp_cleanup.old_a.is_dir()), "没有自己的目录可比对时不许清理"
    finally:
        if saved is not None:
            sys._MEIPASS = saved


class _Env_EfmiEarlyIncludesTests:
    """EFMI 的 `d3dx.ini` 必须被纠正成"初始化阶段就加载 Mods"。"""
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_efmi_early_includes():
    env = _Env_EfmiEarlyIncludesTests()
    yield env
    env._teardown()


def test_fixes_both_paired_switches(env_efmi_early_includes) -> None:
    from endfieldmodcontroller.launcher import ensure_efmi_early_includes

    with tempfile.TemporaryDirectory(prefix="mc-efmi-early-") as tmp:
        ini = Path(tmp) / "d3dx.ini"
        ini.write_text(
            "[System]\n"
                "screen_width = 3840\n"
                "config_initialization_delay = 0\n"
                "skip_early_includes_load = 1\n"
                "\n[Logging]\ndebug = 0\n",
            encoding="utf-8",
        )
        assert (ensure_efmi_early_includes(ini))
        text = ini.read_text(encoding="utf-8")
        assert ("skip_early_includes_load = 0" in text)
        assert ("config_initialization_delay = -1" in text)
        # 幂等：再跑一次不改动
        assert (not ensure_efmi_early_includes(ini))
        # 段落隔离：其它段里的同名键不该被动
        ini.write_text("[Logging]\nskip_early_includes_load = 1\n[System]\nskip_early_includes_load = 0\n"
                           "config_initialization_delay = -1\n", encoding="utf-8")
        assert (not ensure_efmi_early_includes(ini))


class _Env_EfmiExplicitIncludeTests:
    """`[Key*]` 段必须通过**显式 include** 加载才会被注册。"""
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_efmi_explicit_include():
    env = _Env_EfmiExplicitIncludeTests()
    yield env
    env._teardown()


def test_adds_explicit_include_before_recursive(env_efmi_explicit_include) -> None:
    from endfieldmodcontroller.launcher import ensure_efmi_early_includes

    with tempfile.TemporaryDirectory(prefix="mc-inc-") as tmp:
        ini = Path(tmp) / "d3dx.ini"
        ini.write_text(
            "[Include]\n"
                "include = Core\\EFMI\\main.ini\n"
                "include_recursive = Mods\n"
                "\n[System]\n"
                "skip_early_includes_load = 1\n"
                "config_initialization_delay = 0\n",
            encoding="utf-8")
        assert (ensure_efmi_early_includes(ini))
        text = ini.read_text(encoding="utf-8")
        assert ("include = Mods\\MC_Controller\\controller.ini" in text)
        inc = text.index("include = Mods\\MC_Controller\\controller.ini")
        rec = text.index("include_recursive = Mods")
        assert (inc < rec), "显式 include 必须排在 include_recursive 之前"
        assert ("skip_early_includes_load = 0" in text)


def test_idempotent_on_second_run(env_efmi_explicit_include) -> None:
    from endfieldmodcontroller.launcher import ensure_efmi_early_includes

    with tempfile.TemporaryDirectory(prefix="mc-inc2-") as tmp:
        ini = Path(tmp) / "d3dx.ini"
        ini.write_text("[Include]\ninclude_recursive = Mods\n\n[System]\n"
                           "skip_early_includes_load = 0\n"
                           "config_initialization_delay = -1\n", encoding="utf-8")
        ensure_efmi_early_includes(ini)
        before = ini.read_text(encoding="utf-8")
        assert (not ensure_efmi_early_includes(ini))
        assert (before == ini.read_text(encoding="utf-8"))
        assert (before.count("MC_Controller\\controller.ini") == 1)
