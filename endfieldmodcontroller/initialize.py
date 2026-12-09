# SPDX-License-Identifier: AGPL-3.0-only
r"""启动前初始化自检**门面**：调用方与测试按 `initialize.X` 取用。

分层（2026-12 卡 #26）：
* **顺序** —— `usecases/selfcheck/orchestrate.py`（唯一一份 `ensure_all` 的步骤表）；
* **判断** —— `usecases/selfcheck/*.py`（每项自检一个模块：这次要不要修、修完怎么说）；
* **怎么动手** —— `selfcheck/`（文件 / 解压 / ini / PE / 运行库版本 / 可下载清单 / 路径定位）；
* **端口与组合根** —— `usecases/selfcheck/ports.py` + `adapters/selfcheck_ports.py`；
  本文件里的每个 wrapper 都真的注入了 `_build_ports()`。

⚠️ 为什么还留这么多 `_check_*` 名字：全库 23 个模块、10+ 个测试文件按旧名取用
（`initialize._check_dlss5_preset(config, report, log)` 这种三参数调用到处都是）。
名字与签名漂移会变成运行时 `AttributeError` / `TypeError`，所以这里保持**同名同签名**，
实现住在两个子包里。

本文件原来的说明（仍然成立）：
XXMI 负责的部分（进程启动时把 d3d12.dll / d3d11.dll 注入进去、EFMI 加载 Mods）不在
这里检查——那由 XXMI 的注入库配置决定，本模块只保证「配置文件写对了」。

这里检查的是文件层面的初始化，缺什么补什么，来源优先级：

    1. config.dlss5_source_dir（显式配置的素材目录）
    2. 自动探测的素材目录（D:\zmdmod\DLSS5、D:\zmdmod\终末地 下的 dlss5 素材）
    3. runtime\backups 下的历史备份
    4. 内置 runtime\dlss5 里的同类文件

任何一项补不了都会在报告里标成 manual，提示人工处理，而不会让启动静默失败。
"""
from __future__ import annotations

from typing import Any, Callable

from .adapters.selfcheck_ports import build_ports as _build_ports
from .selfcheck import files as _files
from .selfcheck import ini as _ini
from .selfcheck import packages as _packages
from .selfcheck import pe as _pe
from .selfcheck import runtime as _runtime
# ── 纯数据（第三方布局与官方文案）：原样 re-export，测试按旧名取用 ──────────
from .selfcheck.constants import (  # noqa: F401
    BUILTIN_RESHADE_INI_BASE,
    DLSS5_FEED_EFFECT,
    DLSS5_MV_PROVIDER_LAUNCHPAD,
    DLSS5_PLUGIN_GLOBS,
    DLSS5_PRESET_EFFECT_ORDER,
    DLSS5_PRESET_TECHNIQUES,
    DLSS5_PROVIDER_EFFECT,
    DLSS5_REQUIRED_FILES,
    DLSS5_SHADER_FILES,
    ENHANCER_SECTION,
    FIRSTPERSON_DEFAULT_SECTION,
    FIRSTPERSON_LANGUAGE_EN,
    FIRSTPERSON_LANGUAGE_ZH,
    GAME_LIBS,
    GAME_LIBS_OPTIONAL,
    MOD_CONFLICT_IGNORE_NAMES,
    NRSTYLE_BAD_VALUE,
    NRSTYLE_SECTION,
    NR_KEY,
    NR_SECTION,
    VC_RUNTIME_DLLS,
    VC_RUNTIME_MIN,
    VC_RUNTIME_URL,
    _RES_ID_PATTERNS,
)
from .usecases.selfcheck import assets as _uc_assets
from .usecases.selfcheck import components as _uc_components
from .usecases.selfcheck import dlss5_feed as _uc_feed
from .usecases.selfcheck import dlss5_files as _uc_dlss5_files
from .usecases.selfcheck import dlss5_preset as _uc_preset
from .usecases.selfcheck import dlss5_runtime as _uc_dlss5_runtime
from .usecases.selfcheck import game_dir as _uc_game_dir
from .usecases.selfcheck import mods as _uc_mods
from .usecases.selfcheck import orchestrate as _uc_orchestrate
from .usecases.selfcheck import panel as _uc_panel
from .usecases.selfcheck import reshade_ini as _uc_reshade_ini
from .usecases.selfcheck import runtime_libs as _uc_runtime_libs
from .usecases.selfcheck import staging as _uc_staging
from .usecases.selfcheck.report import Report  # noqa: F401


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


# ── 接口层原语（名字沿用拆包前，测试与调用方按旧名取用）─────────────────────
_downloadable_names = _packages.downloadable_names
_component_key_for_file = _packages.component_key_for_file
source_dirs = _files.source_dirs
_find_file = _files.find_file
_find_plugin = _files.find_plugin
_extractall_with_backup = _files.extractall_with_backup
_pe_imports_name_bytes = _pe.imports_name_bytes
_pe_imports_name = _pe.imports_name
_set_ini_key = _ini.set_key
_merge_preset_line = _ini.merge_line
_effect_relative_path = _ini.effect_relative_path
_ensure_mv_provider = _ini.ensure_mv_provider
_ensure_chinese_language = _ini.ensure_chinese_language
_default_path_for = _ini.default_path_for
_rebuild_ini = _ini.rebuild
_version_tuple = _runtime.version_tuple
_vc_runtime_versions = _runtime.vc_runtime_versions
_jiggle_corrupt_detail = _uc_components.jiggle_corrupt_detail
_jiggle_detail = _uc_components.jiggle_detail


# ── 领域入口（需要端口，所以在这里注入）────────────────────────────────────
def _mod_resource_hashes(mod_dir: Any, limit_files: int = 40) -> set[str]:
    r"""一个 Mod 实际覆盖的游戏资源标识（判定在 `usecases/selfcheck/mods.py`）。"""
    return _uc_mods.resource_ids(_build_ports(), mod_dir, limit_files=limit_files)


def _mod_conflict_summary(config: Any, mods_dir: Any,
                          names: list[str]) -> list[dict[str, Any]]:
    """按「实际覆盖的资源标识相交」判定冲突（规则在 `usecases/selfcheck/mods.py`）。"""
    return _uc_mods.conflict_summary(_build_ports(), config, mods_dir, names)


def _staging_broken_inis(mods_dir: Any) -> list[dict]:
    r"""staging 里"被旧版误删了汇编 `endif`"的 ini（判定在 `usecases/selfcheck/staging.py`）。"""
    return _uc_staging.broken_inis(_build_ports(), mods_dir)


def _library_sources_broken(config: Any, broken: list[dict]) -> list[dict]:
    """把 staging 里的坏 ini 映射回库里的源文件（判定在 `usecases/selfcheck/staging.py`）。"""
    return _uc_staging.library_sources_broken(_build_ports(), config, broken)


def vc_runtime_outdated(found: dict[str, dict[str, Any]]) -> bool:
    r"""三个运行库都在、但最低的那个低于 `VC_RUNTIME_MIN` ⇒ True。"""
    return _uc_runtime_libs.vc_runtime_outdated(_build_ports(), found)


vc_runtime_summary = _uc_runtime_libs.vc_runtime_summary


# ── 各项自检（同名同签名；顺序与判断都在 usecases/selfcheck/）────────────────
def _check_bundled_assets(config: Any, report: Report,
                          log: Callable[[str], None] | None) -> None:
    """随包分发的二进制资产：缺失时从压缩分卷展开（判定在 `usecases/selfcheck/assets.py`）。"""
    return _uc_assets.check_bundled_assets(_build_ports(), config, report, log)


def _check_dlss5_dir(config: Any, report: Report,
                     log: Callable[[str], None] | None) -> None:
    """DLSS5 目录里该有的文件（判定在 `usecases/selfcheck/dlss5_files.py`）。"""
    return _uc_dlss5_files.check_dlss5_dir(_build_ports(), config, report, log)


def _check_dlss5_shaders(config: Any, report: Report,
                         log: Callable[[str], None] | None) -> None:
    """DLSS5 的 shader 与 Textures 依赖（判定在 `usecases/selfcheck/dlss5_files.py`）。"""
    return _uc_dlss5_files.check_dlss5_shaders(_build_ports(), config, report, log)


def _check_dlss5_preset(config: Any, report: Report,
                        log: Callable[[str], None] | None) -> None:
    """DLSS5 的 ReShade preset（判定在 `usecases/selfcheck/dlss5_preset.py`）。"""
    return _uc_preset.check_dlss5_preset(_build_ports(), config, report, log)


def _check_dlss5_gpu_support(config: Any, report: Report,
                             log: Callable[[str], None] | None) -> None:
    """按显卡支持范围决定 DLSS5 能不能用（判定在 `usecases/selfcheck/dlss5_runtime.py`）。"""
    return _uc_dlss5_runtime.check_dlss5_gpu_support(_build_ports(), config, report, log)


def _check_dlssnr_arch(config: Any, report: Report,
                       log: Callable[[str], None] | None) -> None:
    """运行库架构与本机显卡是否匹配（判定在 `usecases/selfcheck/dlss5_runtime.py`）。"""
    return _uc_dlss5_runtime.check_dlssnr_arch(_build_ports(), config, report, log)


def _check_dlss5_ngx_consumer(config: Any, report: Report,
                              log: Callable[[str], None] | None) -> None:
    """有没有第三方在截获 NGX（判定在 `usecases/selfcheck/dlss5_runtime.py`）。"""
    return _uc_dlss5_runtime.check_dlss5_ngx_consumer(_build_ports(), config, report, log)


def _check_dlss5_nr_binding(config: Any, report: Report,
                            log: Callable[[str], None] | None) -> None:
    """上次进游戏时 NR 绑上没有（判定在 `usecases/selfcheck/dlss5_runtime.py`）。"""
    return _uc_dlss5_runtime.check_dlss5_nr_binding(_build_ports(), config, report, log)


def _check_dlss5_feed_redundant(config: Any, report: Report,
                                log: Callable[[str], None] | None) -> None:
    """游戏自带 DLSS 时喂帧组件是否多余（判定在 `usecases/selfcheck/dlss5_feed.py`）。"""
    return _uc_feed.check_dlss5_feed_redundant(_build_ports(), config, report, log)


def _check_dlss5_nrstyle(config: Any, report: Report,
                         log: Callable[[str], None] | None) -> None:
    """`NRStyle` 只读报告（判定在 `usecases/selfcheck/dlss5_feed.py`）。"""
    return _uc_feed.check_dlss5_nrstyle(_build_ports(), config, report, log)


def _check_reshade_ini(config: Any, report: Report,
                       log: Callable[[str], None] | None) -> None:
    """ReShade.ini 的缺项重建 / 路径 / 中文（判定在 `usecases/selfcheck/reshade_ini.py`）。"""
    return _uc_reshade_ini.check_reshade_ini(_build_ports(), config, report, log)


def _check_defer_nr_until_camera_hook(config: Any, report: Report,
                                      log: Callable[[str], None] | None) -> None:
    """把 NR 压到相机 hook 之后（判定在 `usecases/selfcheck/reshade_ini.py`）。"""
    return _uc_reshade_ini.check_defer_nr_until_camera_hook(_build_ports(), config, report, log)


def _check_vc_runtime(config: Any, report: Report,
                      log: Callable[[str], None] | None) -> None:
    """VC++ 运行库在位吗、版本够不够（判定在 `usecases/selfcheck/runtime_libs.py`）。"""
    return _uc_runtime_libs.check_vc_runtime(_build_ports(), config, report, log)


def _check_game_libs(config: Any, report: Report,
                     log: Callable[[str], None] | None) -> None:
    """游戏目录的 DLSS 运行库（判定在 `usecases/selfcheck/runtime_libs.py`）。"""
    return _uc_runtime_libs.check_game_libs(_build_ports(), config, report, log)


def _check_panel_hotkey_conflicts(config: Any, report: Report,
                                  log: Callable[[str], None] | None) -> None:
    """面板按键链路与旧协议键位（判定在 `usecases/selfcheck/panel.py`）。"""
    return _uc_panel.check_panel_hotkey_conflicts(_build_ports(), config, report, log)


def _check_panel_protocol_lint(config: Any, report: Report,
                               log: Callable[[str], None] | None) -> None:
    """面板协议语法体检（判定在 `usecases/selfcheck/panel.py`）。"""
    return _uc_panel.check_panel_protocol_lint(_build_ports(), config, report, log)


def _check_hotkey_panel(config: Any, report: Report,
                        log: Callable[[str], None] | None) -> None:
    """统一面板是否就位（判定在 `usecases/selfcheck/panel.py`）。"""
    return _uc_panel.check_hotkey_panel(_build_ports(), config, report, log)


def _check_mod_conflicts(config: Any, report: Report,
                         log: Callable[[str], None] | None) -> None:
    """Mod 冲突汇总（判定在 `usecases/selfcheck/mods.py`）。"""
    return _uc_mods.check_mod_conflicts(_build_ports(), config, report, log)


def _check_staging(config: Any, report: Report,
                   log: Callable[[str], None] | None) -> None:
    """staging 与库源完整性（判定在 `usecases/selfcheck/staging.py`）。"""
    return _uc_staging.check_staging(_build_ports(), config, report, log)


def _check_controller(config: Any, report: Report,
                      log: Callable[[str], None] | None) -> None:
    """控制器产物是否就位（判定在 `usecases/selfcheck/components.py`）。"""
    return _uc_components.check_controller(_build_ports(), config, report, log)


def _check_poser(config: Any, report: Report,
                 log: Callable[[str], None] | None) -> None:
    """Endfield Poser 状态（判定在 `usecases/selfcheck/components.py`）。"""
    return _uc_components.check_poser(_build_ports(), config, report, log)


def _check_secondary_motion(config: Any, report: Report,
                            log: Callable[[str], None] | None) -> None:
    """乳摇注入状态（判定在 `usecases/selfcheck/components.py`）。"""
    return _uc_components.check_secondary_motion(_build_ports(), config, report, log)


def _check_jiggle_efmi(config: Any, report: Report,
                       log: Callable[[str], None] | None) -> None:
    """EndfieldJiggle 状态（判定在 `usecases/selfcheck/components.py`）。"""
    return _uc_components.check_jiggle_efmi(_build_ports(), config, report, log)


def _check_game_path(config: Any, report: Report,
                     log: Callable[[str], None] | None) -> None:
    """游戏本体路径自愈（判定在 `usecases/selfcheck/game_dir.py`）。"""
    return _uc_game_dir.check_game_path(_build_ports(), config, report, log)


def _check_proxy_backups(config: Any, report: Report,
                         log: Callable[[str], None] | None) -> None:
    """loader proxy 的原版备份（判定在 `usecases/selfcheck/game_dir.py`）。"""
    return _uc_game_dir.check_proxy_backups(_build_ports(), config, report, log)


def _check_system_modules_not_hijacked(config: Any, report: Report,
                                       log: Callable[[str], None] | None) -> None:
    """系统模块有没有被 loader proxy 顶替（判定在 `usecases/selfcheck/game_dir.py`）。"""
    return _uc_game_dir.check_system_modules_not_hijacked(_build_ports(), config, report, log)


def _check_bundled_versions(config: Any, report: Report,
                            log: Callable[[str], None] | None) -> None:
    """随包组件基线校验与自动修复（判定在 `usecases/selfcheck/assets.py`）。"""
    return _uc_assets.check_bundled_versions(_build_ports(), config, report, log)


def ensure_all(config: Any, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """逐项校验 + 补齐，返回完整报告（**顺序只写在 `usecases/selfcheck/orchestrate.py`**）。"""
    return _uc_orchestrate.ensure_all(_build_ports(), config, log)


__all__ = [
    "BUILTIN_RESHADE_INI_BASE", "DLSS5_FEED_EFFECT", "DLSS5_MV_PROVIDER_LAUNCHPAD",
    "DLSS5_PLUGIN_GLOBS", "DLSS5_PRESET_EFFECT_ORDER", "DLSS5_PRESET_TECHNIQUES",
    "DLSS5_PROVIDER_EFFECT", "DLSS5_REQUIRED_FILES", "DLSS5_SHADER_FILES",
    "ENHANCER_SECTION", "FIRSTPERSON_DEFAULT_SECTION", "FIRSTPERSON_LANGUAGE_EN",
    "FIRSTPERSON_LANGUAGE_ZH", "GAME_LIBS", "GAME_LIBS_OPTIONAL",
    "MOD_CONFLICT_IGNORE_NAMES", "NRSTYLE_BAD_VALUE", "NRSTYLE_SECTION", "NR_KEY",
    "NR_SECTION", "Report", "VC_RUNTIME_DLLS", "VC_RUNTIME_MIN", "VC_RUNTIME_URL",
    "_RES_ID_PATTERNS", "_check_bundled_assets", "_check_bundled_versions",
    "_check_controller", "_check_defer_nr_until_camera_hook", "_check_dlss5_dir",
    "_check_dlss5_feed_redundant", "_check_dlss5_gpu_support", "_check_dlss5_ngx_consumer",
    "_check_dlss5_nr_binding", "_check_dlss5_nrstyle", "_check_dlss5_preset",
    "_check_dlss5_shaders", "_check_dlssnr_arch", "_check_game_libs", "_check_game_path",
    "_check_hotkey_panel", "_check_jiggle_efmi", "_check_mod_conflicts",
    "_check_panel_hotkey_conflicts", "_check_panel_protocol_lint", "_check_poser",
    "_check_proxy_backups", "_check_reshade_ini", "_check_secondary_motion",
    "_check_staging", "_check_system_modules_not_hijacked", "_check_vc_runtime",
    "_component_key_for_file", "_default_path_for", "_downloadable_names",
    "_effect_relative_path", "_ensure_chinese_language", "_ensure_mv_provider",
    "_extractall_with_backup", "_find_file", "_find_plugin", "_jiggle_corrupt_detail",
    "_jiggle_detail", "_library_sources_broken", "_log", "_merge_preset_line",
    "_mod_conflict_summary", "_mod_resource_hashes", "_pe_imports_name",
    "_pe_imports_name_bytes", "_rebuild_ini", "_set_ini_key", "_staging_broken_inis",
    "_vc_runtime_versions", "_version_tuple", "ensure_all", "source_dirs",
    "vc_runtime_outdated", "vc_runtime_summary",
]
