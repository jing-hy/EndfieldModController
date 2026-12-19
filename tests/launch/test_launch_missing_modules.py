# SPDX-License-Identifier: AGPL-3.0-only
"""缺系统模块不再是一条死路（2026-12-05 用户要求）。

用户原话：「还有不要这个提示：launch failed: 游戏目录缺系统模块（d3dcompiler_47.dll、
vulkan-1.dll）…… 改成提示缺失dll，然后自动跳转下载页开始下载，下载完跳回启动页极速启动」。

契约分两半，各自钉一条：
① `launcher.missing_modules_block()` 给前端一个**可判定的**结果（code + 缺哪些 dll）；
② `launcher.launch()` 走到这一步时**返回**它而不是 raise —— raise 会被前端 bridge
   接成一句通用错误框（`launch failed: …`），用户拿不到可自动处理的分支。
"""
from __future__ import annotations

from pathlib import Path

from endfieldmodcontroller import launcher, runtime_deps
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.launch import sequence as launch_sequence
from endfieldmodcontroller.launch import reshade_runtime as launch_reshade


def test_missing_modules_block_shape() -> None:
    blocked = launcher.missing_modules_block(["d3dcompiler_47.dll", "vulkan-1.dll"])
    assert blocked is not None
    assert blocked["ok"] is False
    assert blocked["code"] == "system_module_missing"
    assert blocked["missing_modules"] == ["d3dcompiler_47.dll", "vulkan-1.dll"]
    assert "d3dcompiler_47.dll" in blocked["message"]
    # 空列表 / 只有空白项 ⇒ 不缺，照常启动
    assert launcher.missing_modules_block([]) is None
    assert launcher.missing_modules_block(["", "   "]) is None


def test_launch_returns_result_instead_of_raising(tmp_path: Path, monkeypatch) -> None:
    """走到「净化后缺系统模块」时 launch() 必须**返回**结果，不能抛异常。

    反向验证：把那句 return blocked 改回 raise LaunchError(...)，本用例立刻变红。
    """
    from endfieldmodcontroller import (
        activation, core, game_clean, pso_cache, reshade_integration,
    )

    game = tmp_path / "game"
    game.mkdir()
    (game / "Endfield.exe").write_bytes(b"MZ")
    xxmi = tmp_path / "XXMI Launcher.exe"
    xxmi.write_bytes(b"")
    runtime = tmp_path / "runtime"
    # config.controller_dir = staging/MC_Controller；启动流程要求这里有 actions.tsv
    controller = runtime / "EFMI" / "Mods" / "MC_Controller"
    controller.mkdir(parents=True)
    (controller / "actions.tsv").write_text("id\tlabel\n", encoding="utf-8")

    config = AppConfig(
        library_dir=str(tmp_path / "library"),
        runtime_dir=str(runtime),
        staging_mods_dir=str(runtime / "EFMI" / "Mods"),
        # ⚠️ 本用例验的是「缺系统模块 ⇒ 返回而不是 raise」。用**外部** XXMI，
        #    免得"使用内置"(默认 True) 与临时目录里的 staging 撞上中转目录一致性校验
        #    （2026-12-13 起：中转必须是生效 EFMI 的 Mods，见 usecases/config/staging.py）。
        use_builtin_runtime=False,
        xxmi_launcher=str(xxmi),
        game_exe=str(game / "Endfield.exe"),
        dependency_manifest=str(Path(__file__).resolve().parents[2] / "dependencies.json"),
        # 本用例验的是启动链里的判定，不验 ReShade 落地
        panel_backend="reshade",
    )

    from endfieldmodcontroller.launch import procs as launch_procs

    # 启动流程里那些重活全部跳过，只留净化那一步 —— 要验的就是它之后返回什么
    monkeypatch.setattr(launch_procs, "check_game_multi_instance",
                        lambda *a, **k: {"blocked": False, "running": False, "message": ""})
    monkeypatch.setattr(reshade_integration, "detect_game_dir", lambda *a, **k: game)
    monkeypatch.setattr(runtime_deps, "ensure_all", lambda *a, **k: [])
    monkeypatch.setattr(launch_sequence, "install_missing_dependencies", lambda *a, **k: [])
    # 触摸形变 Mod 的识别/归一（2026-12-12 起并入库领域，不再有 efmi_jiggle.ensure_in_library）
    monkeypatch.setattr(core, "ensure_touch_mod_in_library", lambda *a, **k: {})
    monkeypatch.setattr(activation, "stage_and_prepare", lambda *a, **k: None)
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

    result = launcher.launch(config, dry_run=False)      # 「不 raise」本身就是契约

    assert result["ok"] is False, result
    assert result["code"] == "system_module_missing", result
    assert "d3dcompiler_47.dll" in result["missing_modules"], result
    assert "d3dcompiler_47.dll" in result["message"], result
