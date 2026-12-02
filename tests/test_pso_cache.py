# SPDX-License-Identifier: AGPL-3.0-only
"""着色器缓存自动清理的回归测试（2026-12-02）。

钉住四件事：
① 缓存**早于**驱动 ⇒ 改名为 .stale-*（不删除，可回滚）；
② 缓存**不早于**驱动 ⇒ 不动（那是游戏在当前驱动下重建过的）；
③ 读不到驱动文件 ⇒ 整个跳过、什么都不改；
④ 改名失败 ⇒ 只报错（ok=False），不抛异常、不影响启动。
"""
from __future__ import annotations

import os
from pathlib import Path

from endfieldmodcontroller import pso_cache

DRIVER = 1_764_000_000.0


def _cache(low: Path, name: str, mtime: float) -> Path:
    low.mkdir(parents=True, exist_ok=True)
    path = low / name
    path.write_bytes(b"cache-bytes")
    os.utime(path, (mtime, mtime))
    return path


def test_stale_cache_is_renamed_not_deleted(tmp_path: Path):
    low = tmp_path / "low"
    cache = _cache(low, "vulkan_pso_cache.bin", DRIVER - 3600)

    result = pso_cache.check_and_clean(local_low_dirs=[low], driver_mtime=DRIVER, stale_after_s=60)

    assert result["ok"] is True
    assert result["cleared"], result
    assert not cache.exists(), "原名必须让位（游戏才会重建）"
    stale = list(low.glob("vulkan_pso_cache.bin.stale-*"))
    assert len(stale) == 1, "改名后的副本要在（可回滚）"
    assert stale[0].read_bytes() == b"cache-bytes", "内容原样保留"


def test_fresh_cache_is_kept(tmp_path: Path):
    low = tmp_path / "low"
    cache = _cache(low, "dx11_pso_cache.bin", DRIVER + 10)

    result = pso_cache.check_and_clean(local_low_dirs=[low], driver_mtime=DRIVER, stale_after_s=60)

    assert result["kept"], result
    assert not result["cleared"]
    assert cache.is_file(), "缓存比驱动新 ⇒ 那是重建过的，不许动"


def test_missing_cache_is_fine(tmp_path: Path):
    low = tmp_path / "low"
    low.mkdir()

    result = pso_cache.check_and_clean(local_low_dirs=[low], driver_mtime=DRIVER, stale_after_s=60)

    assert result["ok"] is True
    assert not result["cleared"]


def test_driver_not_found_skips_everything(tmp_path: Path, monkeypatch):
    low = tmp_path / "low"
    cache = _cache(low, "vulkan_pso_cache.bin", DRIVER - 3600)
    monkeypatch.setattr(pso_cache, "driver_install_mtime", lambda: None)

    result = pso_cache.check_and_clean(local_low_dirs=[low])

    assert result["skipped"] == "driver_not_found"
    assert cache.is_file(), "读不到驱动就什么都不改（宁可不做）"


def test_rename_failure_is_reported_not_raised(tmp_path: Path, monkeypatch):
    low = tmp_path / "low"
    cache = _cache(low, "vulkan_pso_cache.bin", DRIVER - 3600)

    def boom(self, target):
        raise OSError("locked")

    monkeypatch.setattr(Path, "rename", boom)
    result = pso_cache.check_and_clean(local_low_dirs=[low], driver_mtime=DRIVER, stale_after_s=60)

    assert result["ok"] is False
    assert result["errors"]
    assert cache.is_file()
