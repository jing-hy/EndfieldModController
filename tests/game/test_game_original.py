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


# ---- 2026-12-04 改：`preflight` 不再采集/刷新本地副本，只做**只读的官方锚点比对** ----
# 用户拍板「不必从游戏里面搬了，直接去掉备份文件夹」；官方 CDN 成为唯一真源。
import json  # noqa: E402  （本段新用例要用）


def _write_official(cfg, game, *, version: str = "1.7.2", md5: str | None = None) -> str:
    """造一份 official.json（game_files_md5 默认取本地当前值）。"""
    local = md5 or game_original.anchors(game)["game_files"]["md5"]
    path = game_original.official_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema": 1, "source": "official_api", "version": version,
        "game_files_md5": local,
        "anchors": {"game_files_md5": local, "version": version},
        "files": [],
    }), encoding="utf-8")
    return local


def test_preflight_without_official_is_unknown_and_writes_nothing(env):
    """没有官方基线时如实报 official_unknown，且**一个字节都不写**（启动链禁静默联网/落盘）。"""
    cfg, game = env
    result = game_original.preflight(cfg)
    assert result["state"] == "official_unknown"
    assert not game_original.manifest_path(cfg).is_file()
    assert not game_original.files_dir(cfg).is_dir()


def test_preflight_ok_when_anchor_matches_official(env):
    cfg, game = env
    _write_official(cfg, game)
    result = game_original.preflight(cfg)
    assert result["state"] == "ok"
    assert result["official_version"] == "1.7.2"


def test_preflight_reports_mismatch_after_game_update(env):
    """游戏更新过（锚点变了）⇒ anchor_mismatch，且**不刷新任何东西**。"""
    cfg, game = env
    _write_official(cfg, game)
    (game / "game_files").write_bytes(b"anchor-1-updated")
    result = game_original.preflight(cfg)
    assert result["state"] == "anchor_mismatch"
    assert not game_original.manifest_path(cfg).is_file()


def test_preflight_ignores_proxy_files(env):
    """proxy 不再让 preflight 进 hijacked 分支 —— 它只回答"版本锚点对不对"。"""
    cfg, game = env
    _write_official(cfg, game)
    (game / "d3dcompiler_47.dll").write_bytes(PROXY_MARKER)
    result = game_original.preflight(cfg)
    assert result["state"] == "ok"


def test_status_reports_official_fields(env):
    cfg, game = env
    _write_official(cfg, game)
    state = game_original.status(cfg)
    assert state["has_official"] is True
    assert state["official_version"] == "1.7.2"
    assert state["anchors_match"] is True
    # 逐文件比对已经搬到 plan_repair（要联网/HEAD），status 不再返回 files
    assert state["files"] == []


def test_capture_keeps_no_local_file_copy(env):
    """2026-12-11（用户要求）：本地不再保存任何官方文件副本，只记指纹。"""
    cfg, game = env
    assert game_original.capture(cfg, reason="manual")["ok"] is True
    assert not game_original.files_dir(cfg).is_dir(), "不许再留本地官方副本"
    assert game_original.status(cfg)["legacy_backup"] is False


def test_import_official_reads_anchors_back(env, tmp_path):
    cfg, game = env
    payload = {"source": "captured-latest-games", "game_files_md5": "ab" * 16,
               "files": [{"path": "d3dcompiler_47.dll", "md5": "ab" * 16}]}
    source = tmp_path / "official-in.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    assert game_original.import_official(cfg, source)["ok"] is True
    official = game_original.read_official(cfg)
    assert official["anchors"]["game_files_md5"] == "ab" * 16


def test_restore_module_requires_baseline(env):
    cfg, game = env
    (game / "d3dcompiler_47.dll").unlink()
    result = game_original.restore_module(cfg, "d3dcompiler_47.dll")
    assert result["ok"] is False
    assert not (game / "d3dcompiler_47.dll").exists()


def test_restore_module_from_baseline(env, monkeypatch):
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

    def _fake_download(config, relpath, *, timeout=120, log=None, expected_size=0):
        (game / relpath).write_bytes(original)
        return {"ok": True, "path": str(game / relpath), "message": "ok"}

    monkeypatch.setattr(game_original, "download_official_file", _fake_download)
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
    # ★ 2026-12-06：sbm.dll 必须铺在 <游戏目录>/plugin/（上游 runtime_paths.h 按自身
    #   路径上溯两级找数据根；铺到游戏目录之外插件会读错数据目录）。
    assert (game / "plugin" / "sbm.dll").is_file()
    assert secondary_motion.status(cfg)["mode"] == "extra_library"


def test_policy_migration_retires_dll_setting_once(tmp_path: Path, monkeypatch):
    """★ 2026-12-12（卡 #37）：`secondary_motion_dll` **退役** —— 一次性清空并打标记。

    乳摇只剩「控制器直接注入」一条路，部署落点固定是 `<游戏目录>/plugin/sbm.dll`，
    不再需要"往哪放"的开关（旧值是 `sbm/sbm.dll` 还是别的都不再有意义）。
    """
    cfg = _config(tmp_path, tmp_path)
    assets = tmp_path / "assets" / "secondary_motion" / "plugin"
    assets.mkdir(parents=True)
    (assets / "sbm.dll").write_bytes(b"SBM")
    assert config_mod._apply_secondary_motion_policy(cfg) is True
    assert cfg.secondary_motion_dll == ""
    assert cfg.secondary_motion_dll_policy_applied is True
    # 幂等：第二次调用不再改任何东西
    assert config_mod._apply_secondary_motion_policy(cfg) is False


def test_policy_migration_clears_user_value_too(tmp_path: Path):
    """退役字段**连用户填过的值也一起清空**：新形态下它不再影响任何行为。"""
    cfg = _config(tmp_path, tmp_path)
    cfg.secondary_motion_dll = "D:/mine/sbm.dll"
    assert config_mod._apply_secondary_motion_policy(cfg) is True
    assert cfg.secondary_motion_dll == ""
    assert cfg.secondary_motion_dll_policy_applied is True


def test_restore_module_restores_to_subdirectory(env, monkeypatch):
    """★ 2026-12-06：按**完整相对路径**还原 —— 子目录里的模块要放回子目录。

    现场：净化移走 CefView/vulkan-1.dll 后，还原只传文件名，基线里找不到（基线只记
    根目录那两条）⇒ 记成「缺系统模块」→ 启动链中止 → 前端从官方 CDN 补回 → 又移走，
    一键启动死循环。位置错时还会把子目录的原版放到游戏根目录、顶掉别的文件。
    """
    import hashlib

    from endfieldmodcontroller import fsutil

    cfg, game = env
    root_vulkan = (game / "vulkan-1.dll").read_bytes()
    original = b"CEF-ORIGINAL" + b"\x00" * 64
    cef = game / "CefView"
    cef.mkdir()
    (cef / "vulkan-1.dll").write_bytes(original)
    digest = hashlib.sha256(original).hexdigest()
    def _fake_download(config, relpath, *, timeout=120, log=None, expected_size=0):
        path = game / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(original)
        return {"ok": True, "path": str(path), "message": "ok"}

    monkeypatch.setattr(game_original, "download_official_file", _fake_download)
    fsutil.write_json(game_original.manifest_path(cfg), {
        "schema": 1,
        "files": [{"relative": "CefView/vulkan-1.dll", "size": len(original),
                   "sha256": digest, "mtime": 0, "source": "game_dir"}],
    })
    (cef / "vulkan-1.dll").unlink()

    result = game_original.restore_module(cfg, "CefView/vulkan-1.dll")

    assert result["ok"] is True, result
    assert (cef / "vulkan-1.dll").read_bytes() == original
    assert (game / "vulkan-1.dll").read_bytes() == root_vulkan, "不许把子目录的模块放到游戏根目录"

