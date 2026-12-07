# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录里那份 ReShade 的**集成门面**：部署、探测、安全模式、注入审计。

这里是 30 多个调用点与 12 个测试文件按名字取用的**旧入口**：名字一漂就变成运行时
AttributeError，所以本文件只做三件事 —— **re-export、注入端口、把旧签名对齐**。

分层（2026-12-07 v2 重构 · 卡「ReShade 部署与探测」）：

    usecases/reshade/     顺序与判断（能不能用 / 装哪个 / 怎么还回去）
            ↓ 只依赖
    usecases/reshade/ports.py   端口（Protocol）
            ↑ 实现
    reshade/              怎么动手（文件 / 布局 / 常量）
    adapters/reshade_ports.py   薄转发，零判断
    本文件                组合根：注入端口，其余全是转发

⚠️ `built_addon_path` 是**接口层原语**（找随包 addon），不是编排 wrapper；
`_build_ports()` 注入的也是它 —— 测试按本模块属性打桩时才能生效
（否则"面板装好了"是假的，见 `tests/reshade-dlss/test_reshade_integration.py`）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .adapters.reshade_ports import build_ports as _build_ports
from .reshade import layout as _layout
from .reshade.constants import (  # noqa: F401
    ADDON_NAME,
    CONFLICTING_ADDON_NAMES,
    D3D12_SWAP_MANIFEST_NAME,
    GAME_EXE_PATH_RE,
    GAME_INJECTION_ARTIFACTS,
    GAME_INJECTION_MANIFEST,
    GAME_INJECTION_SCAN_DIRS,
    GLOBAL_RESHADE_MANIFEST_NAME,
    INJECTOR_DATA_NAMES,
    LEGACY_ADDON_NAMES,
    LOADER_PROXY_DISABLED_SUFFIX,
    LOADER_PROXY_MODULES,
    MANIFEST_NAME,
    NATIVE_DLSS_FILES,
    PLUGIN_DIR_NAME,
    PLUGIN_DISABLED_SUFFIX,
    SAFE_MODE_MANIFEST_NAME,
    _BOOTSTRAP_MARKERS,
    _OPTISCALER_MARKERS,
    _OUR_MARKER,
    _POSER_PROXY_MARKER,
    _SBM_PROXY_MARKERS,
)
from .usecases.reshade import deploy as _deploy
from .usecases.reshade import detect as _detect
from .usecases.reshade import ini_rules as _ini_rules
from .usecases.reshade import injection as _injection
from .usecases.reshade import panel as _panel
from .usecases.reshade import paths as _paths
from .usecases.reshade import reshade_ini as _reshade_ini
from .usecases.reshade import safe_mode as _safe_mode

#: 接口层原语（拆包前就叫这个名字，调用方与测试按旧名取用；不是编排 wrapper）
built_addon_path = _layout.built_addon_path
xxmi_config_path = _layout.xxmi_config_path
global_reshade_apps_path = _layout.global_reshade_apps_path
_system_module_path = _layout.system_module_path
_find_endfield_dir_below = _layout.find_endfield_dir_below

#: 纯路径推导与纯文本规则（同一对象，patch 与状态共享才不会失真）
manifest_path = _paths.existing_manifest_path
safe_mode_manifest_path = _paths.safe_mode_manifest_path
d3d12_swap_manifest_path = _paths.d3d12_swap_manifest_path
global_reshade_manifest_path = _paths.global_reshade_manifest_path
game_injection_manifest_path = _paths.injection_manifest_path
_parse_global_reshade_apps = _ini_rules.parse_apps
_strip_disable_suffix = _ini_rules.strip_disable_suffix


def _ports():
    """组合根：注入一组端口。`built_addon_path` 走**本模块的当前属性**，打桩才生效。"""
    return _build_ports(built_addon_path=lambda: built_addon_path())


# ── 面板 ────────────────────────────────────────────────────────────────
def panel_base_dirs(config: Any) -> list[Path]:
    """面板要落地的目录（按优先级）。"""
    return _panel.panel_base_dirs(_ports(), config)


def reshade_base_wanted(config: Any) -> tuple[bool, str]:
    """当前配置下，ReShade 底座到底会不会被注入进程（判据唯一来源）。"""
    return _panel.reshade_base_wanted(_ports(), config)


def firstperson_camera_wanted(config: Any) -> bool:
    """用户要不要用第一人称（读生效那份 ReShade.ini 的 [endfield-enhancer]）。"""
    return _reshade_ini.firstperson_camera_wanted(_ports(), config)


def takeover_possible(config: Any) -> tuple[bool, str]:
    """面板真的能出现在游戏里吗（"锁键"必须先过这一关）。"""
    return _panel.takeover_possible(_ports(), config)


def panel_status(config: Any) -> dict[str, Any]:
    """面板现状（自检 / 界面共用一套判据）。"""
    return _panel.panel_status(_ports(), config)


def ensure_panel_font(config: Any, *, log: Callable[[str], None] | None = None,
                      ini: Path | None = None) -> dict[str, Any]:
    """让 ReShade 用带中文字形的字体（只在原来为空时写）。"""
    return _reshade_ini.ensure_panel_font(_ports(), config, log=log, ini=ini)


def cleanup_legacy_panels(config: Any, *,
                          log: Callable[[str], None] | None = None) -> list[str]:
    """退役放在错误目录里的旧面板（只删我们自己命名的文件）。"""
    return _panel.cleanup_legacy_panels(_ports(), config, log=log)


def deploy_panel(config: Any, controller_dir: Path, *,
                 log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把统一面板装进 ReShade 会读的目录。"""
    return _panel.deploy_panel(_ports(), config, controller_dir, log=log)


# ── 集成文件（游戏目录里的 ReShade） ─────────────────────────────────────
def disable_conflicting_addons(game_dir: Path, *,
                               log: Callable[[str], None] | None = None) -> dict[str, Any]:
    return _deploy.disable_conflicting_addons(_ports(), game_dir, log=log)


def restore_conflicting_addons(game_dir: Path, *,
                               log: Callable[[str], None] | None = None) -> dict[str, Any]:
    return _deploy.restore_conflicting_addons(_ports(), game_dir, log=log)


def detect_existing_reshade(config: Any) -> dict[str, Any] | None:
    """识别已有的 ReShade，而不是与它硬碰。"""
    return _detect.detect_existing_reshade(_ports(), config)


def deploy_existing_reshade(config: Any, info: dict[str, Any] | None = None, *,
                            controller_dir: Path | None = None) -> dict[str, Any]:
    """按清单安装 ReShade 集成文件（卸载才能精确）。"""
    return _deploy.deploy_existing_reshade(_ports(), config, info, controller_dir=controller_dir)


def remove_existing_reshade(config: Any) -> dict[str, Any]:
    """只删我们装的那些，用户自己的原样不动。"""
    return _deploy.remove_existing_reshade(_ports(), config)


def integration_state(config: Any) -> dict[str, Any]:
    """集成现状（自检 / 诊断包用）。"""
    return _deploy.integration_state(_ports(), config)


def _read_manifest(config: Any) -> dict[str, Any]:
    return _deploy._read_manifest(_ports(), config)


def _backup_name(path: Path) -> Path:
    return _deploy.backup_name(_ports(), path)


def _looks_like_ours(path: Path) -> bool:
    return _deploy._looks_like_ours(_ports(), path)


def _install_file(target: Path, source: Path | None, content: str | None = None, *,
                  owned: bool = False,
                  previous_backup: str | None = None) -> dict[str, str | None]:
    return _deploy._install_file(_ports(), target, source, content,
                                 owned=owned, previous_backup=previous_backup)


# ── 探测 ────────────────────────────────────────────────────────────────
def xxmi_effective_game_dir(config: Any, *, deep: bool = True) -> Path | None:
    """XXMI 那边真正生效的游戏目录（比 config.game_exe 更接近事实）。"""
    return _detect.xxmi_effective_game_dir(_ports(), config, deep=deep)


def detect_game_dir(config: Any, *, allow_scan: bool = True,
                    prefer_actual: bool = False) -> Path | None:
    """游戏目录（默认 config.game_exe 优先；prefer_actual 时先认 XXMI 生效那份）。"""
    return _detect.detect_game_dir(_ports(), config, allow_scan=allow_scan,
                                   prefer_actual=prefer_actual)


def game_dir_from_xxmi_log(launcher: Path, config_path: Path | None = None) -> Path | None:
    """从 XXMI 启动日志里捞游戏目录。"""
    return _detect.game_dir_from_xxmi_log(_ports(), launcher, config_path)


def detect_render_api(game_dir: Path) -> str:
    """判出游戏实际用的渲染 API。"""
    return _detect.detect_render_api(_ports(), game_dir)


def _same_dir(a: Path, b: Path) -> bool:
    return _detect.same_dir(_ports(), a, b)


# ── 安全模式与代理切换 ──────────────────────────────────────────────────
def _read_safe_mode_manifest(config: Any) -> dict[str, Any]:
    return _safe_mode.read_safe_mode_manifest(_ports(), config)


def _write_safe_mode_manifest(config: Any, data: dict[str, Any]) -> None:
    return _safe_mode.write_safe_mode_manifest(_ports(), config, data)


def safe_mode_active(config: Any) -> bool:
    """安全模式现在真的激活着吗（判据是清单能解析且条目非空）。"""
    return _safe_mode.safe_mode_active(_ports(), config)


def _looks_like_reshade_dll(path: Path) -> bool:
    return _safe_mode.looks_like_reshade_dll(_ports(), path)


def _game_reshade_dll_candidates(config: Any,
                                 info: dict[str, Any] | None = None) -> list[Path]:
    return _safe_mode._game_reshade_dll_candidates(_ports(), config, info)


def adopt_game_reshade_dll(config: Any,
                           info: dict[str, Any] | None = None) -> dict[str, Any]:
    """把游戏目录那份 ReShade DLL 收编到 runtime/reshade（XXMI 注入用）。"""
    return _safe_mode.adopt_game_reshade_dll(_ports(), config, info)


def disable_game_reshade_proxies(config: Any,
                                 info: dict[str, Any] | None = None) -> dict[str, Any]:
    """游戏目录里的 ReShade proxy 改名停用（改名不删，可还原）。"""
    return _safe_mode.disable_game_reshade_proxies(_ports(), config, info)


def restore_game_reshade_proxies(config: Any) -> dict[str, Any]:
    return _safe_mode.restore_game_reshade_proxies(_ports(), config)


def clear_safe_mode_manifest(config: Any) -> None:
    return _safe_mode.clear_safe_mode_manifest(_ports(), config)


def _read_d3d12_swap_manifest(config: Any) -> dict[str, Any]:
    return _safe_mode.read_d3d12_swap_manifest(_ports(), config)


def _write_d3d12_swap_manifest(config: Any, data: dict[str, Any]) -> None:
    return _safe_mode.write_d3d12_swap_manifest(_ports(), config, data)


def swap_dxgi_to_d3d12(config: Any, info: dict[str, Any] | None = None) -> dict[str, Any]:
    """把 dxgi.dll 换成我们的 d3d12 代理（原文件有记录，可换回）。"""
    return _safe_mode.swap_dxgi_to_d3d12(_ports(), config, info)


def restore_dxgi_from_d3d12(config: Any) -> dict[str, Any]:
    return _safe_mode.restore_dxgi_from_d3d12(_ports(), config)


def disable_global_reshade_for_game(config: Any) -> dict[str, Any]:
    """只针对这个游戏停用全局 ReShade 应用项，可逆。"""
    return _safe_mode.disable_global_reshade_for_game(_ports(), config)


def restore_global_reshade_apps(config: Any) -> dict[str, Any]:
    return _safe_mode.restore_global_reshade_apps(_ports(), config)


# ── 游戏目录注入审计 ────────────────────────────────────────────────────
def loader_kind(path: Path) -> str:
    """这个 DLL 属于哪套 loader proxy（sbm / poser / 空）。"""
    return _injection.loader_kind(_ports(), path)


def looks_like_loader_proxy(path: Path) -> bool:
    return _injection.looks_like_loader_proxy(_ports(), path)


def looks_like_optiscaler(path: Path) -> bool:
    return _injection.looks_like_optiscaler(_ports(), path)


def optiscaler_present(game_dir: Path | None, *,
                       plugin_dir: Path | None = None) -> dict[str, Any]:
    """装了 OptiScaler 吗（它会截获所有 NGX 调用，能把 DLSS5 饿死）。"""
    return _injection.optiscaler_present(_ports(), game_dir, plugin_dir=plugin_dir)


def native_dlss_present(game_dir: Path | None) -> dict[str, Any]:
    """游戏自带原生 DLSS 吗（是的话我们的喂帧组件就该退位）。"""
    return _injection.native_dlss_present(_ports(), game_dir)


def _file_digest(path: Path) -> str:
    return _injection._file_digest(_ports(), path)


def system_module_differs(name: str, path: Path) -> bool:
    """游戏目录里这个模块与 System32 原版是不是不同的东西。"""
    return _injection.system_module_differs(_ports(), name, path)


def duplicate_of_system_module(path: Path) -> bool:
    """这份同名模块是不是 System32 原版一模一样的副本（不搬，但要报）。"""
    return _injection.duplicate_of_system_module(_ports(), path)


def is_third_party_proxy(path: Path) -> str:
    """这个 DLL 是不是第三方塞进游戏目录的 proxy（返回血统）。"""
    return _injection.is_third_party_proxy(_ports(), path)


def _resolve_game_dir(config: Any, game_dir: Path | None = None) -> Path | None:
    return _injection._resolve_game_dir(_ports(), config, game_dir)


def injection_scan_roots(game_dir: Path | None) -> list[Path]:
    """检查注入物时要看的目录（游戏根 + 含 exe 的子目录，有界不递归）。"""
    return _injection.injection_scan_roots(_ports(), game_dir)


def audit_game_dir_injections(config: Any,
                              game_dir: Path | None = None) -> dict[str, Any]:
    """列清游戏目录里被注入了什么并分类。"""
    return _injection.audit_game_dir_injections(_ports(), config, game_dir)


def disable_game_dir_injections(config: Any,
                                game_dir: Path | None = None) -> dict[str, Any]:
    """按类选择性停用，而不是一删了之。"""
    return _injection.disable_game_dir_injections(_ports(), config, game_dir)


def restore_game_dir_injections(config: Any) -> dict[str, Any]:
    return _injection.restore_game_dir_injections(_ports(), config)


__all__ = [
    "ADDON_NAME", "CONFLICTING_ADDON_NAMES", "D3D12_SWAP_MANIFEST_NAME",
    "GAME_EXE_PATH_RE", "GAME_INJECTION_ARTIFACTS", "GAME_INJECTION_MANIFEST",
    "GAME_INJECTION_SCAN_DIRS", "GLOBAL_RESHADE_MANIFEST_NAME", "INJECTOR_DATA_NAMES",
    "LEGACY_ADDON_NAMES", "LOADER_PROXY_DISABLED_SUFFIX", "LOADER_PROXY_MODULES",
    "MANIFEST_NAME", "NATIVE_DLSS_FILES", "PLUGIN_DIR_NAME", "PLUGIN_DISABLED_SUFFIX",
    "SAFE_MODE_MANIFEST_NAME", "_BOOTSTRAP_MARKERS", "_OPTISCALER_MARKERS",
    "_OUR_MARKER", "_POSER_PROXY_MARKER", "_SBM_PROXY_MARKERS",
    "_backup_name", "_file_digest", "_find_endfield_dir_below",
    "_game_reshade_dll_candidates", "_install_file", "_looks_like_ours",
    "_looks_like_reshade_dll", "_parse_global_reshade_apps", "_read_d3d12_swap_manifest",
    "_read_manifest", "_read_safe_mode_manifest", "_resolve_game_dir", "_same_dir",
    "_strip_disable_suffix", "_system_module_path", "_write_d3d12_swap_manifest",
    "_write_safe_mode_manifest", "adopt_game_reshade_dll", "audit_game_dir_injections",
    "built_addon_path", "cleanup_legacy_panels", "clear_safe_mode_manifest",
    "d3d12_swap_manifest_path", "deploy_existing_reshade", "deploy_panel",
    "detect_existing_reshade", "detect_game_dir", "detect_render_api",
    "disable_conflicting_addons", "disable_game_dir_injections",
    "disable_game_reshade_proxies", "disable_global_reshade_for_game",
    "duplicate_of_system_module", "ensure_panel_font", "firstperson_camera_wanted",
    "game_dir_from_xxmi_log", "game_injection_manifest_path",
    "global_reshade_apps_path", "global_reshade_manifest_path", "integration_state",
    "injection_scan_roots", "is_third_party_proxy", "loader_kind",
    "looks_like_loader_proxy", "looks_like_optiscaler", "manifest_path",
    "native_dlss_present", "optiscaler_present", "panel_base_dirs", "panel_status",
    "remove_existing_reshade", "reshade_base_wanted", "restore_conflicting_addons",
    "restore_dxgi_from_d3d12", "restore_game_dir_injections",
    "restore_game_reshade_proxies", "restore_global_reshade_apps", "safe_mode_active",
    "safe_mode_manifest_path", "swap_dxgi_to_d3d12", "system_module_differs",
    "takeover_possible", "xxmi_config_path", "xxmi_effective_game_dir",
]
