# SPDX-License-Identifier: AGPL-3.0-only
"""主配置 `AppConfig.load` 面对脏文件与异常字段类型的兜底测试。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from endfieldmodcontroller.config import AppConfig


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"{truncated",
        b"[]",
        b"null",
        b"\xff\xfe\x00\x01",
    ],
)
def test_app_config_load_handles_corrupt_files(tmp_path: Path, raw: bytes) -> None:
    path = tmp_path / "config.json"
    path.write_bytes(raw)
    try:
        cfg = AppConfig.load(path)
    except (ValueError, OSError):
        # 明确拒绝损坏配置也算安全，不允许出现 AttributeError / KeyError 等裸崩
        return
    assert isinstance(cfg, AppConfig)


def test_app_config_load_accepts_bom_and_ignores_unknown_keys(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    payload = json.dumps({"unknown_future_key": {"nested": [1, 2, 3]}, "launch_nogui": False})
    path.write_bytes(b"\xef\xbb\xbf" + payload.encode("utf-8"))
    cfg = AppConfig.load(path)
    assert isinstance(cfg, AppConfig)
    assert cfg.launch_nogui is False
