# SPDX-License-Identifier: AGPL-3.0-only
"""官方候选文件清单快照（official_candidates.json，2026-12-06）的回归测试。

现场：2026-12-06 一键启动卡死，日志每轮都是
  「备份并移走 CefView/d3dcompiler_47.dll、CefView/vulkan-1.dll → 官方核查要补 2 个 →
   从官方 CDN 补回 → 再启动 → 再移走」。
根因：净化只按「与 System32 不同」判第三方，本地基线里又没有 CefView 条目；
而这两个文件**就是官方原版**（官方 CDN 大小 4,916,728 / 972,776 B）。

钉住三件事：
① 随包快照说「官方有、大小一致」⇒ 不判第三方（不再移走）；
② 快照说「官方没有」⇒ 本地有就是第三方（根目录 vulkan-1.dll 属于这种），
   而且移走它**不算缺系统模块**（否则启动链中止、前端又去补，死循环）；
③ 快照说「官方有、大小不符」⇒ 被顶替，照旧移走。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from endfieldmodcontroller import game_clean, game_original, reshade_integration
from endfieldmodcontroller.config import AppConfig


def _config(tmp_path: Path, game: Path) -> AppConfig:
    runtime = tmp_path / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    cfg = AppConfig(reshade_disabled=False,
        runtime_dir=str(runtime),
        library_dir=str(tmp_path / "library"),
        game_exe=str(game / "Endfield.exe"),
        dlss5_dir=str(runtime / "dlss5"),
        builtin_runtime_dir=str(runtime / "builtin"),
        dependency_manifest=str(tmp_path / "dependencies.json"),
    )
    cfg._config_path = str(tmp_path / "config.json")
    return cfg


@pytest.fixture()
def env(tmp_path: Path, monkeypatch):
    game = tmp_path / "game"
    game.mkdir()
    (game / "Endfield.exe").write_bytes(b"MZ")
    config = _config(tmp_path, game)
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)
    monkeypatch.setattr(game_clean, "_game_running", lambda *a, **k: False)
    # 假 System32：同名文件大小与游戏目录里的都不同 ⇒ 命中「与 System32 不同」判据
    sysroot = tmp_path / "windows"
    (sysroot / "System32").mkdir(parents=True)
    (sysroot / "System32" / "d3dcompiler_47.dll").write_bytes(b"MZ" + b"\x00" * 400_000)
    (sysroot / "System32" / "vulkan-1.dll").write_bytes(b"MZ" + b"\x00" * 900_000)
    monkeypatch.setenv("SystemRoot", str(sysroot))
    return config, game, tmp_path


def _use_snapshot(monkeypatch, tmp_path: Path, files: list[dict]) -> None:
    """把随包快照换成测试用的一份（净化读的就是它）。"""
    payload = {"schema": 1, "files": files}
    monkeypatch.setattr(game_original, "read_candidate_snapshot", lambda: json.loads(json.dumps(payload)))


def test_cefview_official_files_with_matching_size_are_kept(env, monkeypatch):
    """快照说官方有、且本地大小一致 ⇒ 官方原版，同一轮里不许再判第三方移走。

    ⚠️ 前提必须是**已经有可信基线**：现场死循环正是「根目录 d3dcompiler_47.dll 有基线」
    时触发的 —— 旧代码见基线存在，就不再对游戏自带位置保守，CefView 两份官方原版被逐轮
    移走。没有基线时旧代码也会保守保留，那样测不出这次修复。
    """
    from endfieldmodcontroller import game_original

    config, game, tmp_path = env
    # 根目录两个受管模块（>200 KB，否则 capture 会按"太小 = proxy"拒绝采基线）
    (game / "d3dcompiler_47.dll").write_bytes(b"MZ" + b"\x00" * 300_000)
    (game / "vulkan-1.dll").write_bytes(b"MZ" + b"\x00" * 300_001)
    assert game_original.capture(config, reason="manual")["ok"] is True
    cef = game / "CefView"
    cef.mkdir()
    (cef / "d3dcompiler_47.dll").write_bytes(b"MZ" + b"\x00" * 500)
    (cef / "vulkan-1.dll").write_bytes(b"MZ" + b"\x00" * 300)
    _use_snapshot(monkeypatch, tmp_path, [
        {"relative": "CefView/d3dcompiler_47.dll", "exists": True, "size": 502},
        {"relative": "CefView/vulkan-1.dll", "exists": True, "size": 302},
    ])

    findings = game_clean.audit(config)["findings"]
    proxies = [item["relative"] for item in findings if item["category"] == "loader_proxy"]
    assert proxies == [], f"官方原版被当成第三方了: {proxies}"


def test_official_absent_root_vulkan_is_moved_without_missing_module(env, monkeypatch):
    """官方清单里**没有**根目录 vulkan-1.dll ⇒ 本地有就是第三方；
    但它不是游戏原版模块，移走后**不许**报「缺系统模块」（那会中止启动并触发补文件循环）。"""
    config, game, tmp_path = env
    (game / "vulkan-1.dll").write_bytes(b"MZ" + b"\x00" * 1000)
    _use_snapshot(monkeypatch, tmp_path, [
        {"relative": "vulkan-1.dll", "exists": False, "size": 0},
    ])

    result = game_clean.backup_and_clean(config, preserve_enabled_plugins=False, restore_modules=True)

    moved = {item["relative"] for item in result["moved"]}
    assert "vulkan-1.dll" in moved, result
    assert not (result.get("system_module_missing") or []), result
    assert not (game / "vulkan-1.dll").exists()


def test_official_size_mismatch_is_still_moved(env, monkeypatch):
    """快照说官方有、但本地大小不符 ⇒ 真被顶替了，照旧移走。"""
    config, game, tmp_path = env
    cef = game / "CefView"
    cef.mkdir()
    (cef / "d3dcompiler_47.dll").write_bytes(b"MZ" + b"\x00" * 600)
    _use_snapshot(monkeypatch, tmp_path, [
        {"relative": "CefView/d3dcompiler_47.dll", "exists": True, "size": 500},
    ])

    findings = game_clean.audit(config)["findings"]
    proxies = [item["relative"] for item in findings if item["category"] == "loader_proxy"]
    assert "CefView/d3dcompiler_47.dll" in proxies, findings

def test_removed_subdir_module_is_restored_back_to_subdir(env, monkeypatch):
    """移走 CefView 里的文件后，还原要放回**子目录**（不是游戏根目录），且不报缺模块。

    现场：旧代码只传文件名，基线里没有同名根条目 ⇒ 记成缺系统模块 → 启动中止 →
    前端补回 → 再移走。位置错还会把子目录的原版顶到游戏根目录去。
    """
    import hashlib

    from endfieldmodcontroller import fsutil

    config, game, tmp_path = env
    original = b"MZ" + b"\x00" * 500
    tampered = b"MZ" + b"\x99" * 600
    cef = game / "CefView"
    cef.mkdir()
    (cef / "d3dcompiler_47.dll").write_bytes(tampered)
    digest = hashlib.sha256(original).hexdigest()
    def _fake_download(cfg, relpath, *, timeout=120, log=None, expected_size=0):
        path = game / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(original)
        return {"ok": True, "path": str(path), "message": "ok"}

    monkeypatch.setattr(game_original, "download_official_file", _fake_download)
    fsutil.write_json(game_original.manifest_path(config), {
        "schema": 1,
        "files": [{"relative": "CefView/d3dcompiler_47.dll", "size": len(original),
                   "sha256": digest, "mtime": 0, "source": "game_dir"}],
    })
    _use_snapshot(monkeypatch, tmp_path, [
        {"relative": "CefView/d3dcompiler_47.dll", "exists": True, "size": 999_999},
    ])

    result = game_clean.backup_and_clean(config, preserve_enabled_plugins=False, restore_modules=True)

    moved = {item["relative"] for item in result["moved"]}
    assert "CefView/d3dcompiler_47.dll" in moved, result
    restored = {item["name"] for item in result["restored_modules"]}
    assert "CefView/d3dcompiler_47.dll" in restored, result
    assert (cef / "d3dcompiler_47.dll").read_bytes() == original
    assert not (game / "d3dcompiler_47.dll").exists(), "不许放到游戏根目录"
    assert not (result.get("system_module_missing") or []), result

