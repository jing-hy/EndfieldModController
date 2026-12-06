# SPDX-License-Identifier: AGPL-3.0-only
"""注入现场时间线（五个时机各一张照片）：薄转发到 injecttrace。"""
from __future__ import annotations

from typing import Any, Callable

from .. import injecttrace
from ..config import AppConfig


def arm_game_start(config: AppConfig, pid: int, *, command_line: str,
                   log: Callable[[str], None]) -> None:
    injecttrace.arm_game_start(config, pid, command_line=command_line, log=log)


def record_phase(config: AppConfig, phase: str, *, pid: int | None, note: str,
                 log: Callable[[str], None]) -> None:
    injecttrace.record(config, phase=phase, pid=pid, note=note, log=log)


def poll_game_start(config: AppConfig, pid: int, *, log: Callable[[str], None]) -> None:
    injecttrace.poll_game_start(config, pid, log=log)


def read_all(config: AppConfig) -> list[dict[str, Any]]:
    return injecttrace.read_all(config)


def render(entries: list[dict[str, Any]]) -> str:
    return injecttrace.render(entries)
