# SPDX-License-Identifier: AGPL-3.0-only
"""一键启动链路与外部 XXMI 脏配置/脏环境防御测试。

钉住几类真机高频崩溃场景：
* 外部 XXMI `Config.json` 带 BOM、空文件、截断、乱码、顶层不是对象；
* `Importers` / `EFMI` / `Importer` / `Launcher` / `Security` 被写成 null、数组或字符串；
* 写入途中异常或文件被占用（PermissionError / OSError）—— 原配置不被写残；
* 一键启动主流程各步骤遭遇文件占用 / 权限错误时收口成 `LaunchError` 人话提示，
  可选步骤失败只记 WARN 继续，不炸穿。
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from endfieldmodcontroller import fsutil
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.launch import dlss5_targets, efmi_layout, fs as launch_fs, xxmi_config
from endfieldmodcontroller.launch.errors import LaunchError
from endfieldmodcontroller.usecases import bootstrap


def _make_external_xxmi(tmp_path: Path, config_bytes: bytes | None = None) -> tuple[AppConfig, Path, Path, Path]:
    """构造一个外部 XXMI + 独立游戏目录的最小布局。"""
    xxmi_root = tmp_path / "ext_xxmi"
    bin_dir = xxmi_root / "Resources" / "Bin"
    bin_dir.mkdir(parents=True)
    launcher_exe = bin_dir / "XXMI Launcher.exe"
    launcher_exe.write_bytes(b"exe")
    config_path = xxmi_root / "XXMI Launcher Config.json"
    if config_bytes is not None:
        config_path.write_bytes(config_bytes)

    game_dir = tmp_path / "game"
    game_dir.mkdir()
    (game_dir / "Endfield.exe").write_bytes(b"game")

    dlss5_dir = tmp_path / "dlss5"
    dlss5_dir.mkdir()
    (dlss5_dir / "d3d12.dll").write_bytes(b"reshade")

    cfg = AppConfig(
        library_dir=str(tmp_path / "library"),
        runtime_dir=str(tmp_path / "runtime"),
        staging_mods_dir=str(tmp_path / "runtime" / "EFMI" / "Mods"),
        game_exe=str(game_dir / "Endfield.exe"),
        xxmi_launcher=str(launcher_exe),
        reshade_dll=str(dlss5_dir / "d3d12.dll"),
        dlss5_dir=str(dlss5_dir),
        use_builtin_runtime=False,
        dependency_manifest=str(Path(__file__).resolve().parents[2] / "dependencies.json"),
    )
    return cfg, config_path, game_dir, launcher_exe


# ────────────────────────────── JSON 磁盘原语 ──────────────────────────────


def test_read_json_dict_accepts_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "cfg.json"
    path.write_bytes(b'\xef\xbb\xbf{"Launcher": {"active_importer": "EFMI"}}')
    assert launch_fs._read_json_dict(path) == {"Launcher": {"active_importer": "EFMI"}}


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"{broken",
        b"[]",
        b"null",
        b'"just-a-string"',
        b"\xff\xfe\x00\x01",
    ],
)
def test_read_json_dict_rejects_corrupt_or_non_object(tmp_path: Path, raw: bytes) -> None:
    path = tmp_path / "cfg.json"
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        launch_fs._read_json_dict(path)


def test_ensure_dict_path_heals_dirty_node_types() -> None:
    data: dict = {"Importers": None}
    node = launch_fs._ensure_dict_path(data, "Importers", "EFMI", "Importer")
    node["game_folder"] = "D:/Game"
    assert data == {"Importers": {"EFMI": {"Importer": {"game_folder": "D:/Game"}}}}

    data2: dict = {"Importers": {"EFMI": ["not-a-dict"]}}
    node2 = launch_fs._ensure_dict_path(data2, "Importers", "EFMI", "Importer")
    assert node2 == {}
    assert isinstance(data2["Importers"]["EFMI"], dict)


def test_write_json_atomic_preserves_original_on_failure(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "cfg.json"
    original = '{"ok": true}'
    path.write_text(original, encoding="utf-8")

    def _boom(*_args, **_kwargs) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(fsutil, "write_text_atomic", _boom)
    with pytest.raises(OSError, match="disk full"):
        launch_fs._write_json_atomic(path, {"ok": False})
    assert path.read_text(encoding="utf-8") == original


# ─────────────────────────── 外部 XXMI Config 防御 ───────────────────────────


@pytest.mark.parametrize(
    "payload",
    [
        b'\xef\xbb\xbf{"Importers": null, "Launcher": null}',
        b'{"Importers": {"EFMI": []}, "Launcher": {"enabled_importers": "EFMI"}}',
        b'{"Importers": {"EFMI": {"Importer": "bad"}}, "Launcher": 123}',
    ],
)
def test_ensure_xxmi_game_folder_heals_dirty_external_config(
    tmp_path: Path, monkeypatch, payload: bytes
) -> None:
    cfg, config_path, game_dir, _ = _make_external_xxmi(tmp_path, payload)
    monkeypatch.setattr(xxmi_config._procs, "xxmi_process_running", lambda _cfg: False)

    result = xxmi_config.ensure_xxmi_game_folder(cfg)
    assert result["ok"] is True, result
    assert result["changed"] is True

    saved = json.loads(config_path.read_text(encoding="utf-8"))
    assert saved["Importers"]["EFMI"]["Importer"]["game_folder"] == str(game_dir)
    assert saved["Launcher"]["active_importer"] == "EFMI"
    assert "EFMI" in saved["Launcher"]["enabled_importers"]


@pytest.mark.parametrize("raw", [b"", b"{broken", b"[]", b"\xff\xfe\x80"])
def test_ensure_xxmi_game_folder_handles_corrupt_config_without_crash(
    tmp_path: Path, monkeypatch, raw: bytes
) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, raw)
    monkeypatch.setattr(xxmi_config._procs, "xxmi_process_running", lambda _cfg: False)

    result = xxmi_config.ensure_xxmi_game_folder(cfg)
    assert result["ok"] is False
    assert result["message"]


def test_ensure_xxmi_game_folder_handles_write_permission_error(tmp_path: Path, monkeypatch) -> None:
    original = b'{"Launcher": {}, "Importers": {}}'
    cfg, config_path, _, _ = _make_external_xxmi(tmp_path, original)
    monkeypatch.setattr(xxmi_config._procs, "xxmi_process_running", lambda _cfg: False)

    def _deny(*_args, **_kwargs) -> None:
        raise PermissionError("locked by antivirus")

    monkeypatch.setattr(launch_fs, "_write_json_atomic", _deny)
    result = xxmi_config.ensure_xxmi_game_folder(cfg)
    assert result["ok"] is False
    assert config_path.read_bytes() == original


def test_configure_xxmi_extra_libraries_wraps_corrupt_config_as_launch_error(tmp_path: Path) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, b"{truncated")
    with pytest.raises(LaunchError):
        xxmi_config.configure_xxmi_extra_libraries(cfg)


def test_configure_xxmi_extra_libraries_heals_dirty_nodes(tmp_path: Path, monkeypatch) -> None:
    cfg, config_path, _, _ = _make_external_xxmi(tmp_path, b'\xef\xbb\xbf{"Importers": {"EFMI": null}}')
    monkeypatch.setattr(xxmi_config._signing, "sign_xxmi_setting", lambda *_a, **_kw: "sig")
    monkeypatch.setattr(xxmi_config._procs, "xxmi_process_running", lambda _cfg: False)

    result = xxmi_config.configure_xxmi_extra_libraries(cfg)
    assert result["config_path"] == str(config_path)
    saved = json.loads(config_path.read_text(encoding="utf-8"))
    assert saved["Importers"]["EFMI"]["Importer"]["extra_libraries_enabled"] is True


def test_dlss5_injection_status_tolerates_dirty_structure(tmp_path: Path) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, b'{"Importers": null, "Security": []}')
    status = xxmi_config.dlss5_injection_status(cfg)
    assert status["enabled"] is False
    assert "error" not in status


def test_xxmi_importer_folder_tolerates_dirty_structure(tmp_path: Path) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, b'{"Importers": {"EFMI": "bad"}, "Launcher": []}')
    state = efmi_layout.xxmi_importer_folder(cfg)
    assert state["raw"] == ""
    assert state["active"] == "EFMI"


def test_configure_dlss5_injection_wraps_corrupt_config_as_launch_error(tmp_path: Path) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, b"[]")
    with pytest.raises(LaunchError):
        dlss5_targets.configure_dlss5_injection(cfg, True, persist=False)


# ─────────────────────────── 一键启动主流程异常收口 ───────────────────────────


def _fake_ports(tmp_path: Path, **overrides):
    logs: list[str] = []

    def _log(_cfg, message: str) -> None:
        logs.append(message)

    files = SimpleNamespace(
        ensure_dirs=lambda _cfg: None,
        align_staging=lambda _cfg: {"changed": False},
        stage_and_prepare=lambda *_a, **_kw: None,
        validate_config=lambda _cfg: [],
        controller_actions_present=lambda _cfg: True,
        update_all_dependencies=lambda _cfg: [],
        prepare_reshade_runtime=lambda _cfg, _ctrl: {"reshade_dir": ""},
        sync_effective_reshade_ini=lambda *_a, **_kw: None,
    )
    processes = SimpleNamespace(
        check_game_multi_instance=lambda _cfg: {"blocked": False, "running": False, "message": ""},
        stop_gryphlink_launcher=lambda _cfg: None,
        xxmi_process_running=lambda _cfg: False,
        spawn=lambda *_a, **_kw: SimpleNamespace(pid=1234),
    )
    thirdparty = SimpleNamespace(
        detect_game_dir=lambda _cfg: tmp_path / "game",
        ensure_builtin_runtime=lambda *_a, **_kw: [],
        ensure_touch_mod_in_library=lambda *_a, **_kw: {"changed": False},
        resolve_hotkey_takeover=lambda _cfg: False,
        detect_existing_reshade=lambda _cfg: None,
        preflight_baseline=lambda *_a, **_kw: {"state": "ok", "message": ""},
        check_and_clean_pso=lambda *_a, **_kw: {"cleared": False},
        auto_clean_before_launch=lambda *_a, **_kw: {"moved": [], "system_module_missing": []},
        injection_snapshot=lambda _cfg: set(),
        ensure_injections=lambda _cfg: {"warnings": []},
        ensure_efmi_early_includes=lambda _cfg: False,
        check_integrity=lambda _cfg: {"ok": True, "failures": []},
        repair_integrity=lambda *_a, **_kw: None,
        apply_minimal_injection=lambda *_a, **_kw: None,
        set_component_addons=lambda *_a, **_kw: None,
        configure_dlss5_injection=lambda *_a, **_kw: None,
        xxmi_command=lambda cfg, nogui=False: [str(cfg.xxmi_launcher_path)],
    )
    environment = SimpleNamespace(
        is_lite=lambda: False,
        is_admin=lambda: True,
        os_name=lambda: "nt",
        environ=lambda: {},
        is_frozen=lambda: False,
    )
    observe = SimpleNamespace(
        log=_log,
        set_stage=lambda _text: None,
        record_injection_timeline=lambda *_a, **_kw: None,
        begin_launch=lambda *_a, **_kw: None,
        log_runtime_snapshot=lambda *_a, **_kw: None,
        start_process_monitor=lambda *_a, **_kw: None,
        start_secondary_motion_injection=lambda *_a, **_kw: None,
    )

    for group_name, mapping in overrides.items():
        group = locals()[group_name]
        for attr, val in mapping.items():
            setattr(group, attr, val)

    ports = SimpleNamespace(
        files=files,
        processes=processes,
        thirdparty=thirdparty,
        environment=environment,
        observe=observe,
    )
    return ports, logs


def test_bootstrap_launch_wraps_stage_permission_error(tmp_path: Path) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, b"{}")

    def _deny(*_a, **_kw):
        raise PermissionError("file in use")

    ports, _ = _fake_ports(tmp_path, files={"stage_and_prepare": _deny})
    with pytest.raises(LaunchError, match="重建 Mod 目录失败"):
        bootstrap.launch(cfg, ports, dry_run=False)


def test_bootstrap_launch_wraps_ensure_injections_error(tmp_path: Path) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, b"{}")

    def _boom(_cfg):
        raise RuntimeError("corrupt external config")

    ports, _ = _fake_ports(tmp_path, thirdparty={"ensure_injections": _boom})
    with pytest.raises(LaunchError, match="铺设注入组件失败"):
        bootstrap.launch(cfg, ports, dry_run=False)


def test_bootstrap_launch_wraps_spawn_os_error(tmp_path: Path) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, b"{}")

    def _spawn_fail(*_a, **_kw):
        raise PermissionError("blocked by antivirus")

    ports, _ = _fake_ports(tmp_path, processes={"spawn": _spawn_fail})
    with pytest.raises(LaunchError, match="拉起 XXMI 启动器失败"):
        bootstrap.launch(cfg, ports, dry_run=False)


def test_bootstrap_launch_continues_when_optional_sync_steps_fail(tmp_path: Path) -> None:
    cfg, _, _, _ = _make_external_xxmi(tmp_path, b"{}")
    cfg.auto_update_dependencies = True

    def _warn_update(_cfg):
        raise OSError("network timeout")

    def _warn_sync(*_a, **_kw):
        raise PermissionError("ini locked")

    ports, logs = _fake_ports(
        tmp_path,
        files={
            "update_all_dependencies": _warn_update,
            "sync_effective_reshade_ini": _warn_sync,
        },
    )
    result = bootstrap.launch(cfg, ports, dry_run=False)
    assert result["pid"] == 1234
    assert any("自动更新依赖失败" in line for line in logs)
    assert any("同步 ReShade.ini 失败" in line for line in logs)
