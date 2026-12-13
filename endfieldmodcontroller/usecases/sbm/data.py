# SPDX-License-Identifier: AGPL-3.0-only
"""插件数据：角色数据 / 预设 / runtime config / 管理器模板实例化 / settings 预写。

**只补缺失的关键文件，不覆盖用户已调过的参数与预设**（用户可能已经调过幅度/频率，
整份覆盖等于把他的调校冲掉）。三条最容易踩的坑写在这里：
  * 少了 `data/characters.default.json` ⇒ 插件直接 `DISABLED_SAFE`；
  * 少了 `presets/<active_preset>.json` ⇒ 同上；
  * `runtime/config.json` 里 `enabled=false` ⇒ 管理器与插件都不工作（文件在也要纠正）。
"""
from __future__ import annotations

from typing import Any, Callable

from ...messages import msg

from . import ports as _ports

#: 管理器要"实例化"的三份模板（发布包里只带 `.template.json`）。
_TEMPLATES = (
    (("data", "characters.default.json"), ("data", "characters.default.template.json")),
    (("presets", "Default.json"), ("presets", "Default.template.json")),
    (("presets", "User.json"), ("presets", "User.template.json")),
)


def _enabled_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """把 `runtime/config.json` 的 payload 补成 enabled=true + 有 active_preset（保留其它字段）。"""
    out = dict(payload or {})
    out.update({
        "revision": out.get("revision") or 1,
        "enabled": True,
        "active_preset": out.get("active_preset") or "Default",
    })
    return out


def ensure_plugin_data(ports: _ports.Ports, config: Any,
                       log: Callable[[str], None] | None = None,
                       where: Any = None) -> dict[str, Any]:
    """把插件**要读的那份**数据补齐（默认数据根 = 游戏目录，见 `sbm/layout.py`）。

    `where` 只给**管理器**用：它的"选游戏文件夹"指的是工具目录下的数据根
    （`<工具>/SecondaryMotion`），与插件读的 `<游戏目录>/SecondaryMotion` 不是同一处。
    两边都补齐，用户在管理器里才不会被要求再选一次目录（2026-12-13 反馈）。
    """
    actions: list[str] = []
    warnings: list[str] = []

    def _log(message: str) -> None:
        if log:
            log(message)

    game = ports.layout.game_dir(config)
    if game is None:
        return {"ok": False, "actions": actions, "warnings": ["未定位到游戏目录"]}
    assets = ports.payload.assets_root_of(getattr(config, "base_dir", None))
    candidates = ports.payload.candidates(assets, ports.layout.tool_dir(config))
    data_dir = where if where is not None else ports.layout.data_dir(game)

    default_chars = data_dir / "data" / "characters.default.json"
    if not ports.files.is_file(default_chars):
        source = ports.payload.pick_first(candidates, "data", "characters.default.json")
        if source is not None:
            ports.files.mkdir(default_chars.parent)
            ports.files.copy(source, default_chars)
            actions.append("安装插件数据 SecondaryMotion\\data\\characters.default.json")
        else:
            warnings.append("注入源缺少 data\\characters.default.json，插件会因配置无效自我禁用")

    preset = data_dir / "presets" / "Default.json"
    if not ports.files.is_file(preset):
        source = ports.payload.pick_first(candidates, "presets", "Default.json")
        if source is not None:
            ports.files.mkdir(preset.parent)
            ports.files.copy(source, preset)
            actions.append("安装插件预设 SecondaryMotion\\presets\\Default.json")

    runtime_cfg = data_dir / "runtime" / "config.json"
    runtime_data = ports.files.read_json(runtime_cfg) if ports.files.is_file(runtime_cfg) else {}
    if not runtime_data.get("enabled"):
        try:
            ports.files.mkdir(runtime_cfg.parent)
            ports.files.write_json(runtime_cfg, _enabled_payload(runtime_data))
            actions.append("写入插件配置 SecondaryMotion\\runtime\\config.json（enabled=true）")
        except OSError as exc:
            warnings.append(f"写入插件配置失败: {exc}")

    for action in actions:
        _log(action)
    for warning in warnings:
        _log(f"WARN {warning}")
    return {"ok": not warnings, "actions": actions, "warnings": warnings}


def ensure_manager_files(ports: _ports.Ports, config: Any,
                         log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把**管理器自己读的那份**实体文件生成出来（发布包只带模板）。

    管理器按 `runtime/config.json` 的 `active_preset` 去读 `presets/<名字>.json`，
    读不到就只能让用户手动"选择文件"（用户 2026-09-29 反馈）。
    """
    actions: list[str] = []
    warnings: list[str] = []
    tool = ports.layout.tool_dir(config)
    if tool is None:
        return {"ok": True, "actions": actions, "warnings": warnings}
    assets = ports.payload.assets_root_of(getattr(config, "base_dir", None))
    candidates = ports.payload.candidates(assets, tool)
    for relative, template_relative in _TEMPLATES:
        target = tool.joinpath(*relative)
        if ports.files.is_file(target):
            continue
        source = ports.payload.pick_first(candidates, *relative)
        if source is None:
            candidate = tool.joinpath(*template_relative)
            source = candidate if ports.files.is_file(candidate) else None
        if source is None:
            continue
        try:
            ports.files.mkdir(target.parent)
            ports.files.copy(source, target)
            actions.append(f"生成乳摇管理器文件 {target.name}（来自 {source.name}）")
        except OSError as exc:
            warnings.append(f"生成 {target.name} 失败: {exc}")
    tool_cfg = tool / "runtime" / "config.json"
    tool_data = ports.files.read_json(tool_cfg) if ports.files.is_file(tool_cfg) else {}
    if not tool_data.get("enabled"):
        try:
            ports.files.mkdir(tool_cfg.parent)
            ports.files.write_json(tool_cfg, _enabled_payload(tool_data))
            actions.append("修正乳摇管理器 runtime\\config.json（enabled=true）")
        except OSError as exc:
            warnings.append(f"修正乳摇管理器配置失败: {exc}")
    return {"ok": not warnings, "actions": actions, "warnings": warnings}


def ensure_manager_settings(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    """给乳摇管理器预写 `settings.json`，免掉"每次启动都要选游戏文件夹"。

    结构只有两个字段：`{"game_data_dir": ..., "language": ...}`（反编译字符串表）。
    ⚠️ `game_data_dir` 要的是**游戏目录下的 `SecondaryMotion` 数据目录**，不是游戏根目录
    （2026-09-29 实测：写游戏根目录时管理器仍然弹「请选择游戏文件夹」）。
    """
    tool = ports.layout.tool_dir(config)
    if tool is None:
        # 管理器没装 ⇒ 没有 settings.json 可写，这不是失败（部署/注入照常，见 deploy.ensure_all）。
        return {"ok": True, "changed": False, "skipped": "no-tool-dir", "message": ""}
    game = ports.layout.game_dir(config)
    if game is None:
        return {"ok": False, "message": msg("common.game_dir_unresolved")}
    settings_path = ports.layout.manager_settings_path(tool)
    wanted = ports.layout.data_dir(game)
    data = ports.files.read_json(settings_path) if ports.files.is_file(settings_path) else {}
    current = str(data.get("game_data_dir") or "").strip()
    if current and current == str(wanted):
        return {"ok": True, "changed": False, "path": str(settings_path),
                "message": msg("sbm.game_dir_already_recorded")}
    data["game_data_dir"] = str(wanted)
    data.setdefault("language", "zh-CN")
    try:
        if ports.files.is_file(settings_path):
            backup = settings_path.with_name(settings_path.name + ".bak")
            if not ports.files.is_file(backup):
                ports.files.copy(settings_path, backup)
        ports.files.mkdir(settings_path.parent)
        ports.files.write_json(settings_path, data)
    except OSError as exc:
        return {"ok": False, "message": msg("sbm.settings_write_failed", error=exc)}
    return {"ok": True, "changed": True, "path": str(settings_path),
            "message": msg("sbm.game_dir_recorded", path=wanted)}


__all__ = ["ensure_manager_files", "ensure_manager_settings", "ensure_plugin_data"]
