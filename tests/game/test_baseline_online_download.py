# SPDX-License-Identifier: AGPL-3.0-only
"""净化官方 CDN 真实下载验证（只挑最小的文件验证链路，校验完立即删除）。

按维护者要求保留真实的官方 CDN 下载验证：
* 全量测试时标 `@pytest.mark.online`，与主体离线测试**并行独立通道**运行；
* 只从官方清单/候选快照中挑选**体积最小**的可下载文件（避免每次下载几十 MB）；
* 校验下载结果（`ok`、文件存在、字节数一致）后，在 `finally` 中**立即删除**下载产物。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from endfieldmodcontroller import game_original
from endfieldmodcontroller.config import AppConfig


def _pick_smallest_official_file(cfg: AppConfig, official: dict) -> tuple[str, int]:
    """从候选清单/官方清单里挑一个体积最小、确实存在于官方 CDN 的文件。"""
    candidates: list[tuple[int, str]] = []
    # 优先看随包候选快照（已记录官方 CDN 上 exists + size，免得逐个 HEAD 探测）
    snapshot = game_original.read_candidate_snapshot() or {}
    snap_files = snapshot.get("files") if isinstance(snapshot, dict) else None
    if isinstance(snap_files, list):
        for info in snap_files:
            if not isinstance(info, dict) or not info.get("exists"):
                continue
            rel = str(info.get("relative") or info.get("path") or "").strip()
            size = int(info.get("size") or 0)
            if rel and size > 0:
                candidates.append((size, rel))
    elif isinstance(snap_files, dict):
        for rel, info in snap_files.items():
            if not isinstance(info, dict) or not info.get("exists"):
                continue
            size = int(info.get("size") or 0)
            if size > 0:
                candidates.append((size, str(rel)))

    if not candidates:
        for item in official.get("files") or []:
            if not isinstance(item, dict):
                continue
            rel = str(item.get("path") or item.get("relative") or "").strip()
            size = int(item.get("size") or 0)
            if rel and size > 0:
                candidates.append((size, rel))

    if not candidates:
        # 兜底：探测候选文件，找第一个在 CDN 上存在的最小文件
        for rel in game_original.candidate_files(cfg):
            url = game_original.official_file_url(official, rel)
            probe = game_original.official_probe(url, timeout=15)
            if probe.get("exists") and int(probe.get("size") or 0) > 0:
                candidates.append((int(probe["size"]), rel))
                break

    assert candidates, "没有找到可供小文件下载验证的官方 CDN 文件"
    size, rel = min(candidates, key=lambda pair: pair[0])
    return rel, size


@pytest.mark.online
@pytest.mark.env
def test_official_cdn_downloads_smallest_file_and_cleans_up(tmp_path: Path) -> None:
    """真实从官方 CDN 下载一个最小文件验证净化下载链路，校验完成后立即删除。"""
    game_dir = tmp_path / "game"
    game_dir.mkdir(parents=True, exist_ok=True)
    (game_dir / "Endfield.exe").write_bytes(b"MZ")
    cfg = AppConfig(
        data_root=str(tmp_path),
        runtime_dir=str(tmp_path / "runtime"),
        game_exe=str(game_dir / "Endfield.exe"),
    )

    fetched = game_original.fetch_official(cfg, timeout=20)
    assert fetched.get("ok") is True, f"拉取官方清单失败：{fetched}"
    official = game_original.read_official(cfg) or {}
    relpath, expected_size = _pick_smallest_official_file(cfg, official)

    # 防御性检查：这里只允许下小文件做链路验证，绝不误下几十 MB 的大模块
    assert expected_size <= 10 * 1024 * 1024, f"挑到的文件过大（{expected_size} B）：{relpath}"

    target = game_dir / relpath
    try:
        result = game_original.download_official_file(
            cfg, relpath, timeout=60, expected_size=expected_size,
        )
        assert result.get("ok") is True, f"官方小文件下载失败（{relpath}）：{result}"
        assert target.is_file(), f"下载后目标文件不存在：{target}"
        assert target.stat().st_size == expected_size, (
            f"下载字节数不一致：{target.stat().st_size} != {expected_size}"
        )
    finally:
        # 下载验证完立即删除
        if target.exists():
            target.unlink()
        assert not target.exists(), f"验证完成后未能删除临时下载文件：{target}"
