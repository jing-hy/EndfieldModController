# SPDX-License-Identifier: AGPL-3.0-only
"""采样与注入时间线：用例层的调用参数必须和**真实端口**一致。

2026-12-11 真机回归（2.0.0-beta.13 启动日志每 5 秒一条）：
- `poll_runtime_watch` 调 `sample(pid, ...)` 漏了 config ⇒ 真实适配器报
  `SamplesAdapter.sample() missing 1 required positional argument: 'pid'`；
- `arm_runtime_watch` 的 `record_phase` 漏了必填 note ⇒ `missing ... 'note'`。

假端口是按 Protocol 自动生成、带默认值的，这类「参数错位」在单测里一直是绿的；
所以这条用例换上**真实适配器**跑一遍，只把底层落盘/进程枚举打桩。
"""
from __future__ import annotations

from endfieldmodcontroller.adapters.crash_ports import SamplesAdapter
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.crash import samples as crash_samples
from endfieldmodcontroller.crash import timeline as crash_timeline
from endfieldmodcontroller.usecases.crash import watch

from support.fakes import fake_crash_ports


def _stub_backends(monkeypatch) -> None:
    monkeypatch.setattr(crash_samples, "reset", lambda config: None)
    monkeypatch.setattr(crash_samples, "sample_runtime",
                        lambda config, pid, *, known_modules: {"ts": 0, "modules": []})
    monkeypatch.setattr(crash_samples, "append", lambda config, entry: None)
    monkeypatch.setattr(crash_timeline, "arm_game_start",
                        lambda config, pid, *, command_line, log: None)
    monkeypatch.setattr(crash_timeline, "record_phase",
                        lambda config, phase, *, pid, note, log: None)
    monkeypatch.setattr(crash_timeline, "poll_game_start",
                        lambda config, pid, *, log: None)


def test_watch_calls_match_the_real_samples_port(tmp_path, monkeypatch):
    """真机那条「采样失败」在假端口下测不出来，这里用真适配器钉住。"""
    _stub_backends(monkeypatch)
    config = AppConfig(runtime_dir=str(tmp_path / "runtime"))
    ports = fake_crash_ports()
    ports.samples = SamplesAdapter()
    logs: list[str] = []
    state = watch.arm_runtime_watch(ports, config, 4242, command_line="Endfield.exe",
                                    log=logs.append)
    watch.poll_runtime_watch(ports, config, 4242, state, log=logs.append, interval=0)
    problems = [m for m in logs if "采样失败" in m or "记录失败" in m]
    assert not problems, problems
