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


def test_list_loaded_modules_returns_names_for_own_process():
    """只读枚举：拿当前进程的模块名（读不到就空列表，绝不抛）。"""
    import os

    names = injector.list_loaded_modules(os.getpid())
    assert isinstance(names, list)
    assert any(name.lower() == "kernel32.dll" for name in names), names


def test_list_loaded_modules_is_empty_on_failure(monkeypatch):
    monkeypatch.setattr(injector, "is_windows", lambda: False)
    assert injector.list_loaded_modules(1234) == []
