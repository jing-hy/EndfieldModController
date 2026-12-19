# SPDX-License-Identifier: AGPL-3.0-only
"""一键启动的端口实现：把 `usecases/ports.py` 的每个方法**薄转发**到既有实现。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要做、什么顺序，一律在 `usecases/bootstrap.py`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `launch/sequence.py` 的写法一一对应；
* **重模块保持延迟 import**：`game_clean / game_original / pso_cache / crashwatch / injecttrace`
  原来在函数内 import（避免启动期把所有重模块都拉起来），这里照旧。
* **唯一翻译**：把 `activation.LibraryGuardError` 翻成用例层的同名异常（领域能捕获、文案不变）。
"""
from __future__ import annotations

import ctypes
import os
from pathlib import Path
from typing import Any, Callable, Mapping

from .. import activation, core, dependencies, diagnostics, edition, eff, integrity, runtime_deps, reshade_integration, selfupdate
from ..config import AppConfig
from ..launch import addons as _addons
from ..launch import dlss5_targets as _dlss5_targets
from ..launch import efmi_globals as _efmi_globals
from ..launch import efmi_layout as _efmi_layout
from ..launch import importers as _importers
from ..launch import procs as _procs
from ..launch import reshade_runtime as _reshade_runtime
from ..launch import spawn as _spawn
from ..launch import state as _state
from ..launch import xxmi_config as _xxmi_config
from ..usecases.config import staging as _staging
from .config_ports import build_ports as _build_config_ports

Logger = Callable[[str], None]


def _config_layout_ports() -> Any:
    """只为了问"XXMI 配置里的 importer_folder 指向哪"而造的一组配置端口。

    ⚠️ **接口层故意不 import 用例层**（见本文件顶部设计约束）—— 但这条判据
    （"本次生效的 EFMI 是谁"）只有一份实现，就在 `usecases/config/staging.py`；
    这里与 `config.py` 的组合根同样做法：把布局闭包注进去，让它自己去问。
    注册在**函数体内**，避免模块级成环（config → adapters.config_ports → 本模块）。
    """
    from .. import config as _config_facade

    return _build_config_ports(
        builtin_xxmi_launcher=lambda root: _config_facade.builtin_xxmi_launcher(root),
        project_root=lambda: _config_facade.PROJECT_ROOT,
    )


class LaunchPorts:
    """五个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("processes", "environment", "files", "thirdparty", "observe")

    def __init__(self) -> None:
        self.processes = ProcessesAdapter()
        self.environment = EnvironmentAdapter()
        self.files = FilesAdapter()
        self.thirdparty = ThirdPartyAdapter()
        self.observe = ObserveAdapter()


def build_ports() -> LaunchPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return LaunchPorts()


class ProcessesAdapter:
    """进程查询 / 收掉挡路的进程 / 拉起 XXMI。"""

    def check_game_multi_instance(self, config: AppConfig) -> dict[str, Any]:
        return _procs.check_game_multi_instance(config)

    def xxmi_process_running(self, config: AppConfig) -> bool:
        return _procs.xxmi_process_running(config)

    def stop_gryphlink_launcher(self, config: AppConfig) -> None:
        _procs._stop_gryphlink_launcher(config)

    def stop_locked_files_processes(self, config: AppConfig) -> list[str]:
        return _procs._stop_locked_files_processes(config)

    def spawn(self, config: AppConfig, command: list[str], cwd: str,
              env: dict[str, str]) -> Any:
        return _spawn._spawn_command(config, command, cwd, env)

    def startfile(self, path: str) -> None:
        # 字面意义上的"双击"：Windows 走 shell 关联，cwd / 权限 / 环境按系统默认。
        os.startfile(path)  # type: ignore[attr-defined]


class EnvironmentAdapter:
    """进程级环境事实。"""

    def environ(self) -> Mapping[str, str]:
        return os.environ

    def is_lite(self) -> bool:
        return edition.is_lite()

    def is_frozen(self) -> bool:
        try:
            return bool(selfupdate.is_frozen())
        except Exception:  # noqa: BLE001 —— 判不出来就按源码版说
            return False

    def is_admin(self) -> bool:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())

    def os_name(self) -> str:
        return os.name


class FilesAdapter:
    """磁盘侧动作。"""

    def ensure_dirs(self, config: AppConfig) -> None:
        config.ensure_dirs()

    def validate_config(self, config: AppConfig) -> list[str]:
        return config.validate()

    def align_staging(self, config: AppConfig) -> dict[str, Any]:
        """对齐中转目录（判据在 `usecases/config/staging.py`，这里只动手）。"""
        result = _staging.align_staging(_config_layout_ports(), config)
        if result.get("changed"):
            try:
                config.save()
            except OSError as exc:  # noqa: BLE001 —— 存不下来下次启动还会再对齐一次
                result["save_error"] = str(exc)
        return result

    def controller_actions_present(self, config: AppConfig) -> bool:
        return (config.controller_dir / "actions.tsv").is_file()

    def stage_and_prepare(
        self,
        config: AppConfig,
        *,
        selected_ids: list[str],
        hotkey_takeover: bool,
        allow_same_character: bool,
        prefer_internal_dependencies: bool,
        log: Logger,
    ) -> None:
        activation.stage_and_prepare(
            config.library_path,
            config.staging_mods_path,
            config.runtime_path,
            selected_ids=selected_ids,
            hotkey_takeover=hotkey_takeover,
            allow_same_character=allow_same_character,
            prefer_internal_dependencies=prefer_internal_dependencies,
            eff_mods_dir=eff.mods_dir(config),
            eff_enabled=bool(getattr(config, "eff_injection", True)),
            log=log,
        )

    def install_missing_dependencies(self, config: AppConfig) -> list[dict[str, Any]]:
        mods = core.scan_library(config.library_path, config.staging_mods_path)
        selected = set(config.selected_mods or [])
        if selected:
            mods = [mod for mod in mods if mod.id in selected or mod.is_dependency]
        required = core.collect_required_dependency_names(mods)
        manifest = dependencies.load_manifest(config.dependency_manifest_path)
        missing = dependencies.select_missing_dependencies(manifest, config.library_path, required)
        if not missing:
            return []
        return [result.__dict__ for result in dependencies.update_all(
            missing, config.library_path, dry_run=False, enabled_only=False)]

    def update_all_dependencies(self, config: AppConfig) -> list[dict[str, Any]]:
        manifest = dependencies.load_manifest(Path(config.dependency_manifest))
        return [result.__dict__ for result in dependencies.update_all(
            manifest, config.library_path, dry_run=False)]

    def prepare_reshade_runtime(self, config: AppConfig,
                                controller_dir: Path) -> dict[str, Any]:
        return _reshade_runtime.prepare_reshade_runtime(config, controller_dir)

    def sync_effective_reshade_ini(self, config: AppConfig,
                                   log: Logger) -> dict[str, Any]:
        return _reshade_runtime.sync_effective_reshade_ini(config, log=log)


class ThirdPartyAdapter:
    """XXMI / EFMI / ReShade / 游戏目录的检测与铺设。"""

    def resolve_hotkey_takeover(self, config: AppConfig) -> bool:
        return _addons.resolve_hotkey_takeover(config, config.controller_dir)

    def ensure_builtin_runtime(self, config: AppConfig,
                               progress: Callable[[int, int, str, str], None]) -> list[Any]:
        return runtime_deps.ensure_all(config, progress=progress)

    def detect_game_dir(self, config: AppConfig) -> Path | None:
        return reshade_integration.detect_game_dir(config)

    def detect_existing_reshade(self, config: AppConfig) -> dict[str, Any] | None:
        return reshade_integration.detect_existing_reshade(config)

    def ensure_injections(self, config: AppConfig) -> dict[str, Any]:
        return _importers.ensure_injections(config)

    def ensure_efmi_early_includes(self, config: AppConfig) -> bool:
        """EFMI 的 `skip_early_includes_load` 纠正（判据与动作都在这里，领域只管记日志）。

        ⚠️ 这里要的是 **EFMI 自己的 `d3dx.ini`**，所以直接取 `config.efmi_dir`。
        不把 `skip_early_includes_load` 改回 0，`[Key*]` 段就不会在初始化阶段注册，
        **所有按键（Mod 自带的、我们面板发的）一律收不到**。
        """
        # ⚠️ 2026-12-13：**必须是"本次真正生效的那个 EFMI"**，不能只按启动器上溯
        #    （`config.efmi_dir` 只认 `<XXMI>\\EFMI\\`，认不出 `importer_folder` 指到
        #    XXMI 树外的独立 EFMI，例如 `D:\XXMI` + `D:\EFMI`）。认错的后果是补丁
        #    打在内置那份上、而游戏跑的是外部那份 ⇒ `[Key*]` 不注册、**所有按键不生效**。
        efmi_dir = _staging.effective_efmi_dir(_config_layout_ports(), config)
        efmi_d3dx = (efmi_dir / "d3dx.ini") if efmi_dir else None
        if not efmi_d3dx or not efmi_d3dx.is_file():
            return False
        if not _efmi_layout._has_efmi_core_config(efmi_d3dx):
            return False
        return bool(_efmi_globals.ensure_efmi_early_includes(efmi_d3dx))

    def check_integrity(self, config: AppConfig) -> dict[str, Any]:
        return integrity.check_integrity(config)

    def repair_integrity(self, config: AppConfig, log: Logger) -> dict[str, Any]:
        return integrity.repair_integrity(config, log=log)

    def configure_dlss5_injection(self, config: AppConfig, enabled: bool) -> Any:
        return _dlss5_targets.configure_dlss5_injection(config, enabled=enabled)

    def apply_minimal_injection(self, config: AppConfig, log: Logger) -> Any:
        return _addons.apply_minimal_injection(config, log=log)

    def set_component_addons(self, config: AppConfig, component: str, enabled: bool) -> Any:
        return _addons.set_component_addons(config, component, enabled)

    def preflight_baseline(self, config: AppConfig, log: Logger) -> dict[str, Any]:
        from .. import game_original

        return game_original.preflight(config, log=log)

    def check_and_clean_pso(self, log: Logger) -> dict[str, Any]:
        from .. import pso_cache

        return pso_cache.check_and_clean(log=log)

    def auto_clean_before_launch(self, config: AppConfig, log: Logger) -> dict[str, Any]:
        from .. import game_clean

        return game_clean.auto_clean_before_launch(config, log=log)

    def injection_snapshot(self, config: AppConfig) -> set[str]:
        from .. import game_clean

        return game_clean.injection_snapshot(config)

    def ensure_touch_mod_in_library(self, config: AppConfig, log: Logger) -> dict[str, Any]:
        # 触摸形变 Mod 已并入库领域（usecases/library/touch_mod.py），这里只转发门面。
        return core.ensure_touch_mod_in_library(config, log=log)

    def import_manual_mods(self, config: AppConfig, log: Logger) -> dict[str, Any]:
        # "不要动用户的 Mod 库"（硬规则）与普通失败要分开报，但**异常类型不出接口层** ——
        # 所以在这一层折成 ok/guard/error 三个字段，由用例决定写哪条日志。
        try:
            result = activation.import_manual_mods(config, log=log)
        except activation.LibraryGuardError as exc:
            return {"ok": False, "guard": True, "error": str(exc), "result": {}}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "guard": False, "error": str(exc), "result": {}}
        return {"ok": True, "guard": False, "error": "", "result": result}

    def deploy_panel(self, config: AppConfig, controller_dir: Path, log: Logger) -> Any:
        return reshade_integration.deploy_panel(config, controller_dir, log=log)

    def ensure_xxmi_available(self, config: AppConfig) -> dict[str, Any]:
        return _xxmi_config.ensure_xxmi_available(config)

    def ensure_xxmi_game_folder(self, config: AppConfig, log: Logger) -> dict[str, Any]:
        return _xxmi_config.ensure_xxmi_game_folder(config, log=log)

    def usable_launcher(self, config: AppConfig) -> Path | None:
        launcher = config.xxmi_launcher_path
        if launcher is None or not launcher.is_file():
            return None
        return launcher

    def xxmi_command(self, config: AppConfig, *, nogui: bool) -> list[str]:
        return core.build_xxmi_launch_command(
            config.xxmi_launcher_path, config.game_exe_path, nogui=nogui)


class ObserveAdapter:
    """观测出口。"""

    def log(self, config: AppConfig, message: str) -> None:
        _state._append_log(config, message)

    def set_stage(self, text: str) -> None:
        _state.set_launch_stage(text)

    def begin_launch(self, config: AppConfig, mode: str, game_dir: Path | None) -> None:
        diagnostics.begin_launch(config, mode, game_dir=game_dir)

    def log_runtime_snapshot(self, config: AppConfig, game_dir: Path | None) -> None:
        diagnostics.log_runtime_snapshot(config, game_dir=game_dir)

    def record_injection_timeline(self, config: AppConfig, phase: str) -> None:
        from .. import injecttrace

        injecttrace.record(config, phase=phase,
                           log=lambda message: _state._append_log(config, message))

    def start_process_monitor(self, config: AppConfig, game_dir: Path | None,
                              timeout: float) -> None:
        diagnostics.start_process_monitor(config, game_dir=game_dir, timeout=timeout)

    def start_secondary_motion_injection(self, config: AppConfig,
                                         log: Callable[[str], None]) -> None:
        from .. import secondary_motion

        secondary_motion.start_injection(config, log=log)

    def start_crash_watch(self, config: AppConfig, log: Logger) -> None:
        from .. import crashwatch

        crashwatch.start_watch(config, log=log)