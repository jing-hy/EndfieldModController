# SPDX-License-Identifier: AGPL-3.0-only
"""启动链路的**组合根**：组装端口 → 注入用例。启动顺序不在这里。

为什么留着这个文件、而且这么薄：`launcher.*` 是 61 个调用方与 400+ 处测试用的兼容面，
它们按 `launcher.launch(...)` 调；真正的编排（先做哪步、什么条件下中止/跳过）已经搬到
`usecases/bootstrap.py`，这里只把 `adapters.build_ports()` 造出来的实现注入进去。

分层（改之前先读 `endfieldmodcontroller/usecases/bootstrap.py` 的模块说明）：
```text
launch/sequence.py（本文件：组装注入）
   ↓
usecases/bootstrap.py（顺序唯一 + 判断）
   ↓ 只依赖 Protocol
usecases/ports.py
   ↑ 实现
adapters/launch_ports.py（薄转发到 launch/* 与既有顶层模块）
```
"""
from __future__ import annotations

from typing import Any

from ..adapters.launch_ports import build_ports as _build_ports
from ..config import AppConfig
from ..usecases import bootstrap as _bootstrap
# 门面（`launcher.*`）与既有测试按这些名字取用；实现已经搬到用例层，这里重导出同一个对象。
from ..usecases.bootstrap import (  # noqa: F401
    launch_env_from,
    missing_modules_block,
)


def build_launch_env(config: AppConfig, *, existing_reshade: bool = False) -> dict[str, str]:
    """把当前环境快照交给纯函数算启动环境（`os.environ` 的读取在端口里）。"""
    return _bootstrap.build_launch_env(config, _build_ports(),
                                       existing_reshade=existing_reshade)


def build_launch_command(config: AppConfig, *, start_game: bool = False) -> list[str]:
    return _bootstrap.build_launch_command(config, _build_ports(), start_game=start_game)


def align_staging(config: AppConfig) -> dict[str, Any]:
    """把"中转 Mod 目录"对齐到本次生效的 EFMI（判据在 `usecases/config/staging.py`）。

    ⚠️ 这里必须有实体（2026-12-13 现场）：`api/mixins/launch.py` 调的是
    `launcher.align_staging`，而门面只是重导出 —— 没有这个包装就是运行时 AttributeError，
    对齐从来没真正跑过。**入口必须注入端口**（否则顺序与判断会绕过用例层）。
    """
    return _build_ports().files.align_staging(config)


def launch_official_gui(config: AppConfig) -> dict[str, Any]:
    return _bootstrap.launch_official_gui(config, _build_ports())


def install_missing_dependencies(config: AppConfig) -> list[dict[str, Any]]:
    return _bootstrap.install_missing_dependencies(config, _build_ports())


def launch(
    config: AppConfig,
    *,
    dry_run: bool = True,
    start_game: bool = False,
    inject_timeout: float = 60.0,
) -> dict[str, Any]:
    return _bootstrap.launch(
        config, _build_ports(),
        dry_run=dry_run, start_game=start_game, inject_timeout=inject_timeout)
