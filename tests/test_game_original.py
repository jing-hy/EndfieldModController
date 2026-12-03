# SPDX-License-Identifier: AGPL-3.0-only
"""游戏原版基线（game_original，2026-12-02）的回归测试。

钉住六件事：
① 采集**拒绝**把 loader proxy 当原版；
② 锚点未变 -> preflight 返回 ok 且不重写基线；
③ 锚点变了（游戏更新过）-> 用当前文件刷新基线，旧基线进 _prev；
④ 当前文件是 proxy 时 **不刷新**（hijacked），基线保持原值；
⑤ 没有官方清单时逐文件状态是 official_unknown（不得据此判通过）；
⑥ 乳摇改走注入库时**不碰游戏目录**的系统模块。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from endfieldmodcontroller import config as config_mod
from endfieldmodcontroller import game_original, reshade_integration, secondary_motion
from endfieldmodcontroller.config import AppConfig

PROXY_MARKER = b"[LOADER] started" + b"\x00" * 300_000
BIG = b"MZ" + b"\x00" * 300_000


def _config(tmp_path: Path, game: Path) -> AppConfig:
    runtime = tmp_path / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    cfg = AppConfig(
        runtime_dir=str(runtime),
        library_dir=str(tmp_path / "library"),
        game_exe=str(game / "Endfield.exe"),
        dlss5_dir=str(runtime / "dlss5"),
        builtin_runtime_dir=str(runtime / "builtin"),
        dependency_manifest=str(tmp_path / "dependencies.json"),
    )
    # base_dir = config.json 的父目录：不设它就会指向仓库根（会把基线写进仓库）
    cfg._config_path = str(tmp_path / "config.json")
    return cfg


@pytest.fixture()
def env(tmp_path: Path, monkeypatch):
    game = tmp_path / "game"
    game.mkdir()
    (game / "Endfield.exe").write_bytes(b"MZ")
    cfg = _config(tmp_path, game)
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)
    # 锚点文件：capture 会记下它们的 md5
    (game / "game_files").write_bytes(b"anchor-1")
    (game / "verify_files").write_bytes(b"anchor-2")
    (game / "d3dcompiler_47.dll").write_bytes(BIG)
    (game / "vulkan-1.dll").write_bytes(BIG[:-1] + b"1")
    return cfg, game


def test_capture_refuses_proxy(env):
    cfg, game = env
    (game / "d3dcompiler_47.dll").write_bytes(PROXY_MARKER)
    result = game_original.capture(cfg, reason="manual")
    assert result["ok"] is False
    assert result["state"] == "proxy_present"
    assert not game_original.manifest_path(cfg).is_file()


def test_preflight_captures_first_run(env):
    cfg, game = env
    result = game_original.preflight(cfg)
    assert result["state"] == "captured"
    manifest = game_original.read_manifest(cfg)
    assert manifest and len(manifest["files"]) == 2
    assert manifest["reason"] == "first_run"


def test_preflight_ok_when_anchors_unchanged(env):
    cfg, game = env
    game_original.capture(cfg, reason="manual")
    result = game_original.preflight(cfg)
    assert result["state"] == "ok"


def test_preflight_refreshes_on_game_update(env):
    cfg, game = env
    game_original.capture(cfg, reason="manual")
    old = game_original.read_manifest(cfg)
    old_sha = old["files"][0]["sha256"]
    # 游戏更新：锚点变了 + 游戏自带的那份 dll 换了内容
    (game / "game_files").write_bytes(b"anchor-1-updated")
    (game / "d3dcompiler_47.dll").write_bytes(BIG + b"new")
    result = game_original.preflight(cfg)
    assert result["state"] == "refreshed"
    new = game_original.read_manifest(cfg)
    assert new["files"][0]["sha256"] != old_sha
    assert (game_original.base_dir(cfg) / "_prev").is_dir()


def test_preflight_hijacked_does_not_refresh(env):
    cfg, game = env
    game_original.capture(cfg, reason="manual")
    before = game_original.read_manifest(cfg)
    (game / "game_files").write_bytes(b"anchor-1-updated")
    (game / "d3dcompiler_47.dll").write_bytes(PROXY_MARKER)
    result = game_original.preflight(cfg)
    assert result["state"] == "hijacked"
    after = game_original.read_manifest(cfg)
    assert after["files"] == before["files"]


def test_official_unknown_is_not_a_pass(env):
    cfg, game = env
    game_original.capture(cfg, reason="manual")
    state = game_original.status(cfg)
    assert all(item["official"]["status"] == "official_unknown"
               for item in state["files"])


def test_import_official_and_compare(env, tmp_path):
    cfg, game = env
    game_original.capture(cfg, reason="manual")
    manifest = game_original.read_manifest(cfg)
    good = next(item for item in manifest["files"]
                if item["relative"] == "d3dcompiler_47.dll")
    payload = {
        "source": "captured-latest-games",
        "files": [
            {"path": "d3dcompiler_47.dll", "sha256": good["sha256"],
             "size": good["size"]},
            {"path": "vulkan-1.dll", "sha256": "0" * 64, "size": 1},
        ],
    }
    import json

    source = tmp_path / "official.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    assert game_original.import_official(cfg, source)["ok"] is True
    state = game_original.status(cfg)
    by_name = {item["relative"]: item for item in state["files"]}
    assert by_name["d3dcompiler_47.dll"]["official"]["status"] == "ok"
    assert by_name["vulkan-1.dll"]["official"]["status"] == "mismatch"


def test_restore_module_requires_baseline(env):
    cfg, game = env
    (game / "d3dcompiler_47.dll").unlink()
    result = game_original.restore_module(cfg, "d3dcompiler_47.dll")
    assert result["ok"] is False
    assert not (game / "d3dcompiler_47.dll").exists()


def test_restore_module_from_baseline(env):
    """还原写回之后，清单里这条的 **mtime 也要跟着同步**（2026-12-04 用户指出）。

    内容没变（sha256 已核），但 EMC 写回会换掉文件时间；清单停在采集那一刻就会让
    "与游戏目录一致"这句话与磁盘对不上。
    """
    from endfieldmodcontroller import fsutil

    cfg, game = env
    original = (game / "d3dcompiler_47.dll").read_bytes()
    game_original.capture(cfg, reason="manual")
    # 把清单里这条的 mtime 手动改成 1970：这样"同步了"和"没同步"结果可区分
    # （同一秒内 capture 与 restore 的 mtime 会相等，测不出差异）。
    before = game_original.read_manifest(cfg)
    recorded = next(f for f in before["files"] if f["relative"] == "d3dcompiler_47.dll")
    recorded["mtime"] = 1
    fsutil.write_json(game_original.manifest_path(cfg), before)

    (game / "d3dcompiler_47.dll").write_bytes(b"broken")
    result = game_original.restore_module(cfg, "d3dcompiler_47.dll")

    assert result["ok"] is True
    assert (game / "d3dcompiler_47.dll").read_bytes() == original
    actual_mtime = int((game / "d3dcompiler_47.dll").stat().st_mtime)
    after = game_original.read_manifest(cfg)
    entry = next(f for f in after["files"] if f["relative"] == "d3dcompiler_47.dll")
    assert entry["sha256"] == recorded["sha256"], "内容指纹不许变"
    assert entry["mtime"] == actual_mtime, "清单 mtime 必须同步成写回后的真实值"
    assert entry.get("restored_at"), "要留下一次还原的时间"


def test_secondary_motion_switches_to_extra_library(tmp_path: Path, monkeypatch):
    game = tmp_path / "game"
    game.mkdir()
    (game / "Endfield.exe").write_bytes(b"MZ")
    (game / "d3dcompiler_47.dll").write_bytes(BIG)
    (game / "vulkan-1.dll").write_bytes(BIG)
    cfg = _config(tmp_path, game)
    cfg.secondary_motion_dll = "sbm/sbm.dll"
    assets = tmp_path / "assets" / "secondary_motion" / "plugin"
    assets.mkdir(parents=True)
    (assets / "sbm.dll").write_bytes(b"SBM" + b"\x00" * 100)
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)
    result = secondary_motion.ensure_injection(cfg)
    assert result.get("ok") is True
    # 游戏目录里的系统模块一个都没动，也没有生成 .bak
    assert (game / "d3dcompiler_47.dll").read_bytes() == BIG
    assert not (game / "d3dcompiler_47.dll.bak").exists()
    assert (tmp_path / "sbm" / "sbm.dll").is_file()
    assert secondary_motion.status(cfg)["mode"] == "extra_library"


def test_policy_migration_fills_dll_once(tmp_path: Path, monkeypatch):
    cfg = _config(tmp_path, tmp_path)
    assets = tmp_path / "assets" / "secondary_motion" / "plugin"
    assets.mkdir(parents=True)
    (assets / "sbm.dll").write_bytes(b"SBM")
    assert config_mod._apply_secondary_motion_policy(cfg) is True
    assert cfg.secondary_motion_dll == "sbm/sbm.dll"
    assert cfg.secondary_motion_dll_policy_applied is True
    # 幂等：第二次调用不再改任何东西
    assert config_mod._apply_secondary_motion_policy(cfg) is False


def test_policy_migration_keeps_user_value(tmp_path: Path):
    cfg = _config(tmp_path, tmp_path)
    cfg.secondary_motion_dll = "D:/mine/sbm.dll"
    assert config_mod._apply_secondary_motion_policy(cfg) is True
    assert cfg.secondary_motion_dll == "D:/mine/sbm.dll"
