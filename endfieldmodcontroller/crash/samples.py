# SPDX-License-Identifier: AGPL-3.0-only
"""运行时采样：把「每 5 秒一张照片」需要的那几个路径组装好，交给 watchsample。

为什么组装要在这里：Lite 没有 feed / ReShade 日志，生效那份 ReShade.log 的路径由
nr_autostart 决定 —— 这两条都是「怎么动手」，不该让用例层知道。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import edition, nr_autostart, watchsample
from ..config import AppConfig


def reset(config: AppConfig) -> None:
    watchsample.reset(config)


def sample_runtime(config: AppConfig, pid: int, *,
           known_modules: set[str]) -> dict[str, Any] | None:
    """采一张：Lite 不采 feed / ReShade 两路；ReShade 读**生效那份**的路径。"""
    no_reshade = edition.is_lite()
    return watchsample.sample(
        pid,
        known_modules=known_modules,
        feed_log=None if no_reshade else Path(config.dlss5_path) / "dlss5-feed.log",
        reshade_log=None if no_reshade else nr_autostart.reshade_log_path(config),
    )


def append(config: AppConfig, entry: dict[str, Any]) -> None:
    watchsample.append(config, entry)


def read_all(config: AppConfig) -> list[dict[str, Any]]:
    return watchsample.read_all(config)


def summarise(samples: list[dict[str, Any]]) -> str:
    return watchsample.summarise(samples)
