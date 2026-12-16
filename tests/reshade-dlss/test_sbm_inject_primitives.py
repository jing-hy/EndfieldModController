# SPDX-License-Identifier: AGPL-3.0-only
"""注入原语（`sbm/inject.py` + `injector.list_loaded_modules`）的行为测试（2026-12-12 卡 #37）。

只钉"纯判断 + 不碰真进程"的部分：`wait_for_process` / `wait_for_module` 的超时与
"读不到就当没有"的语义。真注入（CreateRemoteThread）只在人工/集成环境验证。
"""
from __future__ import annotations

import pytest

from endfieldmodcontroller import injector
from endfieldmodcontroller.sbm import inject as sbm_inject


def test_wait_for_process_times_out_without_process(monkeypatch):
    monkeypatch.setattr(sbm_inject, "find_process_id", lambda name: 0)
    pid = sbm_inject.wait_for_process("Endfield.exe", timeout=0.05, interval=0.01)
    assert pid == 0


def test_wait_for_process_returns_pid_when_present(monkeypatch):
    monkeypatch.setattr(sbm_inject, "find_process_id", lambda name: 4321)
    assert sbm_inject.wait_for_process("Endfield.exe", timeout=0.05) == 4321


def test_wait_for_module_true_when_loaded(monkeypatch):
    monkeypatch.setattr(sbm_inject, "loaded_modules", lambda pid: ["gameassembly.dll", "ntdll.dll"])
    assert sbm_inject.wait_for_module(1, "GameAssembly.dll", timeout=0.05) is True


def test_wait_for_module_times_out_when_absent(monkeypatch):
    monkeypatch.setattr(sbm_inject, "loaded_modules", lambda pid: ["ntdll.dll"])
    assert sbm_inject.wait_for_module(1, "GameAssembly.dll", timeout=0.05, interval=0.01) is False


def test_is_module_loaded_is_case_insensitive(monkeypatch):
    monkeypatch.setattr(sbm_inject, "loaded_modules", lambda pid: ["SBM.dll"])
    assert sbm_inject.is_module_loaded(1, "sbm.dll") is True
    assert sbm_inject.is_module_loaded(1, "GameAssembly.dll") is False


def test_il2cpp_ready_prefers_the_module_when_readable():
    """读得到模块 ⇒ 以 GameAssembly.dll 为准（不看窗口，避免误判）。"""
    window = lambda pid: True          # noqa: E731 —— 窗口就算有也不算数
    assert sbm_inject.il2cpp_ready(
        1, modules_reader=lambda pid: (["gameassembly.dll"], True), window_probe=window)
    assert not sbm_inject.il2cpp_ready(
        1, modules_reader=lambda pid: (["ntdll.dll"], True), window_probe=window)


def test_il2cpp_ready_falls_back_to_the_window_when_modules_are_unreadable():
    """读不到模块（反作弊拦枚举）⇒ 用"游戏窗口已出现"当 IL2CPP 已就绪的证据。

    2026-12-13 现场：游戏起来 6 秒后模块枚举一直返回空，只按模块判会永远等不到
    GameAssembly.dll（而游戏早就进主界面了）。
    """
    unreadable = lambda pid: ([], False)      # noqa: E731
    assert sbm_inject.il2cpp_ready(1, modules_reader=unreadable,
                                   window_probe=lambda pid: True)
    assert not sbm_inject.il2cpp_ready(1, modules_reader=unreadable,
                                       window_probe=lambda pid: False)


def test_wait_for_il2cpp_returns_true_once_the_window_shows_up():
    """轮询：窗口后出现也能判成就绪（不是只看第一次）。"""
    seen = {"n": 0}

    def probe(pid: int) -> bool:
        seen["n"] += 1
        return seen["n"] >= 2

    assert sbm_inject.wait_for_il2cpp(
        1, timeout=0.2, interval=0.01,
        modules_reader=lambda pid: ([], False), window_probe=probe) is True


def test_wait_for_il2cpp_times_out_when_nothing_is_readable():
    assert sbm_inject.wait_for_il2cpp(
        1, timeout=0.05, interval=0.01,
        modules_reader=lambda pid: ([], False), window_probe=lambda pid: False) is False


def test_list_loaded_modules_ex_reports_readable_for_own_process():
    """自己的进程必然读得到 —— 第二位是"真的读到了"，不是"有没有内容"。"""
    import os

    names, readable = injector.list_loaded_modules_ex(os.getpid())
    assert readable is True and isinstance(names, list)


def test_list_loaded_modules_returns_names_for_own_process():
    """只读枚举：拿当前进程的模块名（读不到就空列表，绝不抛）。"""
    import os

    names = injector.list_loaded_modules(os.getpid())
    assert isinstance(names, list)
    assert any(name.lower() == "kernel32.dll" for name in names), names


def test_list_loaded_modules_is_empty_on_failure(monkeypatch):
    monkeypatch.setattr(injector, "is_windows", lambda: False)
    assert injector.list_loaded_modules(1234) == []


def test_plugin_status_recognizes_runtime_ready_state():
    """现行插件自报 `state=READY`（日志 `[PLUGIN] READY`）：必须认成已生效。"""
    from endfieldmodcontroller.usecases.sbm import models

    assert models.plugin_status_of({"state": "READY"}) == models.STATUS_READY
    assert models.plugin_status_of({}, ["[HOOK] PreLateTick PASS", "[PLUGIN] READY"]) == models.STATUS_READY
    ok, message = models.describe_status(
        switch_on=True, dll_present=True, data_ready=True,
        outcome=models.InjectionOutcome(True, models.RESULT_OK),
        plugin=models.PluginState(data_ready=True, status=models.STATUS_READY))
    assert ok is True and "READY" in message


def test_list_loaded_modules_ex_treats_invalid_handle_as_unreadable(monkeypatch):
    """反作弊拦枚举时快照返回 INVALID_HANDLE_VALUE（ctypes 里是 2⁶⁴-1）。

    2026-12-14 现场：它被当成有效句柄传进未绑签名的 Module32FirstW，注入线程抛出
    `argument 1: OverflowError: int too long to convert`。必须是"读不到"而不是抛异常。"""
    class _FakeKernel32:
        import types as _types
        Module32FirstW = _types.SimpleNamespace()
        Module32NextW = _types.SimpleNamespace()

        def CreateToolhelp32Snapshot(self, *args):
            return 0xFFFFFFFFFFFFFFFF
        def CloseHandle(self, *args):
            raise AssertionError("无效句柄不该 CloseHandle")

    monkeypatch.setattr(injector, "is_windows", lambda: True)
    monkeypatch.setattr(injector, "_kernel32", lambda: _FakeKernel32())
    assert injector.list_loaded_modules_ex(1234) == ([], False)


def test_bind_module_snapshot_binds_every_instance():
    """每个 WinDLL 实例的 argtypes 各管各的 —— 不能因为"绑过一次"就跳过第二个实例。"""
    import types

    libs = [types.SimpleNamespace(Module32FirstW=types.SimpleNamespace(),
                                  Module32NextW=types.SimpleNamespace()) for _ in range(2)]
    for lib in libs:
        injector._bind_module_snapshot(lib)
    assert all(lib.Module32FirstW.argtypes and lib.Module32NextW.argtypes for lib in libs)


def test_kernel32_concurrent_first_init_always_binds(monkeypatch):
    """两个线程同时首次取 kernel32：不能出现"返回的实例没绑 Module32 签名"。"""
    import threading
    import time
    import types

    class _Func:
        def __init__(self):
            self.argtypes = None
            self.restype = None

    names = ("CreateToolhelp32Snapshot", "Process32FirstW", "Process32NextW",
             "OpenProcess", "CloseHandle", "VirtualAllocEx", "VirtualFreeEx",
             "WriteProcessMemory", "GetModuleHandleW", "GetProcAddress",
             "CreateRemoteThread", "WaitForSingleObject", "GetExitCodeThread",
             "Module32FirstW", "Module32NextW")
    created = []

    def fake_win_dll(name, use_last_error=False):
        time.sleep(0.05)
        lib = types.SimpleNamespace(**{n: _Func() for n in names})
        created.append(lib)
        return lib

    monkeypatch.setattr(injector, "_KERNEL32", None)
    monkeypatch.setattr(injector.ctypes, "WinDLL", fake_win_dll)
    results = []
    threads = [threading.Thread(target=lambda: results.append(injector._kernel32()))
               for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5)
    assert len(results) == 2 and results[0] is results[1]
    assert results[0].Module32FirstW.argtypes and results[0].Module32NextW.argtypes
    assert len(created) == 1
