# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇「数据根」回归测试（2026-12-06 现场 + 上游源码核对）。

## 症状

乳摇没生效；`plugin/sbm_log.txt`：

    [CFG] runtime/config.json missing/unreadable: D:/zmdmod/modtest/SecondaryMotion/runtime/config.json
    [PLUGIN] FAIL: initial config invalid -> DISABLED_SAFE

## 根因（上游源码 src/runtime/runtime_paths.h）

`RuntimePathsInit()` 从 **sbm.dll 自身路径上溯两级**得到 `<game root>`，数据根固定是
`<game root>/SecondaryMotion`；注释原文：`<game root>/plugin/sbm.dll -> <game root>/SecondaryMotion/`。
所以 sbm.dll 必须铺在 `<游戏目录>/plugin/` 下 —— 铺到游戏目录之外时：

* 插件去读外部目录的 `SecondaryMotion`（读不到 → DISABLED_SAFE）；
* 乳摇管理器 `settings.json` 仍指向游戏目录那份；
* 管理器 `proxy_sync` 还会按「数据根父目录 = 游戏根」往错误位置写 proxy。

## 钉住

① 注入库模式下 `sbm.dll` 铺到 `<游戏目录>/plugin/sbm.dll`（旧配置值自动迁移）；
② 插件数据写在游戏目录 `SecondaryMotion/`（与管理器同源）；
③ 注入库模式**不铺** d3dcompiler_47 / vulkan-1 proxy（乳摇仍由 XXMI 注入）。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from endfieldmodcontroller import reshade_integration, secondary_motion
from endfieldmodcontroller.config import AppConfig


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(secondary_motion, "_assets_root",
                        lambda config=None: tmp_path / "assets")
    yield


def _env(tmp_path: Path):
    assets = tmp_path / "assets" / "secondary_motion"
    (assets / "plugin").mkdir(parents=True, exist_ok=True)
    (assets / "data").mkdir(parents=True, exist_ok=True)
    (assets / "presets").mkdir(parents=True, exist_ok=True)
    (assets / "plugin" / secondary_motion.PLUGIN_NAME).write_bytes(b"SBMPLUGIN")
    (assets / "data" / "characters.default.json").write_text("{\"chars\":1}", encoding="utf-8")
    (assets / "presets" / "Default.json").write_text("{\"preset\":\"Default\"}", encoding="utf-8")
    game = tmp_path / "game"
    game.mkdir()
    (game / "Endfield.exe").write_bytes(b"MZ")
    cfg = AppConfig(
        runtime_dir=str(tmp_path / "runtime"),
        data_root=str(tmp_path),
        game_exe=str(game / "Endfield.exe"),
        secondary_motion_dll="sbm/sbm.dll",
    )
    # base_dir = config.json 的父目录：不设就指向仓库根
    cfg._config_path = str(tmp_path / "config.json")
    return cfg, game


def test_old_external_path_is_migrated_into_game_plugin(tmp_path, monkeypatch):
    """旧配置值（`<数据根>/sbm/sbm.dll`）必须迁回 `<游戏目录>/plugin/sbm.dll`。"""
    cfg, game = _env(tmp_path)
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)

    target = secondary_motion._extra_library_target(cfg)

    assert target == game / "plugin" / secondary_motion.PLUGIN_NAME, target
    # 数据根随之回到游戏目录（上游按 DLL 上溯两级推导）
    assert secondary_motion._plugin_data_root(cfg, game) == game


def test_dll_is_deployed_into_game_plugin(tmp_path, monkeypatch):
    cfg, game = _env(tmp_path)
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)

    secondary_motion.ensure_injection(cfg, log=lambda _m: None)

    assert (game / "plugin" / secondary_motion.PLUGIN_NAME).read_bytes() == b"SBMPLUGIN"


def test_plugin_data_goes_to_game_secondary_motion(tmp_path, monkeypatch):
    """插件读的那份数据必须在**游戏目录** `SecondaryMotion/`（与管理器同源）。"""
    cfg, game = _env(tmp_path)
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)

    secondary_motion.ensure_injection(cfg, log=lambda _m: None)

    data_root = game / "SecondaryMotion"
    assert (data_root / "runtime" / "config.json").is_file(), "插件读取的配置没被写出来"
    payload = json.loads((data_root / "runtime" / "config.json").read_text(encoding="utf-8"))
    assert payload.get("enabled") is True, payload
    assert (data_root / "data" / "characters.default.json").is_file()
    assert (data_root / "presets" / "Default.json").is_file()
    # 乳摇管理器的 settings.json 也指向同一份数据目录（其下必须有 data/，否则管理器弹选目录）
    tool = secondary_motion._tool_dir(cfg)
    if tool is not None:
        settings_path = tool / "settings.json"
        if settings_path.is_file():
            recorded = json.loads(settings_path.read_text(encoding="utf-8"))["game_data_dir"]
            assert Path(recorded) == data_root


def test_injection_mode_does_not_touch_system_proxies(tmp_path, monkeypatch):
    """注入库模式**不铺** d3dcompiler_47 / vulkan-1 proxy（乳摇只由 XXMI 注入 sbm.dll）。"""
    cfg, game = _env(tmp_path)
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)

    secondary_motion.ensure_injection(cfg, log=lambda _m: None)

    for name in secondary_motion.PROXY_NAMES:
        assert not (game / name).exists(), f"注入库模式不该铺 {name}"


def test_proxy_mode_keeps_game_dir_data_root(tmp_path, monkeypatch):
    """proxy 模式（`secondary_motion_dll` 留空）数据根仍是游戏目录 —— 不能把老路子改坏。"""
    cfg, game = _env(tmp_path)
    cfg.secondary_motion_dll = ""
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)

    assert secondary_motion._extra_library_target(cfg) is None
    assert secondary_motion._plugin_data_root(cfg, game) == game


def test_launch_manager_repairs_missing_data_first(tmp_path, monkeypatch):
    """点「启动插件界面」前先把 data 补齐 —— 否则管理器弹「选择游戏目录」。

    上游 `Manager/App.xaml.cs`：`settings.GameDataDir` 下必须有 `data/` 子目录，
    否则走首次运行流程弹 `Select the game folder`。净化会搬走游戏目录的
    `SecondaryMotion/`，所以打开管理器之前必须补回来。
    """
    cfg, game = _env(tmp_path)
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)
    tool = tmp_path / "tool"
    (tool / "SecondaryMotion").mkdir(parents=True)
    (tool / "SecondaryMotion" / "SecondaryMotion.Manager.exe").write_bytes(b"MZ")
    cfg.secondary_motion_dir = str(tool)
    launched: list[list[str]] = []

    class _P:
        pid = 1

    def fake_popen(args, **kwargs):
        launched.append(list(args))
        return _P()

    monkeypatch.setattr(secondary_motion.subprocess, "Popen", fake_popen)

    result = secondary_motion.launch_manager(cfg)

    assert result["ok"] is True, result
    assert launched, "管理器没有被启动"
    assert (game / "SecondaryMotion" / "data" / "characters.default.json").is_file(), (
        "打开管理器前必须补齐 data/，否则管理器会弹选择目录")

