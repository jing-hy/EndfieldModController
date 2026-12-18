# SPDX-License-Identifier: AGPL-3.0-only
r"""自检与完整性的端口实现：把 `usecases/selfcheck/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要改、改完怎么报，一律在 `usecases/selfcheck/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `initialize.py` 的写法一一对应；
* **转发用模块属性**（`_files.is_file`），不用 `from ... import is_file` —— 测试按
  `selfcheck.files.is_file` 打桩时才能生效（这也让"实现住在哪个文件"一直可查）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import activation as _activation
from .. import core as _core
from .. import crashwatch as _crashwatch
from .. import deviceinfo as _deviceinfo
from .. import diagnostics as _diagnostics
from .. import edition as _edition
from .. import eff as _eff
from .. import game_clean as _game_clean
from .. import game_original as _game_original
from .. import launcher as _launcher
from .. import nr_autostart as _nr_autostart
from .. import overlay_host as _overlay_host
from .. import poser as _poser
from .. import rabbitfx as _rabbitfx
from .. import reshade_integration as _reshade_integration
from .. import runtime_assets as _runtime_assets
from .. import secondary_motion as _secondary_motion
from ..selfcheck import files as _files
from ..selfcheck import ini as _ini
from ..selfcheck import packages as _packages
from ..selfcheck import paths as _paths
from ..selfcheck import pe as _pe
from ..selfcheck import runtime as _runtime


class SelfCheckPorts:
    """七个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "ini", "pe", "registry", "packages", "components", "observe")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.ini = IniAdapter()
        self.pe = PeAdapter()
        self.registry = RegistryAdapter()
        self.packages = PackagesAdapter()
        self.components = ComponentsAdapter()
        self.observe = ObserveAdapter()


def build_ports() -> SelfCheckPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return SelfCheckPorts()


class FilesAdapter:
    """磁盘原语、素材来源、目录定位。"""

    def is_file(self, path: Any) -> bool:
        return _files.is_file(path)

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(path)

    def stat_size(self, path: Any) -> int:
        return _files.stat_size(path)

    def list_dir(self, path: Any) -> list[Path]:
        return _files.list_dir(path)

    def glob(self, directory: Any, pattern: str) -> list[Path]:
        return _files.glob(directory, pattern)

    def rglob_files(self, directory: Any, pattern: str) -> list[Path]:
        return _files.rglob_files(directory, pattern)

    def read_text(self, path: Any, *, encoding: str = "utf-8",
                  errors: str = "strict") -> str:
        return _files.read_text(path, encoding=encoding, errors=errors)

    def read_bytes(self, path: Any) -> bytes:
        return _files.read_bytes(path)

    def write_text(self, path: Any, text: str, *, encoding: str = "utf-8",
                   newline: str | None = None) -> None:
        return _files.write_text(path, text, encoding=encoding, newline=newline)

    def mkdir(self, path: Any) -> None:
        return _files.mkdir(path)

    def copy(self, src: Any, dst: Any) -> None:
        return _files.copy(src, dst)

    def replace(self, src: Any, dst: Any) -> None:
        return _files.replace(src, dst)

    def save_config(self, config: Any) -> None:
        return _files.save_config(config)

    def source_dirs(self, config: Any) -> list[Path]:
        return _files.source_dirs(config)

    def find_file(self, config: Any, name: str) -> Path | None:
        return _files.find_file(config, name)

    def find_plugin(self, config: Any) -> Path | None:
        return _files.find_plugin(config)

    def extract_zip_with_backup(self, source: Any, dest: Any) -> list[str]:
        return _files.extract_zip_with_backup(source, dest)

    def is_within(self, root: Any, target: Any) -> bool:
        return _paths.is_within(root, target)

    def same_dir(self, a: Any, b: Any) -> bool:
        return _paths.same_dir(a, b)

    def relative_to(self, path: Any, root: Any) -> Path:
        return _paths.relative_to(path, root)

    def project_root(self) -> Path:
        return _paths.project_root()

    def game_dir(self, config: Any, *, allow_scan: bool = True,
                 prefer_actual: bool = False) -> Path | None:
        return _paths.game_dir(config, allow_scan=allow_scan, prefer_actual=prefer_actual)

    def auto_detect_game_dir(self, *, refresh: bool = True) -> str | None:
        return _paths.auto_detect_game_dir(refresh=refresh)


class IniAdapter:
    """ini / preset 文本原语。"""

    def set_key(self, text: str, section: str, key: str, value: str) -> tuple[str, bool]:
        return _ini.set_key(text, section, key, value)

    def merge_line(self, body: str, key: str, required: list[str], *,
                   front: bool = False) -> str:
        return _ini.merge_line(body, key, required, front=front)

    def effect_relative_path(self, shaders_root: Any, file_name: str) -> str:
        return _ini.effect_relative_path(shaders_root, file_name)

    def ensure_mv_provider(self, text: str) -> tuple[str, bool]:
        return _ini.ensure_mv_provider(text)

    def ensure_chinese_language(self, text: str) -> tuple[str, bool]:
        return _ini.ensure_chinese_language(text)

    def set_nr_uplift(self, text: str, want: str) -> tuple[str, bool]:
        return _ini.set_nr_uplift(text, want)

    def ensure_prevent_unloading(self, text: str) -> tuple[str, bool]:
        return _ini.ensure_prevent_unloading(text)

    def rewrite_paths(self, text: str, dlss5: Any) -> str:
        return _ini.rewrite_paths(text, dlss5)

    def rebuild(self, config: Any, current: str) -> str:
        return _ini.rebuild(config, current)


class PeAdapter:
    """PE 导入表探测。"""

    def has_import(self, path: Any, name: str) -> bool | None:
        return _pe.imports_name(path, name)


class RegistryAdapter:
    """本机系统组件的既成事实。"""

    def vc_runtime_versions(self) -> dict[str, dict[str, Any]]:
        return _runtime.vc_runtime_versions()

    def version_tuple(self, text: str) -> tuple[int, ...]:
        return _runtime.version_tuple(text)


class PackagesAdapter:
    """随包 / 可下载清单。"""

    def downloadable_names(self) -> set[str]:
        return _packages.downloadable_names()

    def component_key_for_file(self, name: str) -> str | None:
        return _packages.component_key_for_file(name)

    def install_component(self, config: Any, key: str, *,
                          log: Callable[[str], None] | None = None) -> Any:
        return _packages.install_component(config, key, log=log)


class ComponentsAdapter:
    """**跨域状态**：其它领域门面的薄面。"""

    # ── 版本形态 ────────────────────────────────────────────────────────
    def is_lite(self) -> bool:
        return _edition.is_lite()

    # ── 随包资产 ────────────────────────────────────────────────────────
    def manifest_entries(self, config: Any) -> list[Any]:
        return _runtime_assets.manifest_entries(config)

    def ensure_assets(self, config: Any, *, progress: Callable[[str, int, int], None],
                      log: Callable[[str], None] | None = None) -> list[Any]:
        return _runtime_assets.ensure_all(config, progress=progress, log=log)

    def baseline_mismatches(self, config: Any, *, check_hash: bool) -> list[dict[str, Any]]:
        return _runtime_assets.baseline_mismatches(config, check_hash=check_hash)

    def repair_mismatched(self, config: Any, items: list[dict[str, Any]], *,
                          log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _runtime_assets.repair_mismatched(config, items, log=log)

    def retire_stale_nr_addons(self, config: Any, *,
                               log: Callable[[str], None] | None = None) -> list[str]:
        return _runtime_assets.retire_stale_nr_addons(config, log=log)

    def dlssnr_target(self) -> str:
        return _runtime_assets.DLSSNR_TARGET

    def select_dlssnr_variant(self, config: Any, *, rescan: bool = False) -> Any:
        return _runtime_assets.select_dlssnr_variant(config, rescan=rescan)

    def ensure_dlssnr(self, config: Any, *, log: Callable[[str], None] | None = None,
                      force: bool = False, rescan: bool = False) -> Any:
        return _runtime_assets.ensure_dlssnr(config, log=log, force=force, rescan=rescan)

    def dll_architectures(self, path: Any) -> set[int]:
        return _runtime_assets.dll_architectures(path)

    def rabbitfx_ensure_bundled(self, config: Any, *,
                                log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _rabbitfx.ensure_bundled(config, log=log)

    # ── ReShade 第三方探测 ─────────────────────────────────────────────
    def looks_like_reshade_dll(self, path: Any) -> bool:
        return _reshade_integration._looks_like_reshade_dll(path)

    def firstperson_camera_wanted(self, config: Any) -> bool:
        return _reshade_integration.firstperson_camera_wanted(config)

    def optiscaler_present(self, game_dir: Any) -> dict[str, Any]:
        return _reshade_integration.optiscaler_present(game_dir)

    def native_dlss_present(self, game_dir: Any) -> dict[str, Any]:
        return _reshade_integration.native_dlss_present(game_dir)

    def detect_render_api(self, game_dir: Any) -> str:
        return _reshade_integration.detect_render_api(game_dir)

    def panel_status(self, config: Any) -> dict[str, Any]:
        return _reshade_integration.panel_status(config)

    def deploy_panel(self, config: Any, controller_dir: Any, *,
                     log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _reshade_integration.deploy_panel(config, controller_dir, log=log)

    def overlay_html_path(self) -> Path:
        return _overlay_host.overlay_html_path()

    def looks_like_loader_proxy(self, path: Any) -> bool:
        return _reshade_integration.looks_like_loader_proxy(path)

    # ── 本机设备 ────────────────────────────────────────────────────────
    def dlss5_supported(self) -> tuple[bool, str, str]:
        return _deviceinfo.dlss5_supported()

    def device_info(self) -> dict[str, Any]:
        return _deviceinfo.collect()

    def best_rtx_sm(self) -> int | None:
        return _deviceinfo.best_rtx_sm()

    # ── 启动链的组件开关 ───────────────────────────────────────────────
    def set_component_addons(self, config: Any, name: str, enabled: bool) -> None:
        return _launcher.set_component_addons(config, name, enabled)

    def configure_dlss5_injection(self, config: Any, *, enabled: bool) -> None:
        return _launcher.configure_dlss5_injection(config, enabled=enabled)

    def feed_addon_status(self, config: Any) -> dict[str, Any]:
        return _launcher.feed_addon_status(config)

    def set_feed_addon_enabled(self, config: Any, enabled: bool, *,
                               log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _launcher.set_feed_addon_enabled(config, enabled, log=log)

    def realign_component_addons(self, config: Any, *,
                                 log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _launcher.realign_component_addons(config, log=log)

    def resolve_hotkey_takeover(self, config: Any, controller_dir: Any, *,
                                log: Callable[[str], None] | None = None) -> Any:
        return _launcher.resolve_hotkey_takeover(config, controller_dir, log=log)

    # ── 游戏目录净化与原版基线 ─────────────────────────────────────────
    def quarantine_injector(self, config: Any, *,
                            log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _game_clean.quarantine_injector(config, log=log)

    def game_original_status(self, config: Any) -> dict[str, Any]:
        return _game_original.status(config)

    def game_original_purge(self, config: Any, *,
                            log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _game_original.purge_legacy_backup(config, log=log)

    # ── NR 自动补开 ────────────────────────────────────────────────────
    def reshade_log_path(self, config: Any) -> Path:
        return _nr_autostart.reshade_log_path(config)

    # ── 受管组件 ────────────────────────────────────────────────────────
    def poser_status(self, config: Any, *, include_web: bool = False) -> dict[str, Any]:
        return _poser.status(config, include_web=include_web)

    def poser_set_enabled(self, config: Any, enabled: bool, *,
                          log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _poser.set_enabled(config, enabled, log=log)

    def poser_ensure_injection(self, config: Any, *,
                               log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _poser.ensure_injection(config, log=log)

    def eff_status(self, config: Any) -> dict[str, Any]:
        return _eff.status(config)

    def eff_set_enabled(self, config: Any, enabled: bool, *,
                        log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _eff.set_enabled(config, enabled, log=log)

    def eff_ensure_injection(self, config: Any, *,
                             log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _eff.ensure_injection(config, log=log)

    def proxy_names(self) -> tuple[str, ...]:
        return _secondary_motion.PROXY_NAMES

    def proxy_max_size(self) -> int:
        return _secondary_motion.PROXY_MAX_SIZE

    def secondary_motion_status(self, config: Any) -> dict[str, Any]:
        return _secondary_motion.status(config)

    def secondary_motion_describe(self, config: Any) -> dict[str, Any]:
        return _secondary_motion.describe(config)

    def secondary_motion_remove(self, config: Any, *,
                                log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _secondary_motion.remove_injection(config, log=log)

    def secondary_motion_ensure(self, config: Any, *,
                                log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _secondary_motion.ensure_injection(config, log=log)

    def secondary_motion_inject_once(self, config: Any, *,
                                     log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _secondary_motion.inject_once(config, log=log)

    def touch_mod_ensure_in_library(self, config: Any, *,
                                    log: Callable[[str], None] | None = None) -> dict[str, Any]:
        return _core.ensure_touch_mod_in_library(config, log=log)

    def touch_mod_status(self, config: Any) -> dict[str, Any]:
        return _core.touch_mod_status(config)

    # ── Mod 库与激活 ────────────────────────────────────────────────────
    def scan_library(self, config: Any) -> list[Any]:
        return _core.scan_library(config.library_path, config.staging_mods_path)

    def safe_name(self, name: str) -> str:
        return _core.safe_name(name)

    def infer_kind_and_group(self, names: list[str],
                             mapping: dict[str, Any]) -> tuple[str, str]:
        return _core.infer_kind_and_group(names, mapping)

    def find_unbalanced_asm_inis(self, path: Any, *,
                                 limit: int = 8) -> list[dict[str, Any]]:
        return _core.find_unbalanced_asm_inis(path, limit=limit)

    def ini_asm_if_unbalanced(self, path: Any) -> dict[str, Any] | None:
        return _core.ini_asm_if_unbalanced(path)

    def stage_and_prepare(self, config: Any, *, selected_ids: list[str],
                          hotkey_takeover: Any, allow_same_character: bool,
                          prefer_internal_dependencies: bool) -> Any:
        return _activation.stage_and_prepare(
            config.library_path, config.staging_mods_path, config.runtime_path,
            selected_ids=selected_ids, hotkey_takeover=hotkey_takeover,
            allow_same_character=allow_same_character,
            prefer_internal_dependencies=prefer_internal_dependencies,
            eff_mods_dir=_eff.mods_dir(config),
            eff_enabled=bool(getattr(config, "eff_injection", True)))

    def conflict_pair_proven(self, config: Any, first: str, second: str) -> bool:
        return _crashwatch.conflict_pair_proven(config, first, second)


class ObserveAdapter:
    """留痕：只记事实与时间。"""

    def now_stamp(self) -> str:
        return _runtime.now_stamp()

    def record_mod_conflicts(self, config: Any, *, ok: bool, detail: str,
                             conflicts: list[str], groups: list[dict[str, Any]],
                             mods: list[str]) -> None:
        return _diagnostics.record_mod_conflicts(
            config, ok=ok, detail=detail, conflicts=conflicts, groups=groups, mods=mods)


__all__ = [
    "ComponentsAdapter", "FilesAdapter", "IniAdapter", "ObserveAdapter",
    "PackagesAdapter", "PeAdapter", "RegistryAdapter", "SelfCheckPorts",
    "build_ports",
]
