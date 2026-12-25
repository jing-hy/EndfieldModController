# SPDX-License-Identifier: AGPL-3.0-only
"""钉住「完成时进度必须也在 100%」（2026-10-03 用户报的进度问题）。

**症状**：「**动态显示安装完成，但是进度条才走了一半**」。

**根因**：进度条优先用 `byte_percent`（字节口径），而它是按"预估总字节"算的；
后端完成分支原先只把 `percent` 对齐到 100，`byte_percent` 仍停在「已下 / 预估」的比例上 ——
预估偏大时就只走一半：文字说完成、条停在一半。与「完成时 100% 必须和 N/N 对得上」同理。

这里**真跑一次**「一键更新组件」的 dry_run（不联网、不下载任何东西）：把外部步骤全部换成
"本地已知结果"，只留下任务状态机；其中一个下载阶段上报「100 MB 的包只下到 50 MB」，
然后断言**完成后的进度快照**：`byte_percent` 被对齐到 100、`expected_bytes` 收敛到实际字节。

（原来这里读 `start_full_update` 的源码找 `task["byte_percent"] = 100.0` 这串字符，
  只能证明那行字在，证明不了"完成时真的落成 100"。）

前端那一半（跑完即 100 的兜底要压过 byte_percent、百分数取整）在
`frontend/tests/deps-progress.test.js`。
"""
from __future__ import annotations

import threading
import time
from unittest import mock

import pytest

from endfieldmodcontroller import api as api_mod
from endfieldmodcontroller import (
    dependencies, dlss5_fetcher, launcher, runtime_assets, runtime_deps, updates,
)
from endfieldmodcontroller.config import AppConfig

HALF_BYTES = 50_000_000          # 实际下到的字节
EXPECTED_BYTES = 100_000_000     # 后端预估的总字节（偏大一倍）


@pytest.fixture()
def inst(tmp_path):
    """一个绕过 __init__ 的 api 实例 + 临时数据根（不碰真实环境、不联网）。"""
    for name in ("runtime", "library", "runtime/logs"):
        (tmp_path / name).mkdir(parents=True, exist_ok=True)
    api = api_mod.EndfieldModControllerApi.__new__(api_mod.EndfieldModControllerApi)
    api.config = AppConfig(
        runtime_dir=str(tmp_path / "runtime"),
        library_dir=str(tmp_path / "library"),
        dlss5_dir=str(tmp_path / "runtime" / "dlss5"),
        builtin_runtime_dir=str(tmp_path / "runtime" / "builtin"),
    )
    api._dep_task = None
    api._mods_cache = []
    api._mods_lock = threading.Lock()
    api._mods_gen = 0
    return api


def _run_full_update(api) -> dict:
    """真跑一次 dry_run 全量更新，返回 {"mid": 中途快照, "final": 完成快照}。"""
    seen: dict = {}

    def fake_update_all(specs, library_dir, *, dry_run=False, enabled_only=False,
                        progress=None, byte_progress=None):
        # 模拟"100 MB 的包只下到 50 MB 就判完成"—— 预估偏大的那种局面
        if byte_progress:
            byte_progress(0, 1, "big", HALF_BYTES, EXPECTED_BYTES)
        if progress:
            progress(0, 1, "big", "下载中")
        seen["mid"] = dict(api._dep_task or {})
        return []

    with mock.patch.object(launcher, "_append_log", lambda cfg, msg, **kw: None), \
            mock.patch.object(runtime_assets, "asset_report", lambda cfg: {}), \
            mock.patch.object(runtime_deps, "dry_run_results", lambda cfg: []), \
            mock.patch.object(dlss5_fetcher, "component_report", lambda cfg: {}), \
            mock.patch.object(dependencies, "update_all", fake_update_all), \
            mock.patch.object(updates, "check_updates", lambda cfg, log=None: {}):
        api.start_full_update(dry_run=True)
        deadline = time.time() + 30
        while time.time() < deadline:
            snapshot = api.get_dependency_progress()
            if not snapshot.get("running"):
                return {"mid": seen.get("mid") or {}, "final": snapshot}
            time.sleep(0.02)
    raise AssertionError("一键更新在 30 秒内没结束（测试里的假后端太慢了？）")


def test_completion_aligns_byte_percent_and_expected_bytes(inst):
    """★ 完成分支：byte_percent 一起对齐 100，expected_bytes 收敛到实际字节。"""
    out = _run_full_update(inst)
    mid, final = out["mid"], out["final"]

    # 前提：中途已接入全进度（plan_ready=True），byte_percent 与 percent 一致且落在 (0, 50)
    assert mid.get("plan_ready") is True
    assert 0.0 < float(mid.get("byte_percent") or 0.0) < 50.0, mid.get("byte_percent")
    assert mid.get("byte_percent") == mid.get("percent")
    assert mid.get("expected_bytes") == EXPECTED_BYTES

    assert final.get("running") is False
    assert final.get("percent") == 100.0
    assert final.get("byte_percent") == 100.0, (
        "完成时 byte_percent 还停在半路 —— 前端优先用它，会显示「完成 + 一半」")
    assert final.get("expected_bytes") == final.get("computed_bytes"), (
        "expected_bytes 没收敛到实际字节 —— 界面上字节数那行也会停在半路")
    assert final.get("expected_bytes") == HALF_BYTES
