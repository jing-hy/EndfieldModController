# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations
import pytest

import json
import tempfile
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import launcher, reshade_integration
from endfieldmodcontroller.config import AppConfig


class _Env_ExistingReShadeIntegrationTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-reshade-")
        self.root = Path(self.tmp.name)
        self.game_dir = self.root / "Endfield Game"
        self.game_dir.mkdir(parents=True)
        (self.game_dir / "Endfield.exe").write_bytes(b"")
        (self.game_dir / "ReShade.ini").write_text("[ADDON]\n", encoding="utf-8")
        (self.game_dir / "dxgi.dll").write_bytes(b"reshade")
        (self.game_dir / "actions.tsv").write_text("original-actions\n", encoding="utf-8")

        self.addon = self.root / "endfieldmodcontroller.addon"
        self.addon.write_bytes(b"addon")
        self.controller = self.root / "controller"
        self.controller.mkdir(parents=True)
        (self.controller / "actions.tsv").write_text(
            "id\tlabel\tkind\tmod_name\tvalues\n1\tTest\tcommand\tMod\t1\n",
            encoding="utf-8",
        )
        self.runtime = self.root / "runtime"
        self.config = AppConfig(
            library_dir=str(self.root / "library"),
            runtime_dir=str(self.runtime),
            staging_mods_dir=str(self.root / "staging"),
            game_exe=str(self.game_dir / "Endfield.exe"),
            dependency_manifest=str(Path(__file__).resolve().parents[2] / "dependencies.json"),
        )

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()


@pytest.fixture()
def env_existing_re_shade_integration():
    env = _Env_ExistingReShadeIntegrationTests()
    yield env
    env._teardown()


def test_detect_existing_reshade(env_existing_re_shade_integration) -> None:
    info = reshade_integration.detect_existing_reshade(env_existing_re_shade_integration.config)
    assert (info is not None)
    assert info is not None
    assert (Path(info["game_dir"]).name == env_existing_re_shade_integration.game_dir.name)
    assert ((env_existing_re_shade_integration.game_dir / "dxgi.dll").name in [Path(item).name for item in info["proxies"]])


def test_deploy_backup_and_remove(env_existing_re_shade_integration) -> None:
    with mock.patch("endfieldmodcontroller.reshade_integration.built_addon_path", return_value=env_existing_re_shade_integration.addon):
        result = reshade_integration.deploy_existing_reshade(
            env_existing_re_shade_integration.config, controller_dir=env_existing_re_shade_integration.controller
        )
    assert ((env_existing_re_shade_integration.game_dir / "endfieldmodcontroller.addon64").is_file())
    assert ((env_existing_re_shade_integration.game_dir / "actions.tsv").read_text(encoding="utf-8") == (env_existing_re_shade_integration.controller / "actions.tsv").read_text(encoding="utf-8"))
    assert ((env_existing_re_shade_integration.game_dir / "user_ini_path.txt").read_text(encoding="utf-8") == str(env_existing_re_shade_integration.config.user_ini_path))
    assert (Path(result["manifest"]).is_file())
    # ⚠️ 备份名现在带**内容指纹**（2026-10-04）：`actions.tsv.endfieldmodcontroller.<sha12>.bak`
    # —— 固定名只在首次创建，目标后来被更新时不留新备份 ⇒ 还原会得到更早那份（还原失真）。
    backups = list(env_existing_re_shade_integration.game_dir.glob("actions.tsv.endfieldmodcontroller.*.bak"))
    assert (len(backups) == 1), [p.name for p in backups]
    assert (backups[0].read_text(encoding="utf-8") == "original-actions\n")

    removals = reshade_integration.remove_existing_reshade(env_existing_re_shade_integration.config)
    assert (not (env_existing_re_shade_integration.game_dir / "endfieldmodcontroller.addon64").exists())
    assert (not (env_existing_re_shade_integration.game_dir / "user_ini_path.txt").exists())
    assert ((env_existing_re_shade_integration.game_dir / "actions.tsv").read_text(encoding="utf-8") == "original-actions\n")
    assert (not reshade_integration.manifest_path(env_existing_re_shade_integration.config).exists())
    assert (removals["removed"])
    assert (removals["restored"])


def test_adopt_disable_restore_proxies(env_existing_re_shade_integration) -> None:
    (env_existing_re_shade_integration.game_dir / "dxgi.dll").write_bytes(b"crosire ReShade 6.8.0")
    (env_existing_re_shade_integration.game_dir / "d3d12.dll").write_bytes(b"crosire ReShade 6.8.0")
    adopted = reshade_integration.adopt_game_reshade_dll(env_existing_re_shade_integration.config)
    target = Path(adopted["target"])
    assert (target.is_file())
    assert (b"ReShade" in target.read_bytes())

    disabled = reshade_integration.disable_game_reshade_proxies(env_existing_re_shade_integration.config)
    assert (len(disabled["disabled"]) == 2)
    assert ((env_existing_re_shade_integration.game_dir / "dxgi.dll.endfieldmodcontroller.disabled").is_file())
    assert ((env_existing_re_shade_integration.game_dir / "d3d12.dll.endfieldmodcontroller.disabled").is_file())
    assert (not (env_existing_re_shade_integration.game_dir / "dxgi.dll").exists())
    assert (reshade_integration.detect_existing_reshade(env_existing_re_shade_integration.config) is None)

    restored = reshade_integration.restore_game_reshade_proxies(env_existing_re_shade_integration.config)
    assert (len(restored["restored"]) == 2)
    assert ((env_existing_re_shade_integration.game_dir / "dxgi.dll").is_file())
    assert ((env_existing_re_shade_integration.game_dir / "d3d12.dll").is_file())


def test_launcher_safe_mode_orchestration(env_existing_re_shade_integration) -> None:
    xxmi_root = env_existing_re_shade_integration.root / "xxmi"
    bin_dir = xxmi_root / "Resources" / "Bin"
    bin_dir.mkdir(parents=True)
    xxmi_exe = bin_dir / "XXMI Launcher.exe"
    xxmi_exe.write_bytes(b"")
    (xxmi_root / "XXMI Launcher Config.json").write_text(
        json.dumps({"Importers": {"EFMI": {"Importer": {}}}}), encoding="utf-8"
    )
    (env_existing_re_shade_integration.game_dir / "dxgi.dll").write_bytes(b"crosire ReShade 6.8.0")
    (env_existing_re_shade_integration.game_dir / "d3d12.dll").write_bytes(b"crosire ReShade 6.8.0")
    config = AppConfig(
        library_dir=str(env_existing_re_shade_integration.root / "library"),
        runtime_dir=str(env_existing_re_shade_integration.runtime),
        staging_mods_dir=str(env_existing_re_shade_integration.root / "staging"),
        use_builtin_runtime=False,
        xxmi_launcher=str(xxmi_exe),
        game_exe=str(env_existing_re_shade_integration.game_dir / "Endfield.exe"),
        dependency_manifest=str(Path(__file__).resolve().parents[2] / "dependencies.json"),
    )
    config._config_path = str(env_existing_re_shade_integration.root / "safe-config.json")
    result = launcher.enable_anti_cheat_safe_mode(config)
    assert (result["safe_mode"])
    assert (config.reshade_injection == "xxmi_extra")
    assert ((env_existing_re_shade_integration.game_dir / "dxgi.dll.endfieldmodcontroller.disabled").is_file())
    assert ((env_existing_re_shade_integration.runtime / "reshade" / "ReShade64.dll").is_file())
    data = json.loads((xxmi_root / "XXMI Launcher Config.json").read_text(encoding="utf-8"))
    importer = data["Importers"]["EFMI"]["Importer"]
    assert (importer["extra_libraries_enabled"])
    assert ("ReShade64.dll" in importer["extra_libraries"])

    restored = launcher.restore_anti_cheat_safe_mode(config)
    assert (restored["ok"] or restored["warnings"])
    assert ((env_existing_re_shade_integration.game_dir / "dxgi.dll").is_file())
    assert ((env_existing_re_shade_integration.game_dir / "d3d12.dll").is_file())


def test_swap_dxgi_to_d3d12_and_restore(env_existing_re_shade_integration) -> None:
    (env_existing_re_shade_integration.game_dir / "dxgi.dll").write_bytes(b"crosire ReShade 6.8.0")
    (env_existing_re_shade_integration.game_dir / "d3d12.dll").write_bytes(b"crosire ReShade 6.8.0")
    swapped = reshade_integration.swap_dxgi_to_d3d12(env_existing_re_shade_integration.config)
    assert (not (env_existing_re_shade_integration.game_dir / "dxgi.dll").exists())
    assert ((env_existing_re_shade_integration.game_dir / "dxgi.dll.endfieldmodcontroller.disabled").is_file())
    assert ((env_existing_re_shade_integration.game_dir / "d3d12.dll").is_file())
    assert (reshade_integration.detect_existing_reshade(env_existing_re_shade_integration.config) is not None)
    restored = reshade_integration.restore_dxgi_from_d3d12(env_existing_re_shade_integration.config)
    assert (restored["ok"])
    assert ((env_existing_re_shade_integration.game_dir / "dxgi.dll").is_file())
    assert ((env_existing_re_shade_integration.game_dir / "d3d12.dll").is_file())


def test_manifest_is_valid_json(env_existing_re_shade_integration) -> None:
    with mock.patch("endfieldmodcontroller.reshade_integration.built_addon_path", return_value=env_existing_re_shade_integration.addon):
        reshade_integration.deploy_existing_reshade(env_existing_re_shade_integration.config, controller_dir=env_existing_re_shade_integration.controller)
    data = json.loads(reshade_integration.manifest_path(env_existing_re_shade_integration.config).read_text(encoding="utf-8"))
    assert (len(data["files"]) == 3)


class _Env_GameDirInjectionAuditTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-inject-")
        self.root = Path(self.tmp.name)
        self.game_dir = self.root / "Endfield Game"
        self.game_dir.mkdir(parents=True)
        (self.game_dir / "Endfield.exe").write_bytes(b"")
        self.runtime = self.root / "runtime"
        self.config = AppConfig(
            library_dir=str(self.root / "library"),
            runtime_dir=str(self.runtime),
            staging_mods_dir=str(self.root / "staging"),
            game_exe=str(self.game_dir / "Endfield.exe"),
            dependency_manifest=str(Path(__file__).resolve().parents[2] / "dependencies.json"),
        )
        self.config.ensure_dirs()

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()

    def _write_loader_proxy(self, name: str) -> None:
        crash = bytes([13, 10])
        payload = b"[LOADER] started, base=x" + crash + b"no plugin dlls found" + crash
        (self.game_dir / name).write_bytes(payload)


@pytest.fixture()
def env_game_dir_injection_audit():
    env = _Env_GameDirInjectionAuditTests()
    yield env
    env._teardown()


def test_audit_ignores_genuine_modules(env_game_dir_injection_audit) -> None:
    (env_game_dir_injection_audit.game_dir / "d3d12.dll").write_bytes(b"crosire ReShade 6.6.0 addon")
    (env_game_dir_injection_audit.game_dir / "d3dcompiler_47.dll").write_bytes(b"Microsoft Direct3D HLSL Compiler")
    audit = reshade_integration.audit_game_dir_injections(env_game_dir_injection_audit.config)
    assert (audit["ok"])
    assert (audit["suspicious"] == [])


def test_audit_detects_loader_proxy_and_plugin_payload(env_game_dir_injection_audit) -> None:
    env_game_dir_injection_audit._write_loader_proxy("d3dcompiler_47.dll")
    plugin_dir = env_game_dir_injection_audit.game_dir / "plugin"
    plugin_dir.mkdir()
    (plugin_dir / "sbm.dll").write_bytes(b"mod payload")
    audit = reshade_integration.audit_game_dir_injections(env_game_dir_injection_audit.config)
    assert (not audit["ok"])
    kinds = {item["kind"] for item in audit["suspicious"]}
    assert (kinds == {"loader_proxy", "plugin_payload"})


def test_clean_restores_backup_and_is_reversible(env_game_dir_injection_audit) -> None:
    env_game_dir_injection_audit._write_loader_proxy("d3dcompiler_47.dll")
    (env_game_dir_injection_audit.game_dir / "d3dcompiler_47.dll.bak").write_bytes(b"GENUINE")
    plugin_dir = env_game_dir_injection_audit.game_dir / "plugin"
    plugin_dir.mkdir()
    (plugin_dir / "sbm.dll").write_bytes(b"mod payload")

    result = reshade_integration.disable_game_dir_injections(env_game_dir_injection_audit.config)
    assert (result["ok"]), result
    assert ((env_game_dir_injection_audit.game_dir / "d3dcompiler_47.dll").read_bytes() == b"GENUINE")
    assert ((env_game_dir_injection_audit.game_dir / "d3dcompiler_47.dll.loader.endfieldmodcontroller.disabled").is_file())
    assert ((plugin_dir / "sbm.dll.endfieldmodcontroller.disabled").is_file())
    assert (reshade_integration.audit_game_dir_injections(env_game_dir_injection_audit.config)["ok"])
    assert (reshade_integration.game_injection_manifest_path(env_game_dir_injection_audit.config).is_file())

    restored = reshade_integration.restore_game_dir_injections(env_game_dir_injection_audit.config)
    assert (restored["ok"]), restored
    assert (not (env_game_dir_injection_audit.game_dir / "d3dcompiler_47.dll").read_bytes().startswith(b"GENUINE"))
    assert ((plugin_dir / "sbm.dll").is_file())
    assert (not reshade_integration.game_injection_manifest_path(env_game_dir_injection_audit.config).is_file())


def test_clean_without_backup_removes_proxy(env_game_dir_injection_audit) -> None:
    env_game_dir_injection_audit._write_loader_proxy("vulkan-1.dll")
    result = reshade_integration.disable_game_dir_injections(env_game_dir_injection_audit.config)
    assert (result["ok"]), result
    assert (not (env_game_dir_injection_audit.game_dir / "vulkan-1.dll").exists())
    assert ((env_game_dir_injection_audit.game_dir / "vulkan-1.dll.loader.endfieldmodcontroller.disabled").is_file())
