# SPDX-License-Identifier: AGPL-3.0-only
"""**唯一的部署入口**：把 sbm.dll 铺到 `<游戏目录>/plugin/sbm.dll`。

三条纪律（都来自真实事故）：
  * **内容相同一个字节都不写**（否则每次启动都重写、都堆备份）；
  * **换前只增不删**地留备份（`sbm.dll.bak-<唯一后缀>`，绝不覆盖上一次那份）；
  * 不再铺 loader proxy —— 历史上那两条注入路（游戏目录 proxy / XXMI 注入库）本卡已废掉，
    只剩"控制器直接注入"，proxy 只作为**历史识别样本**留在随包 assets 里。
"""
from __future__ import annotations

from typing import Any, Callable

from ...messages import msg

from . import data as _data
from . import ports as _ports


def ensure_all(ports: _ports.Ports, config: Any,
               log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """**唯一部署入口**的完整流程：管理器 settings → 插件本体 → 插件数据 → 管理器文件。

    只做"把东西铺对"，**不在这里注入进程**（注入由 `inject.start_injection` 在拉起 XXMI
    之后后台等待）。工具目录与载荷源都没有时**只跳过**，游戏目录里的文件一个都不动
    （2026-11-28 口径：乳摇原先是独立加载的，不该替用户拆掉已有现状）。
    """
    actions: list[str] = []
    warnings: list[str] = []

    def _log(message: str) -> None:
        if log:
            log(message)

    settings_state = _data.ensure_manager_settings(ports, config)
    if settings_state.get("changed"):
        actions.append(str(settings_state.get("message") or "写入乳摇管理器 settings.json"))
    elif not settings_state.get("ok"):
        warnings.append(str(settings_state.get("message")))
    # 2026-11-28 口径：**工具目录没有、且注入源也没有** ⇒ 这次不铺（游戏目录里的文件一个都不动）。
    # 随包 assets 里那份 sbm.dll 在时**照样铺**（管理器没装也能用，见 2026-12-02 切割）。
    candidates = ports.payload.candidates(
        ports.payload.assets_root_of(getattr(config, "base_dir", None)),
        ports.layout.tool_dir(config))
    source = ports.payload.pick_first(candidates, "plugin", "sbm.dll")
    if ports.layout.tool_dir(config) is None and source is None:
        message = "没有找到乳摇工具目录 —— 这次跳过乳摇注入（游戏目录里的文件一个都没动）"
        _log(message)
        return {"ok": True, "skipped": "no-tool-dir", "message": message,
                "actions": actions, "warnings": warnings}
    deployed = deploy(ports, config, log=log)
    if deployed.get("changed"):
        actions.append(str(deployed.get("message")))
    elif not deployed.get("ok"):
        warnings.append(str(deployed.get("message")))
    for state in (_data.ensure_plugin_data(ports, config, log=log),
                  _data.ensure_manager_files(ports, config, log=log)):
        actions.extend(state.get("actions") or [])
        warnings.extend(state.get("warnings") or [])
    for action in actions:
        _log(action)
    for warning in warnings:
        _log(f"WARN {warning}")
    return {"ok": not warnings, "actions": actions, "warnings": warnings}


def deploy(ports: _ports.Ports, config: Any,
           log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """部署插件本体。返回 `{ok, changed, skipped, path, message}`。"""
    def _log(message: str) -> None:
        if log:
            log(message)

    game = ports.layout.game_dir(config)
    if game is None:
        return {"ok": False, "changed": False, "path": "",
                "message": msg("common.game_dir_unresolved")}
    assets = ports.payload.assets_root_of(getattr(config, "base_dir", None))
    candidates = ports.payload.candidates(assets, ports.layout.tool_dir(config))
    source = ports.payload.pick_first(candidates, "plugin", "sbm.dll")
    target = ports.layout.plugin_target(game)
    if source is None:
        message = ("找不到 sbm.dll 注入源（assets/secondary_motion 与乳摇工具目录都没有）"
                   "—— 乳摇这次不会生效")
        _log("WARN " + message)
        return {"ok": False, "changed": False, "path": str(target), "message": message}
    changed = False
    messages: list[str] = []
    if not (ports.files.is_file(target) and ports.payload.same_content(source, target)):
        replacing = ports.files.is_file(target)
        try:
            ports.files.mkdir(target.parent)
            if replacing:
                backup = ports.files.unique_sibling(target.with_name(target.name + ".bak"))
                ports.files.copy(target, backup)          # 只增不删：换错了能放回去
                _log(f"备份旧插件 sbm.dll -> {backup.name}")
            ports.files.copy(source, target)
        except OSError as exc:
            message = f"部署 sbm.dll 到 {target} 失败: {exc}"
            _log("WARN " + message)
            return {"ok": False, "changed": False, "path": str(target), "message": message}
        message = (f"更新插件 plugin\\sbm.dll（换了新版）" if replacing
                   else "安装插件 plugin\\sbm.dll")
        _log(message)
        messages.append(message)
        changed = True
    # 进程内桥：与 sbm.dll 一起铺到 plugin/，由 XXMI 注入库在进程启动时注入。
    # 老资产的随包目录里可能还没有它 —— 没有就跳过（旧路径还能走），不算部署失败。
    boot_source = ports.payload.pick_first(candidates, "plugin", "sbm_bootstrap.dll")
    if boot_source is not None:
        boot_target = target.with_name("sbm_bootstrap.dll")
        if not (ports.files.is_file(boot_target)
                and ports.payload.same_content(boot_source, boot_target)):
            try:
                ports.files.mkdir(boot_target.parent)
                ports.files.copy(boot_source, boot_target)
            except OSError as exc:
                message = f"部署 plugin\\sbm_bootstrap.dll 失败: {exc}"
                _log("WARN " + message)
                return {"ok": False, "changed": changed, "path": str(target), "message": message}
            else:
                _log("安装插件 plugin\\sbm_bootstrap.dll")
                changed = True
    return {"ok": True, "changed": changed, "path": str(target),
            "message": "；".join(messages)}


__all__ = ["deploy", "ensure_all"]
