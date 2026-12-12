# SPDX-License-Identifier: AGPL-3.0-only
"""官方文件**不在本地留副本**（用户 2026-12-12 口径）。

原话：「官方基线备份现在是应该完全不在本地备份，需要还原的时候直接走网络拉取」。
两处历史残留要一直守住：

1. `<数据根>/game_original/files/`（+ `manifest.json`）—— 2026-12-04 之前基线域会把游戏目录里的
   受管系统模块复制一份存这里做离线还原；副本已下线，但老机器上的目录还在，自检要顺手清掉；
2. 替换游戏目录的 `nvngx_dlss.dll` 时把原版锁存成 `*.game_original` —— 现在一律不留，回滚走
   官方基线联网取回（`usecases/baseline/repair.py`）。
"""
from __future__ import annotations

from pathlib import Path

from endfieldmodcontroller import game_original
from endfieldmodcontroller.adapters.selfcheck_ports import build_ports
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.usecases.baseline import paths as baseline_paths
from endfieldmodcontroller.usecases.selfcheck import game_dir as uc_game_dir
from endfieldmodcontroller.usecases.selfcheck import runtime_libs as uc_runtime
from endfieldmodcontroller.usecases.selfcheck.report import Report


def _config(tmp_path: Path, game: Path, **extra) -> AppConfig:
    (game / "Endfield.exe").write_bytes(b"")
    kwargs = dict(
        library_dir=str(tmp_path / "library"),
        runtime_dir=str(tmp_path / "runtime"),
        staging_mods_dir=str(tmp_path / "runtime" / "EFMI" / "Mods"),
        game_exe=str(game / "Endfield.exe"),
    )
    kwargs.update(extra)
    return AppConfig(**kwargs)


def _seed_residue(config: AppConfig) -> tuple[Path, Path]:
    files_dir = baseline_paths.files_dir(config)
    files_dir.mkdir(parents=True, exist_ok=True)
    (files_dir / "d3dcompiler_47.dll").write_bytes(b"x" * 16)
    manifest = baseline_paths.manifest_path(config)
    manifest.write_text("{}", encoding="utf-8")
    return files_dir, manifest


def test_purge_legacy_backup_removes_local_copies(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    config = _config(tmp_path, game)
    files_dir, manifest = _seed_residue(config)
    result = game_original.purge_legacy_backup(config)
    assert result["ok"] is True, result
    assert not files_dir.exists()
    assert not manifest.exists()


def test_selfcheck_clears_residue_and_says_so(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    config = _config(tmp_path, game)
    files_dir, _manifest = _seed_residue(config)
    report = Report()
    uc_game_dir.check_official_backup_residue(build_ports(), config, report)
    checks = {item["key"]: item for item in report.checks}
    assert checks["game_backup_residue"]["fixed"] is True, report.checks
    assert not files_dir.exists()


def test_selfcheck_is_silent_when_there_is_no_residue(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    config = _config(tmp_path, game)
    report = Report()
    uc_game_dir.check_official_backup_residue(build_ports(), config, report)
    assert report.checks == []


def test_replacing_game_dlss_lib_stashes_no_local_copy(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    dlss5 = tmp_path / "dlss5"
    dlss5.mkdir()
    (dlss5 / "nvngx_dlss.dll").write_bytes(b"n" * 200)
    (game / "nvngx_dlss.dll").write_bytes(b"o" * 100)
    config = _config(tmp_path, game, dlss5_dir=str(dlss5), deploy_new_nvngx=True)
    report = Report()
    uc_runtime.check_game_libs(build_ports(), config, report)
    assert (game / "nvngx_dlss.dll").read_bytes() == b"n" * 200
    assert not (game / "nvngx_dlss.dll.game_original").exists(), "不许在本地锁存官方原版"