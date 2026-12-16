# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇的纯数据模型与纯判定（零 IO，可单测）。

这些判据原先散在 `secondary_motion.status` 的一长串 if 里，抽出来才能"只测判断"：
喂一份状态（谁在位、谁自报什么）就得到一条可给人看的三级文案。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ...messages import msg

#: 插件自报的三种状态值（见 `sbm/constants.py`）。
STATUS_HOOKS = "HOOKS_INSTALLED"
STATUS_CONFIG = "CONFIG_LOADED"
STATUS_DISABLED = "DISABLED_SAFE"
#: 现行插件 `runtime_status.json` 的就绪态（日志里是 `[PLUGIN] READY`）；
#: 以前只认 HOOKS_INSTALLED/CONFIG_LOADED，结果插件明明 READY 了还被判成"等不到自报状态"。
STATUS_READY = "READY"

#: 注入结果的四种去向（落盘 + 给界面看）。
RESULT_OK = "ok"                    # 已注入并确认插件起来了
RESULT_SKIPPED_ALREADY = "already"  # 进程里本来就有 sbm.dll，跳过
RESULT_DISABLED_SAFE = "disabled"   # 注入成功但插件自报 DISABLED_SAFE
RESULT_FAILED = "failed"            # 注入失败 / 超时


@dataclass(frozen=True)
class InjectionOutcome:
    """一次注入尝试的结果（`inject.run_injection` 的产出，落盘 + 记日志）。"""

    ok: bool
    result: str
    reason: str = ""
    pid: int = 0
    injected_at: str = ""
    plugin_status: str = ""
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "result": self.result,
            "reason": self.reason,
            "pid": int(self.pid),
            "injected_at": self.injected_at,
            "plugin_status": self.plugin_status,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class PluginState:
    """插件此刻的自报情况（读 `runtime_status.json` + 日志尾部得出）。"""

    data_ready: bool = False
    status: str = ""
    log_tail: list[str] = field(default_factory=list)

    def is_disabled(self) -> bool:
        return self.status == STATUS_DISABLED

    def hooks_installed(self) -> bool:
        return self.status == STATUS_HOOKS


def plugin_status_of(runtime: dict[str, Any], log_tail: list[str] | None = None) -> str:
    """从插件自报的运行时状态里取状态值；取不到再看日志尾部（插件的 FAIL 会更早出现）。"""
    for key in ("status", "state", "phase"):
        value = str((runtime or {}).get(key) or "").strip().upper()
        if value in (STATUS_HOOKS, STATUS_CONFIG, STATUS_DISABLED, STATUS_READY):
            return value
    text = "\n".join(log_tail or []).upper()
    for value in (STATUS_DISABLED, STATUS_HOOKS, STATUS_CONFIG):
        if value in text:
            return value
    if "[PLUGIN] READY" in text:
        return STATUS_READY
    return ""


def outcome_from_record(record: dict[str, Any]) -> InjectionOutcome | None:
    """把落盘的注入结果还原成 `InjectionOutcome`（没有记录就是 None）。"""
    if not record:
        return None
    return InjectionOutcome(
        ok=bool(record.get("ok")), result=str(record.get("result") or ""),
        reason=str(record.get("reason") or ""), pid=int(record.get("pid") or 0),
        injected_at=str(record.get("injected_at") or ""),
        plugin_status=str(record.get("plugin_status") or ""),
        detail=str(record.get("detail") or ""))


def plugin_state_from(state: dict[str, Any]) -> PluginState:
    """从状态字典取出插件自报情况（`status.build` 的 `plugin` / `log_tail` 两段）。"""
    return PluginState(
        data_ready=bool(state.get("data_ready")),
        status=str((state.get("plugin") or {}).get("status") or ""),
        log_tail=list(state.get("log_tail") or []))


#: 插件日志里"配置读不到"的特征（就是它把插件自己关掉的）。
_CONFIG_MISSING_HINTS = ("config.json missing", "config invalid", "config unreadable")


def _disabled_reason(plugin: PluginState | None) -> str:
    """插件自报 DISABLED_SAFE 时**按它自己的日志**给出最可能的原因。

    两种现场的原因与下一步完全不同：
      * 日志里有 `config missing/invalid` ⇒ 数据根不对（插件按 sbm.dll 位置往上两级找
        `SecondaryMotion/`），要看的是插件日志里点名的那个路径在不在；
      * 否则最常见的是"进程里还没有 GameAssembly.dll 就注入"（IL2CPP 未就绪）。
    """
    tail = " ".join(str(line) for line in ((plugin.log_tail if plugin else []) or [])).lower()
    if any(hint in tail for hint in _CONFIG_MISSING_HINTS):
        return msg("sbm.disabled_config_missing")
    return msg("sbm.disabled_not_il2cpp")


def describe_status(*, switch_on: bool, dll_present: bool, data_ready: bool,
                    outcome: InjectionOutcome | None, plugin: PluginState | None) -> tuple[bool, str]:
    """把"开关 + 在位 + 本次注入结果 + 插件自报"合成一句**如实**的三级文案。

    返回 `(ok, 文案)`。三级（任务书 §5）：
      * 注入失败 / 超时 —— 说清原因，不假装成功；
      * 注入成功但插件自报 `DISABLED_SAFE` —— 明确"插件把自己关了"，并给出最可能的原因；
      * `HOOKS_INSTALLED` —— 才是真正的"已生效"。
    """
    if not switch_on:
        return True, "已在设置里关闭乳摇注入（游戏目录与进程都不动）"
    if not dll_present:
        return False, ("sbm.dll 不在游戏目录 plugin/ 下 —— 这次注入不会发生"
                       "（依赖页点「自动安装/更新」会重新部署）")
    if not data_ready:
        return False, ("插件数据未就绪（SecondaryMotion/data/characters.default.json 缺失）"
                       "—— 插件会因配置无效自我禁用")
    # ⚠️ 插件自己报的状态**排在"本次有没有注入记录"前面**（2026-12-13）：这条链上真正的
    #    结论是插件写的（`plugin/sbm_log.txt`），而不是我们的注入调用有没有发生过 ——
    #    否则"注入过、但插件 DISABLED_SAFE"会被说成"已就位，等启动"。
    if plugin is not None and plugin.is_disabled():
        return False, _disabled_reason(plugin)
    if outcome is None:
        return True, ("sbm.dll 已就位、插件数据已就绪；本次没有注入记录"
                      "（游戏启动后会自动注入）")
    if outcome.result == RESULT_SKIPPED_ALREADY:
        return True, "进程里已有 sbm.dll，本次跳过重复注入"
    if outcome.result == RESULT_FAILED:
        return False, f"注入失败：{outcome.reason or '原因未知'}（不影响启动，下次启动会再试）"
    if outcome.result == RESULT_DISABLED_SAFE or (plugin is not None and plugin.is_disabled()):
        # ⚠️ 先看插件自己写的日志再给原因（2026-12-13 现场）：`sbm_log.txt` 里明确写着
        #    `[CFG] runtime/config.json missing/unreadable: <游戏目录>/SecondaryMotion/runtime/config.json`
        #    —— 那是**数据根**不对，不是"注入太早"。一律说"太早"会把用户引去白等。
        return False, _disabled_reason(plugin)
    status = (plugin.status if plugin is not None else "") or outcome.plugin_status
    if status in (STATUS_HOOKS, STATUS_READY):
        return True, ("注入成功，插件自报 READY（已生效）" if status == STATUS_READY
                      else "注入成功，插件自报 HOOKS_INSTALLED（钩子已装上）")
    if status == STATUS_CONFIG:
        return True, ("注入成功，插件自报 CONFIG_LOADED（配置已读，尚未装钩子 —— "
                      "进游戏后才会 PreLateTick）")
    return True, "注入成功（插件暂未自报状态，看 plugin/sbm_log.txt 确认）"


__all__ = [
    "InjectionOutcome", "PluginState", "RESULT_DISABLED_SAFE", "RESULT_FAILED",
    "RESULT_OK", "RESULT_SKIPPED_ALREADY", "STATUS_CONFIG", "STATUS_DISABLED", "STATUS_READY",
    "STATUS_HOOKS", "_disabled_reason", "describe_status", "outcome_from_record", "plugin_state_from",
    "plugin_status_of",
]
