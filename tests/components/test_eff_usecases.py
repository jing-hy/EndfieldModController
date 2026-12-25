# SPDX-License-Identifier: AGPL-3.0-only
"""EFF（Endfield Framework）领域判断与全链路联动测试。"""
from __future__ import annotations

import zipfile
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import activation, core, eff, game_clean, offline_deps, runtime_deps, updates
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.launch import dlss5_targets
from endfieldmodcontroller.usecases.eff import deploy as uc_deploy
from endfieldmodcontroller.usecases.eff import models as uc_models
from endfieldmodcontroller.usecases.eff import toggle as uc_toggle


def _make_config(tmp_path: Path) -> AppConfig:
    cfg = AppConfig()
    cfg._config_path = tmp_path / "config.json"
    game_dir = tmp_path / "game"
    game_dir.mkdir(parents=True, exist_ok=True)
    exe = game_dir / "Endfield.exe"
    exe.write_bytes(b"MZ")
    cfg.game_exe = str(exe)
    return cfg


def _populate_eff_pack(pack_dir: Path, *, dll_bytes: bytes = b"eff-v1",
                       ini_text: str = "[Hotkeys]\ngui=INSERT\n") -> Path:
    plugin = pack_dir / "plugin"
    plugin.mkdir(parents=True, exist_ok=True)
    (plugin / "eff.dll").write_bytes(dll_bytes)
    (plugin / "eff.ini").write_text(ini_text, encoding="utf-8")
    (plugin / "package-protocol.json").write_text('{"format": 3}', encoding="utf-8")
    (plugin / "LICENSE").write_text("AGPL-3.0", encoding="utf-8")
    (plugin / "THIRD_PARTY_NOTICES").write_text("notices", encoding="utf-8")
    return pack_dir


def _build_eff_zip(zip_path: Path, *, with_eff: bool = True) -> Path:
    with zipfile.ZipFile(zip_path, "w") as zf:
        if with_eff:
            zf.writestr("d3dcompiler_47.dll", b"proxy")
            zf.writestr("plugin/eff.dll", b"eff-zip-dll")
            zf.writestr("plugin/eff.ini", "[Hotkeys]\ngui=INSERT\n")
            zf.writestr("plugin/package-protocol.json", "{}")
        else:
            zf.writestr("readme.txt", "not eff")
    return zip_path


# ────────────────────────── EFF 部署、备份与可逆启停 ──────────────────────────


def test_eff_deploy_idempotent_backup_and_preserve_user_ini(tmp_path: Path):
    cfg = _make_config(tmp_path)
    _populate_eff_pack(cfg.eff_path, dll_bytes=b"eff-v1")

    first = eff.ensure_injection(cfg)
    assert first["ok"] is True
    assert any("eff.dll" in a for a in first["actions"])

    game_plugin = cfg.game_exe_path.parent / "plugin"
    assert (game_plugin / "eff.dll").read_bytes() == b"eff-v1"
    assert (game_plugin / "mods").is_dir()
    assert (game_plugin / "eff.ini").is_file()

    # 用户修改 eff.ini 后，二次部署不得覆盖用户配置，内容相同也不重写 dll
    user_ini = "[Hotkeys]\ngui=HOME\n"
    (game_plugin / "eff.ini").write_text(user_ini, encoding="utf-8")
    second = eff.ensure_injection(cfg)
    assert second["ok"] is True
    assert second["actions"] == []
    assert (game_plugin / "eff.ini").read_text(encoding="utf-8") == user_ini

    # 更新包内容后，替换前先留 .bak 备份且仍保留用户 eff.ini
    _populate_eff_pack(cfg.eff_path, dll_bytes=b"eff-v2")
    third = eff.ensure_injection(cfg)
    assert third["ok"] is True
    assert (game_plugin / "eff.dll").read_bytes() == b"eff-v2"
    assert list(game_plugin.glob("eff.dll.bak*")), "替换 eff.dll 前必须留备份"
    assert (game_plugin / "eff.ini").read_text(encoding="utf-8") == user_ini


def test_eff_toggle_reversible_keeps_ini_and_mods(tmp_path: Path):
    cfg = _make_config(tmp_path)
    _populate_eff_pack(cfg.eff_path)
    eff.ensure_injection(cfg)

    game_plugin = cfg.game_exe_path.parent / "plugin"
    sample_mod = game_plugin / "mods" / "SampleMod"
    sample_mod.mkdir(parents=True)
    (sample_mod / "mod.ini").write_text("[Mod]\n", encoding="utf-8")

    off = eff.set_enabled(cfg, False)
    assert off["ok"] is True and off["changed"] is True
    assert not (game_plugin / "eff.dll").exists()
    assert (game_plugin / ("eff.dll" + eff.PARKED_SUFFIX)).is_file()
    assert (game_plugin / "eff.ini").is_file()
    assert (sample_mod / "mod.ini").is_file()

    on = eff.set_enabled(cfg, True)
    assert on["ok"] is True and on["changed"] is True
    assert (game_plugin / "eff.dll").is_file()
    assert not (game_plugin / ("eff.dll" + eff.PARKED_SUFFIX)).exists()


def test_eff_import_pack_validates_zip(tmp_path: Path):
    cfg = _make_config(tmp_path)
    bad_zip = _build_eff_zip(tmp_path / "bad.zip", with_eff=False)
    res_bad = eff.import_pack(cfg, bad_zip)
    assert res_bad["ok"] is False

    good_zip = _build_eff_zip(tmp_path / "good.zip", with_eff=True)
    res_good = eff.import_pack(cfg, good_zip)
    assert res_good["ok"] is True
    assert (cfg.eff_path / "plugin" / "eff.dll").read_bytes() == b"eff-zip-dll"


# ────────────────────────── 依赖列表、更新四态与注入库 ──────────────────────────


def test_builtin_report_and_update_intent_for_eff(tmp_path: Path):
    cfg = _make_config(tmp_path)
    report_missing = runtime_deps.builtin_report(cfg)
    assert "EFF" in report_missing
    assert report_missing["EFF"]["present"] is False
    assert report_missing["EFF"]["needed"] is True

    _populate_eff_pack(cfg.eff_path)
    (cfg.eff_path / runtime_deps.MARKER_NAME).write_text(
        '{"version": "v2.0.33"}', encoding="utf-8")
    report_present = runtime_deps.builtin_report(cfg)
    assert report_present["EFF"]["present"] is True
    assert report_present["EFF"]["version"] == "v2.0.33"

    intent = updates.eff_update_intent({"eff": {"current": "2.0.33", "latest": "2.0.34",
                                                "update_available": True}})
    assert intent.action == "update"
    skipped = updates.eff_update_intent({"eff": {"current": "2.0.33", "latest": "2.0.34",
                                                 "update_available": True}}, enabled=False)
    assert skipped.action == "skip"


def test_dlss5_targets_include_eff_only_when_enabled(tmp_path: Path):
    cfg = _make_config(tmp_path)
    dlss5_dir = tmp_path / "runtime" / "dlss5"
    dlss5_dir.mkdir(parents=True)
    (dlss5_dir / "d3d12.dll").write_bytes(b"rs")
    cfg.dlss5_dir = str(dlss5_dir)
    _populate_eff_pack(cfg.eff_path)

    game_plugin = cfg.game_exe_path.parent / "plugin"
    game_plugin.mkdir(parents=True, exist_ok=True)
    with mock.patch("endfieldmodcontroller.edition.is_lite", return_value=True):
        cfg.eff_injection = True
        # 仅组件包存在但游戏目录未部署时，不应写进注入库
        targets_missing = dlss5_targets.dlss5_injection_targets(cfg)
        assert not any("eff.dll" in t for t in targets_missing)

        (game_plugin / "eff.dll").write_bytes(b"eff")
        targets_on = dlss5_targets.dlss5_injection_targets(cfg)
        assert any(t.endswith("plugin\\eff.dll") or t.endswith("plugin/eff.dll")
                   for t in targets_on)

        cfg.eff_injection = False
        targets_off = dlss5_targets.dlss5_injection_targets(cfg)
        assert not any("eff.dll" in t for t in targets_off)


# ────────────────────────── 净化保留用户数据 vs 手动无遗留还原 ──────────────────────────


def test_game_clean_prelaunch_preserves_eff_user_data_while_vanilla_restore_cleans_all(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(game_clean, "_game_running", lambda: False)
    cfg = _make_config(tmp_path)
    _populate_eff_pack(cfg.eff_path, dll_bytes=b"eff-v1")
    eff.ensure_injection(cfg)

    game_plugin = cfg.game_exe_path.parent / "plugin"
    (game_plugin / "eff_ui.ini").write_text("[Window]\n", encoding="utf-8")
    (game_plugin / "eff_log.txt").write_text("log", encoding="utf-8")
    (game_plugin / "eff_log.lock").write_text("", encoding="utf-8")
    (game_plugin / "eff.dll.bak-20261218").write_bytes(b"old")
    sample_mod = game_plugin / "mods" / "TestEffMod"
    sample_mod.mkdir(parents=True)
    (sample_mod / "mod.ini").write_text("[Mod]\n", encoding="utf-8")

    # 1) EFF 开启时启动前自动净化：移走 DLL 载荷，但保留 EFF 自身生成的数据、配置与 mods
    cfg.eff_injection = True
    pre_on = game_clean.auto_clean_before_launch(cfg)
    assert pre_on["ok"] is True
    assert not (game_plugin / "eff.dll").exists()
    assert (game_plugin / "eff.ini").is_file()
    assert (game_plugin / "eff_ui.ini").is_file()
    assert (game_plugin / "eff_log.txt").is_file()
    assert (game_plugin / "eff_log.lock").is_file()
    assert (game_plugin / "package-protocol.json").is_file()
    assert (sample_mod / "mod.ini").is_file()

    # 2) EFF 关闭时启动前自动净化：移走非用户数据的 EFF 产物，仍保留用户配置与 mods
    eff.ensure_injection(cfg)
    cfg.eff_injection = False
    pre_off = game_clean.auto_clean_before_launch(cfg)
    assert pre_off["ok"] is True
    assert not (game_plugin / "eff.dll").exists()
    assert not (game_plugin / "eff_log.txt").exists()
    assert not (game_plugin / "eff_log.lock").exists()
    assert not (game_plugin / "package-protocol.json").exists()
    assert not (game_plugin / "eff.dll.bak-20261218").exists()
    assert (game_plugin / "eff.ini").is_file()
    assert (game_plugin / "eff_ui.ini").is_file()
    assert (sample_mod / "mod.ini").is_file()

    # 重新部署后测 3) 手动「还原游戏本体」（include_user_data=True）：彻底无遗留，且可一键还原
    cfg.eff_injection = True
    eff.ensure_injection(cfg)
    vanilla = game_clean.backup_and_clean(cfg, include_plugin_data=True, include_user_data=True)
    assert vanilla["ok"] is True
    assert not game_plugin.exists(), "手动还原后不应残留空 plugin 目录或任何 EFF 文件"

    restored = game_clean.restore(cfg, stamp=Path(vanilla["backup_dir"]).name)
    assert restored["ok"] is True
    assert (game_plugin / "eff.dll").is_file()
    assert (game_plugin / "eff.ini").is_file()
    assert (game_plugin / "eff_ui.ini").is_file()
    assert (sample_mod / "mod.ini").is_file()


def test_library_detects_eff_mods_and_stages_only_into_plugin_mods(tmp_path: Path):
    cfg = _make_config(tmp_path)
    lib_dir = cfg.library_path
    eff_mod_dir = lib_dir / "kay_eff"
    eff_mod_dir.mkdir(parents=True)
    (eff_mod_dir / "mod.ini").write_text("[Mod]\nformat=3\nid=kay_eff\n", encoding="utf-8")
    (eff_mod_dir / "mesh.effres").write_bytes(b"res")

    efmi_mod_dir = lib_dir / "laevatain_efmi"
    efmi_mod_dir.mkdir(parents=True)
    (efmi_mod_dir / "Laevatain.ini").write_text("[TextureOverrideLaevatain]\nhash=1234\n", encoding="utf-8")

    scanned = core.scan_library(lib_dir, cfg.staging_mods_path)
    by_name = {m.name: m for m in scanned}
    assert by_name["kay_eff"].requires_eff is True
    assert by_name["kay_eff"].to_dict(include_actions=False)["requires_eff"] is True
    assert by_name["laevatain_efmi"].requires_eff is False

    eff_mods_dir = cfg.game_exe_path.parent / "plugin" / "mods"
    manual_mod = eff_mods_dir / "UserManualEffMod"
    manual_mod.mkdir(parents=True)
    (manual_mod / "mod.ini").write_text("[Mod]\nformat=3\n", encoding="utf-8")

    selected_ids = [by_name["kay_eff"].id, by_name["laevatain_efmi"].id]
    staged = activation.stage_and_prepare(
        lib_dir,
        cfg.staging_mods_path,
        cfg.runtime_path,
        selected_ids=selected_ids,
        eff_mods_dir=eff_mods_dir,
        eff_enabled=True,
    )
    assert len(staged["eff_staged_targets"]) == 1
    assert any((p / "mesh.effres").is_file() for p in eff_mods_dir.glob("MC_*"))
    assert not any((p / "mesh.effres").is_file() for p in cfg.staging_mods_path.glob("MC_*"))
    assert any((p / "Laevatain.ini").is_file() for p in cfg.staging_mods_path.glob("MC_*"))
    assert (manual_mod / "mod.ini").is_file(), "用户手动放进 plugin/mods 的目录必须保留"

    # 关掉 EFF 或清空选择后：控制器铺设的 MC_* 被清掉，用户手动目录不动
    activation.stage_and_prepare(
        lib_dir,
        cfg.staging_mods_path,
        cfg.runtime_path,
        selected_ids=[],
        eff_mods_dir=eff_mods_dir,
        eff_enabled=True,
    )
    assert not list(eff_mods_dir.glob("MC_*"))
    assert (manual_mod / "mod.ini").is_file()


def test_builtin_report_and_offline_auto_install_for_eff(tmp_path: Path):
    cfg = _make_config(tmp_path)
    cfg.eff_injection = True
    report_on = runtime_deps.builtin_report(cfg)
    assert report_on["EFF"]["required"] is True
    assert "部分 Mod 依赖 EFF" in report_on["EFF"]["note"]

    cfg.eff_injection = False
    assert runtime_deps.builtin_report(cfg)["EFF"]["required"] is False

    # 离线索引里已有 EFF 时：即使 eff_dir 尚未安装且 force=False，也能直接离线装好
    cfg.eff_injection = True
    zip_path = _build_eff_zip(tmp_path / "EFF_v2.0.34_dll.zip", with_eff=True)
    off_dir = cfg.runtime_path / offline_deps.OFFLINE_DIRNAME
    off_dir.mkdir(parents=True, exist_ok=True)
    target_zip = off_dir / zip_path.name
    target_zip.write_bytes(zip_path.read_bytes())
    offline_deps.save_index(cfg, {
        "EFF": {
            "asset": zip_path.name,
            "version": "2.0.34",
            "sha256": offline_deps.sha256_of(target_zip),
        },
    })

    eff_res = runtime_deps.ensure_eff(cfg, force=False)
    assert eff_res.status == "installed"
    assert (cfg.eff_path / "plugin" / "eff.dll").is_file()
