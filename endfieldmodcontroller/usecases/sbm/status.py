# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇状态（给界面看的那一份）。

字段名**全部保留旧名**（`mode` / `injected` / `dll_path` / `dll_exists` / `plugin_exists` /
`data_ready` / `runtime` / `log_tail` / `proxies` / `loader_owner` / `other_plugins`…），
只是语义按本卡更新：
  * `injected` 改成「**本次**已注入」（读我们自己的注入结果，不再等于"注入库那份文件在"）；
  * 新增 `injection`（时间 / PID / 成功 / 原因）与 `plugin`（插件自报状态）。
"""
from __future__ import annotations

from typing import Any, Callable

from ...sbm.constants import PROXY_NAMES
from . import models as _models
from . import ports as _ports


def other_plugin_dlls(ports: _ports.Ports, game: Any) -> list[str]:
    """`plugin` 下除 sbm 之外的插件（**含被开关停用的那几份**）。

    存在的意义：两套 loader 都会加载 plugin 下**所有** dll，所以卸载乳摇时若还有别的插件在，
    就**不能**把 proxy 还原成系统原版（那会把对方一起废掉）。停用的插件也算"还在"。
    """
    found: list[str] = []
    plugin_dir = ports.layout.plugin_dir(game)
    for item in ports.files.list_dir(plugin_dir):
        name = str(getattr(item, "name", "") or "").lower()
        if not name or not ports.files.is_file(item):
            continue
        if name.startswith("sbm"):
            continue                                  # 乳摇自己（含它的残渣）
        if name.endswith(".dll"):
            found.append(str(getattr(item, "name")))
            continue
        for suffix in (".endfieldmodcontroller.disabled", ".mc_disabled"):
            if name.endswith(suffix) and name[: -len(suffix)].endswith(".dll"):
                found.append(str(getattr(item, "name"))[: -len(suffix)])
                break
    return found


def _proxies(ports: _ports.Ports, game: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for name in PROXY_NAMES:
        target = game / name
        backup = game / f"{name}.bak"
        result[name] = {
            "installed": ports.files.is_proxy(target),
            "size": ports.files.stat_size(target),
            "backup": ports.files.is_file(backup),
        }
    return result


def injection_state(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    """读我们自己的注入结果（`_state/sbm_injection.json`）；没有就是 `{}`。"""
    return ports.state.read_json(ports.layout.state_path(config)) or {}


def build(ports: _ports.Ports, config: Any,
          log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """工具 / 部署 / 注入 / 运行时的当前状态，供 UI 显示。"""
    root = getattr(config, "secondary_motion_root", None)
    tool = ports.layout.tool_dir(config)
    exe = ports.layout.manager_exe(config)
    record = injection_state(ports, config)
    result: dict[str, Any] = {
        "tool_root": str(root) if root else "",
        "tool_dir": str(tool) if tool else "",
        "manager_exe": str(exe) if exe else "",
        "manager_exists": bool(exe and ports.files.is_file(exe)),
        "tool_version": ports.state.read_version(root) if root else "",
        "pack_version": ports.state.pack_version(tool) if tool else "",
        "game_dir": "",
        # ⚠️ `mode` 保留旧值 `extra_library`：本卡之后**只剩**「控制器直接注入」一条路，
        #    但界面/自检仍按这个名字区分"游戏目录里不需要 proxy"的形态（别改成新词）。
        "mode": "extra_library",
        "dll_path": "",
        "dll_exists": False,
        "proxies": {},
        "injected": bool(record.get("ok")) and bool(record) and _still_running(ports, record),
        "plugin_exists": False,
        "data_ready": False,
        "backup_ok": False,
        "loader_owner": "",
        "other_plugins": [],
        "runtime": {},
        "plugin": {},
        "injection": record,
        #: 这份记录是不是**这一次启动**的（记录里的 pid 还在跑）。
        #: 2026-12-13 现场：上一次启动注入失败留下的"等不到 GameAssembly.dll"被启动自检原样
        #: 打了出来，用户以为这次注入又失败了 —— 其实那一刻游戏还没起来。
        "injection_current": bool(record) and _still_running(ports, record),
        "log_tail": [],
    }
    game = ports.layout.game_dir(config)
    if game is None:
        return result
    result["game_dir"] = str(game)
    target = ports.layout.plugin_target(game)
    result["dll_path"] = str(target)
    result["dll_exists"] = ports.files.is_file(target)
    result["proxies"] = _proxies(ports, game)
    result["backup_ok"] = all(item["backup"] for item in result["proxies"].values())
    result["loader_owner"] = ports.layout.loader_owner(game)
    result["other_plugins"] = other_plugin_dlls(ports, game)
    result["plugin_exists"] = ports.files.is_file(target)
    # 插件是在**数据根**里读自己的配置的。少了 data/characters.default.json 它会直接
    # `FAIL: initial config invalid -> DISABLED_SAFE` 自我禁用 —— 表现就是"管理器显示
    # 游戏未启动、游戏里也没效果"，而 plugin/sbm.dll 其实装好了。数据根 = 游戏目录。
    data_dir = ports.layout.data_dir(game)
    result["data_ready"] = ports.files.is_file(data_dir / "data" / "characters.default.json")
    result["runtime"] = ports.state.plugin_runtime(game)
    result["log_tail"] = ports.state.log_tail(game)
    result["plugin"] = {
        "status": _models.plugin_status_of(result["runtime"], result["log_tail"]),
        "data_ready": result["data_ready"],
    }
    return result


def _still_running(ports: _ports.Ports, record: dict[str, Any]) -> bool:
    """记录里的 pid 现在还在不在（读不到 / 没有 pid 一律当"不是这一次"）。"""
    try:
        pid = int(record.get("pid") or 0)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    try:
        return bool(ports.inject.process_alive(pid))
    except Exception:  # noqa: BLE001 —— 判不出来就不冒充"本次"
        return False


def outcome_actions(record: dict[str, Any]) -> list[str]:
    """把一次注入结果翻成给人看的动作行（自检的 actions 用）。"""
    if not record:
        return []
    result = str(record.get("result") or "")
    if result == _models.RESULT_SKIPPED_ALREADY:
        return ["进程里已有 sbm.dll，跳过重复注入"]
    if result == _models.RESULT_OK:
        return ["已对游戏进程注入 sbm.dll"]
    if result == _models.RESULT_DISABLED_SAFE:
        return ["注入成功但插件自报 DISABLED_SAFE"]
    if result == _models.RESULT_FAILED:
        return [f"注入失败：{record.get('reason') or '原因未知'}（不影响启动）"]
    return []


def describe(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    """一次给出 `{ok, message, actions}`（自检与界面共用同一份判定，避免两处各写一套）。"""
    state = build(ports, config)
    record = state.get("injection") or {}
    # ⚠️ **只用"这一次启动"的注入结果**（2026-12-13）：上一局留下的失败记录会被启动自检
    #    当成刚刚发生的失败打出来（日志原文「注入自检: sbm: 注入失败：等不到
    #    GameAssembly.dll」出现在游戏还没启动的时候），白白把用户引向插件。
    current = bool(state.get("injection_current"))
    ok, message = _models.describe_status(
        switch_on=bool(getattr(config, "secondary_motion_injection", True)),
        dll_present=bool(state.get("dll_exists")),
        data_ready=bool(state.get("data_ready")),
        outcome=_models.outcome_from_record(record) if current else None,
        plugin=_models.plugin_state_from(state))
    return {"ok": ok, "message": message,
            "actions": outcome_actions(record) if current else []}


__all__ = ["build", "describe", "injection_state", "other_plugin_dlls", "outcome_actions"]
