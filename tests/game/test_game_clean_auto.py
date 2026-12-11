# SPDX-License-Identifier: AGPL-3.0-only
"""「启动前清除所有第三方注入」开关的回归测试（2026-10-04）。

用户原话：「在设置做个开关，一键还原终末地清除所有第三方注入，**默认开**，
开了之后**不管是不是管理器注入的，都要去掉（要备份）**」。

这里钉住四件事：
① 开关关掉时**一个文件都不动**；
② 开关打开时，**别人的**注入（没带我们标记、只是顶替了系统模块的第三方 proxy）
   与 **3DMigoto 残留**（`d3dx.ini` / `ShaderFixes\\`）都被移走；
③ 移走前**先备份**（`game_backup\\<stamp>\\files\\…` + `manifest.json`），
   而且 `restore()` 能把原来那份**原样放回**（备份语义闭环）；
④ 游戏正在运行时**跳过**（文件被占用，也不该动用户正在用的游戏）。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from endfieldmodcontroller import game_clean, reshade_integration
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
    # 原版基线落在"数据根"（= config.json 的父目录）；不设它会指向仓库根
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
    # 2026-12-06：这些用例钉的是「本地基线 / 内容标记」口径，与随包官方候选快照无关；
    # 不隔离的话，仓库里那份真实快照会让「大小与官方不符」的文件被判第三方（另一个用例集
    # tests/test_official_candidates.py 专门覆盖快照口径）。
    from endfieldmodcontroller import game_original
    monkeypatch.setattr(game_original, "read_candidate_snapshot", lambda: None)
    # 假 System32：放两份"系统原版"（大小与游戏目录里那份不同 ⇒ 判为第三方 proxy）
    sysroot = tmp_path / "windows"
    (sysroot / "System32").mkdir(parents=True)
    (sysroot / "System32" / "d3dcompiler_47.dll").write_bytes(b"MZ" + b"\x00" * 400_000)
    (sysroot / "System32" / "winhttp.dll").write_bytes(b"MZ" + b"\x00" * 300_000)
    monkeypatch.setenv("SystemRoot", str(sysroot))
    return config, game


def test_default_is_on():
    """零配置即用：这个开关默认必须是开的。"""
    assert AppConfig().clear_game_injections_on_launch is True


def test_switch_off_does_nothing(env):
    config, game = env
    proxy = game / "d3dcompiler_47.dll"
    proxy.write_bytes(b"MZ" + b"\x00" * 2048)
    config.clear_game_injections_on_launch = False

    result = game_clean.auto_clean_before_launch(config)

    assert result["skipped"] == "switch_off"
    assert proxy.is_file()
    assert not (Path(config.runtime_path) / "game_backup").exists()


def test_skips_while_game_running(env, monkeypatch):
    config, game = env
    proxy = game / "d3dcompiler_47.dll"
    proxy.write_bytes(b"MZ" + b"\x00" * 2048)
    monkeypatch.setattr(game_clean, "_game_running", lambda *a, **k: True)

    result = game_clean.auto_clean_before_launch(config)

    assert result["skipped"] == "game_running"
    assert proxy.is_file()


def test_foreign_proxy_is_moved_but_not_faked_as_original(env):
    """**别人的** proxy 也要被移走；但**没有可信基线时不许拿 System32 版冒充原版**。

    2026-12-02 改了语义：旧行为是「从 System32 复制一份放回去」，而故障机证明
    System32 版不是游戏原版（放回去游戏照样起不来）。现在宁缺勿假：移走 + 如实提示
    走官方校验，并且**不把这件事记成净化失败**（否则依赖清空会被卡住）。

    ⚠️ 2026-12-05：这里的"别人的 proxy"必须是**内容能自证**的那种（loader / OptiScaler
    标记）—— 没有标记、又恰好占着"游戏原版自带的位置"时，新规则下不再动它
    （见 test_bundled_system_module_survives_without_baseline）。
    """
    config, game = env
    proxy = game / "d3dcompiler_47.dll"
    original = b"[LOADER] started " + b"\x00" * 2048
    proxy.write_bytes(original)

    result = game_clean.auto_clean_before_launch(config)

    assert result["moved"], result
    assert "d3dcompiler_47.dll" in {item["relative"] for item in result["moved"]}
    assert result["ok"], result
    assert not proxy.exists(), "没有基线时不补任何文件（System32 版不是游戏原版）"
    # 2026-12-04 改：本地副本下线后，提示语指向「获取官方基线 → 还原游戏本体」；
    # 同时缺哪个模块必须**往上传**（启动链据此中止），不能只写在 message 里。
    assert "获取官方基线" in result["message"], result["message"]
    assert "d3dcompiler_47.dll" in (result.get("system_module_missing") or []), result
    backup = Path(result["backup_dir"])
    assert (backup / "manifest.json").is_file()
    assert (backup / "files" / "d3dcompiler_47.dll").is_file()
    assert (backup / "files" / "d3dcompiler_47.dll").read_bytes() == original


def test_bundled_system_module_survives_without_baseline(env):
    """没有可信基线时，**游戏原版自带的位置**不许被当第三方移走（2026-12-05 实测事故）。

    现场（runtime/game_backup/20261205-135405/manifest.json）：新装环境还没有官方基线，
    点一次一键启动，净化把 4,524,496 B 的游戏原版 `d3dcompiler_47.dll`（以及 CefView 那两份）
    判成「第三方 proxy（顶替了系统模块）」移走 —— 之后每次启动都「缺系统模块」，
    必须联网下 4.5 MB 才能补回。根因：`is_third_party_proxy()` 的第 ③ 条判据
    「与 System32 不同」对"游戏自带与 System32 本来就不一样"的文件是**假阳性**，
    而 `_matches_baseline()` 在没有基线时什么都比不了。

    新口径：这几个位置没有基线时只认内容标记（sbm / poser / OptiScaler 自证第三方）。
    """
    from endfieldmodcontroller import game_original

    config, game = env
    assert not game_original.read_manifest(config), "本用例前提：没有可信基线"
    vanilla = game / "d3dcompiler_47.dll"
    vanilla.write_bytes(b"MZ" + b"\x00" * 300_000)      # 与假 System32 那份（400,000 B）不同
    cef = game / "CefView"
    cef.mkdir()
    (cef / "vulkan-1.dll").write_bytes(b"MZ" + b"\x00" * 500)

    result = game_clean.auto_clean_before_launch(config)

    moved = {item["relative"] for item in result["moved"]}
    assert "d3dcompiler_47.dll" not in moved, result
    assert "CefView/vulkan-1.dll" not in moved, result
    assert vanilla.is_file(), "游戏原版必须留在原地"
    assert not (result.get("system_module_missing") or []), result


def test_root_vulkan_without_marker_is_still_moved(env, tmp_path):
    """但根目录 `vulkan-1.dll` 游戏本来就不自带（官方清单没有它）⇒ 没有标记也照旧移走。

    保守只针对「游戏原版就会自带」的那几处位置 —— 不能顺手把真正的顶替放过去。
    """
    config, game = env
    system32 = tmp_path / "windows" / "System32"
    (system32 / "vulkan-1.dll").write_bytes(b"MZ" + b"\x00" * 900_000)
    (game / "vulkan-1.dll").write_bytes(b"MZ" + b"\x00" * 1000)

    result = game_clean.auto_clean_before_launch(config)

    moved = {item["relative"] for item in result["moved"]}
    assert "vulkan-1.dll" in moved, result


def test_original_matching_baseline_is_not_treated_as_proxy(env):
    """★ 2026-12-04：与基线 sha256 一致的**就是游戏原版**，不许被判成第三方 proxy。

    实测现场：游戏自带 d3dcompiler_47.dll = 4,524,496 B，System32 那份是 4,669,440 B，
    `is_third_party_proxy()` 的「与 System32 不同」那一条会把原版误判成第三方 ⇒
    每次一键启动都"备份并移走 + 从基线还原"一遍（内容没变，但改 mtime、多出备份，
    日志还写"移走第三方注入"，把人带偏）。
    """
    from endfieldmodcontroller import game_original

    config, game = env
    (game / "d3dcompiler_47.dll").write_bytes(b"MZ" + b"\x00" * 300_000)
    assert game_original.capture(config, reason="manual")["ok"] is True

    findings = game_clean.audit(config)["findings"]
    proxies = [item for item in findings if item["category"] == "loader_proxy"]
    assert proxies == [], f"与基线一致的原版被当成 proxy 了: {proxies}"


def test_with_baseline_the_module_is_restored(env, monkeypatch):
    """有**可信基线**时才还原：净化移走 proxy 后，放回的是基线里那份原版。"""
    from endfieldmodcontroller import game_original

    config, game = env
    proxy = game / "d3dcompiler_47.dll"
    genuine = b"MZ" + b"\x00" * 300_000
    proxy.write_bytes(genuine)
    assert game_original.capture(config, reason="manual")["ok"] is True

    def _fake_download(cfg, relpath, *, timeout=120, log=None, expected_size=0):
        (game / relpath).write_bytes(genuine)
        return {"ok": True, "path": str(game / relpath), "message": "ok"}

    monkeypatch.setattr(game_original, "download_official_file", _fake_download)
    proxy.write_bytes(b"[LOADER] started" + b"\x00" * 2048)
    result = game_clean.auto_clean_before_launch(config)

    assert result["moved"], result
    assert proxy.is_file(), "有基线就该把原版放回去"
    assert proxy.read_bytes() == genuine
    # 同一个文件可能被判出多条 loader_proxy —— 只许还原一次（2026-12-04 实测见过重复）
    names = [item["name"] for item in result["restored_modules"]]
    assert names == sorted(set(names), key=names.index), f"还原记录重复了: {names}"


def test_our_own_loader_proxy_is_cleared_too(env):
    """「不管是不是管理器注入的」—— 我们自己铺的 loader proxy 同样要清掉。"""
    config, game = env
    proxy = game / "d3dcompiler_47.dll"
    proxy.write_bytes(b"[LOADER] started" + b"\x00" * 2048)

    result = game_clean.auto_clean_before_launch(config)

    categories = {item["category"] for item in result["moved"]}
    assert "loader_proxy" in categories, result


def test_injector_artifacts_are_cleared(env):
    """3DMigoto / 自造 loader 的残留（非 DLL）也算"第三方注入痕迹"，一并移走。"""
    config, game = env
    (game / "d3dx.ini").write_text("[Loader]\n", encoding="utf-8")
    (game / "ShaderFixes").mkdir()
    (game / "ShaderFixes" / "shader.txt").write_text("x", encoding="utf-8")

    result = game_clean.auto_clean_before_launch(config)

    moved = {item["relative"] for item in result["moved"]}
    assert "d3dx.ini" in moved and "ShaderFixes" in moved
    assert not (game / "d3dx.ini").exists()
    assert not (game / "ShaderFixes").exists()


def test_clean_game_dir_needs_no_action_when_already_clean(env):
    config, _game = env
    result = game_clean.auto_clean_before_launch(config)
    assert result["ok"] is True
    assert not result.get("moved")
    assert not (Path(config.runtime_path) / "game_backup").exists()


def test_restore_puts_the_originals_back(env):
    """备份语义闭环：清除之后 `restore()` 能把原来那份 proxy 与 ini 原样放回。"""
    config, game = env
    proxy = game / "d3dcompiler_47.dll"
    original = b"MZ" + b"\x00" * 2048
    proxy.write_bytes(original)
    (game / "d3dx.ini").write_text("[Loader]\n", encoding="utf-8")

    result = game_clean.auto_clean_before_launch(config)
    assert result["moved"]

    restored = game_clean.restore(config)

    assert restored["ok"], restored
    assert proxy.is_file() and proxy.read_bytes() == original
    assert (game / "d3dx.ini").is_file()


def test_audit_lists_no_duplicates_for_same_path(env):
    """同一路径不能被两个分类各收一条（否则净化会把同一份东西搬两次、报假错误）。"""
    config, game = env
    (game / "d3dx.ini").write_text("[Loader]\n", encoding="utf-8")
    report = game_clean.audit(config)
    relatives = [item["relative"] for item in report["findings"]]
    assert len(relatives) == len(set(relatives)), relatives
