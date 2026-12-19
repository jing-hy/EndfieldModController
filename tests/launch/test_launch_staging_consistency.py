# SPDX-License-Identifier: AGPL-3.0-only
"""升级场景：旧配置本来就是"开内置 + 中转钉在外部 EFMI"，**每次启动都要能纠正**。

用户口径（2026-12-13）：「每次启动也要检查是否有内外混用，避免之前用户直接升级无效」。

为什么单测启动链而不是只测 `align_staging`：`usecases/config/staging.py` 的对齐逻辑
已经有用例（`tests/config/test_staging_follows_effective_efmi.py`），这里钉的是
**启动链路真的会调它、而且调在 stage 之前** —— 否则"加载时纠正过一次"之后就再没人管，
用户升级后第一次启动照样把 Mod 铺到游戏读不到的地方。
"""
from __future__ import annotations

import json
from pathlib import Path

from endfieldmodcontroller import launcher
from endfieldmodcontroller.config import AppConfig


def _seed_builtin(root: Path) -> Path:
    launcher_exe = root / "runtime" / "builtin" / "XXMI" / "Resources" / "Bin" / "XXMI Launcher.exe"
    launcher_exe.parent.mkdir(parents=True, exist_ok=True)
    launcher_exe.write_bytes(b"exe")
    efmi = root / "runtime" / "builtin" / "XXMI" / "EFMI"
    (efmi / "Mods").mkdir(parents=True, exist_ok=True)
    (efmi / "d3d11.dll").write_bytes(b"dll")
    return efmi


def _seed_external(root: Path) -> Path:
    launcher_exe = root / "external" / "XXMI" / "Resources" / "Bin" / "XXMI Launcher.exe"
    launcher_exe.parent.mkdir(parents=True, exist_ok=True)
    launcher_exe.write_bytes(b"exe")
    efmi = root / "D-EFMI"
    (efmi / "Mods").mkdir(parents=True, exist_ok=True)
    (efmi / "d3dx.ini").write_text("[Loader]", encoding="utf-8")
    (efmi / "d3d11.dll").write_bytes(b"dll")
    (root / "external" / "XXMI" / "XXMI Launcher Config.json").write_text(
        json.dumps({"Launcher": {"active_importer": "EFMI"},
                    "Importers": {"EFMI": {"Importer": {
                        "importer_folder": str(efmi).replace("\\", "/"),
                        "game_folder": "", "extra_libraries": ""}}}}),
        encoding="utf-8")
    return efmi


def _stale_config(root: Path) -> AppConfig:
    """复刻升级现场：开关=内置，中转还指着外部 EFMI 的 Mods。"""
    external = _seed_external(root)
    _seed_builtin(root)
    cfg = AppConfig(
        library_dir=str(root / "library"),
        runtime_dir=str(root / "runtime"),
        builtin_runtime_dir=str(root / "runtime" / "builtin"),
        use_builtin_runtime=True,
        xxmi_launcher=str(root / "external" / "XXMI" / "Resources" / "Bin" / "XXMI Launcher.exe"),
        staging_mods_dir=str(external / "Mods"),
        dependency_manifest=str(Path(__file__).resolve().parents[2] / "dependencies.json"),
    )
    cfg._config_path = str(root / "config.json")
    return cfg


def test_launch_realigns_before_staging(tmp_path: Path, monkeypatch) -> None:
    """★ 启动链必须**自己**核一遍：旧配置混用 ⇒ 启动后中转已指向内置 EFMI 的 Mods。"""
    from endfieldmodcontroller import (
        activation,
        core,
        game_clean,
        pso_cache,
        reshade_integration,
        runtime_deps,
    )
    from endfieldmodcontroller.launch import procs as launch_procs
    from endfieldmodcontroller.launch import reshade_runtime as launch_reshade
    from endfieldmodcontroller.launch import sequence as launch_sequence

    cfg = _stale_config(tmp_path)
    builtin_efmi = tmp_path / "runtime" / "builtin" / "XXMI" / "EFMI"
    staged_at: list[Path] = []
    # 启动链要求控制器产物已就位（本用例只验"先对齐再 stage"，不验这一步）
    (builtin_efmi / "Mods" / "MC_Controller").mkdir(parents=True, exist_ok=True)
    (builtin_efmi / "Mods" / "MC_Controller" / "actions.tsv").write_text(
        "id\tlabel\n", encoding="utf-8")

    monkeypatch.setattr(launch_procs, "check_game_multi_instance",
                        lambda *a, **k: {"blocked": False, "running": False, "message": ""})
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: tmp_path / "game")
    monkeypatch.setattr(runtime_deps, "ensure_all", lambda *a, **k: [])
    monkeypatch.setattr(launch_sequence, "install_missing_dependencies", lambda *a, **k: [])
    monkeypatch.setattr(core, "ensure_touch_mod_in_library", lambda *a, **k: {})

    def _stage(library_root, staging_root, runtime_dir, **kwargs):
        staged_at.append(Path(staging_root))

    monkeypatch.setattr(activation, "stage_and_prepare", _stage)
    monkeypatch.setattr(
        launch_reshade, "prepare_reshade_runtime",
        lambda *a, **k: {"reshade_dir": "", "panel_dir": "", "addon": "", "actions_tsv": "",
                         "user_ini_path": "", "deploy": {}},
    )
    monkeypatch.setattr(pso_cache, "check_and_clean", lambda *a, **k: {})
    monkeypatch.setattr(game_clean, "auto_clean_before_launch", lambda *a, **k: {
        "moved": [{"relative": "d3dcompiler_47.dll"}],
        "system_module_missing": ["d3dcompiler_47.dll"],
    })

    launcher.launch(cfg, dry_run=False)

    assert staged_at, "启动链没走到 stage（说明前面就被拦了，用例失效）"
    assert staged_at[0] == builtin_efmi / "Mods", (
        f"stage 用的还是旧的中转目录：{staged_at[0]}（启动链没有纠正内外混用）")
    assert Path(cfg.resolve_path(cfg.staging_mods_dir)) == builtin_efmi / "Mods"
    # 纠正必须落盘：否则下一个入口又从旧值开始
    saved = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert saved["staging_mods_dir"].replace("\\", "/").endswith("builtin/XXMI/EFMI/Mods")
