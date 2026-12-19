# SPDX-License-Identifier: AGPL-3.0-only
"""卸载：只移除 `plugin` 下的 `sbm*` 副本；历史 loader **只在没有别的插件时**还原。

护栏全部照搬既有实现（都是真实事故换来的，别简化）：
  * **缺原版不许删 proxy**（删了游戏可能起不来）—— 优先官方 CDN 取回，取不回就保留注入不动；
  * **plugin 里还有别的插件时保留 loader**（两套 loader 都会加载 plugin 下所有 dll，
    把 proxy 还原成系统原版等于把对方插件一起废掉；停用的插件也算"还在"）；
  * **先恢复、后删除**，两步各自独立 try（同一 try 里 copy 失败会留下"proxy 已删、原版未回"）。
"""
from __future__ import annotations

from typing import Any, Callable

from ...sbm.constants import PROXY_NAMES
from ...messages import msg

from . import ports as _ports
from . import status as _status


def _log_to(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def remove(ports: _ports.Ports, config: Any,
           log: Callable[[str], None] | None = None) -> dict[str, Any]:
    actions: list[str] = []
    warnings: list[str] = []
    game = ports.layout.game_dir(config)
    if game is None:
        return {"ok": False, "message": msg("common.game_dir_unresolved"),
                "actions": [], "warnings": []}

    others = _status.other_plugin_dlls(ports, game)
    for name in PROXY_NAMES:
        target = game / name
        backup = game / f"{name}.bak"
        if not ports.files.is_file(target) and not ports.files.is_file(backup):
            continue
        if others:
            actions.append(f"保留 loader {name}（plugin 里还有其它插件：{', '.join(others)}）")
            continue
        if not ports.files.is_file(backup):
            # 未安装备份时，如果目标本身不是 proxy（已是官方原版），直接跳过，避免离线误报失败。
            if not ports.files.is_file(target) or not ports.files.is_proxy(target):
                continue
            got = ports.originals.download_official(config, name, log)
            if not got.get("ok"):
                if name.lower() == "vulkan-1.dll":
                    # 官方清单不包含根目录 vulkan-1.dll，确认是 proxy 时可直接安全移除。
                    try:
                        ports.files.unlink(target)
                        actions.append(f"移除注入 {name}")
                    except OSError as exc:
                        warnings.append(f"处理 {name} 失败: {exc}")
                    continue
                warnings.append(
                    f"{name}: 没有本地原版副本，且从官方 CDN 取回失败 —— "
                    f"**保留注入不动**（删了游戏可能起不来）：{got.get('message') or ''}")
                continue
            target = got.get("path") or target
            actions.append(f"从官方 CDN 取回 {name}")
        else:
            try:
                payload = ports.files.read_bytes(backup)
                current = ports.files.read_bytes(target) if ports.files.is_file(target) else b""
                if current == payload:
                    actions.append(f"{name}: 已是原版内容，跳过写回")
                    continue
                ports.files.write_bytes_atomic(target, payload)
                actions.append(f"还原原版 {name}")
            except OSError as exc:
                warnings.append(f"还原 {name} 失败（这次不删注入，保持游戏可用）: {exc}")
                continue
        try:
            if ports.files.is_proxy(target):
                ports.files.unlink(target)
                actions.append(f"移除注入 {name}")
        except OSError as exc:
            warnings.append(f"处理 {name} 失败: {exc}")

    # 只移除 plugin 下 sbm* 副本（含历史 .mc_disabled 残渣）：工具目录里本来就有源文件，
    # 部署随时能补回来；在游戏目录留一份"已停用副本"会让「本体是否干净」永远判定不通过。
    plugin_dir = ports.layout.plugin_dir(game)
    for candidate in ports.files.glob(plugin_dir, "sbm*"):
        if not ports.files.is_file(candidate):
            continue
        try:
            ports.files.unlink(candidate)
            actions.append(f"移除 plugin\\{candidate.name}")
        except OSError as exc:
            warnings.append(f"移除 {candidate.name} 失败: {exc}")

    for action in actions:
        _log_to(log, action)
    for warning in warnings:
        _log_to(log, f"WARN {warning}")
    return {"ok": not warnings, "actions": actions, "warnings": warnings}


__all__ = ["PROXY_NAMES", "remove"]
