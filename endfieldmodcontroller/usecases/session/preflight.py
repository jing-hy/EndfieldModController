# SPDX-License-Identifier: AGPL-3.0-only
"""启动预检与会话编排：风险汇集 / 启动门禁顺序 / 注入守卫链 / 失败提示。

    api/mixins/{launch,inject_guard,risk,plugins}.py   （清洗参数 → 调这里 → 映射回 js_api 形状）
                    ↓ 只依赖
    usecases/session/preflight.py                      （本文件：只判断、只排序、只拼文案）

四块内容各占一节，各自只有一个真源：

* ① 风险汇集 —— 崩溃取证 / Mod 冲突 / 注入通知 / 文件守护 / 公告原本散在四个 mixin、
  五处各自判「要不要拦」：同一件事在不同入口说法不一（「正常退出」被说成崩溃、一处报
  冲突另一处不报）。这里只留一份汇集表 + 一次「要不要拦」的判定；
* ② 启动门禁顺序 —— 一键启动做哪几步、什么条件跳过，只写在 LAUNCH_STEPS；
* ③ 注入守卫链 —— 反作弊安全模式 → 停注入 → 审计 → 备份净化 → 还原，只写在 GUARD_STEPS
  （接口层按链上位置写日志，不再各写一套先后说明）；
* ④ 组件与插件 —— 界面侧的开关编排判据（开关语义本身在 components.py）。

⚠️ 本文件不 import os / subprocess / time，也不 import adapters、api 或任何门面
（红线测试钉住）：需要「怎么动手」（调门面、起线程、读写文件）留在 mixin；这里只吃普通
dict / list / 字符串，返回判断与文案。**返回体（js_api 形状）也留在接口层** —— 这里只给
判断与字符串，不替前端定字段。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Sequence

from . import ports as session_ports

# ──────────────────────── 通用：给用户看的中文短句 ────────────────────────

#: 动作失败、门面又没说原因时的兜底（绝不能把空串或英文堆栈丢给前端）。
FAILED_NO_DETAIL = "没能完成这个动作，请重试一次；还是不行就到「日志」页把最近几行发给维护者"

#: 写配置失败（动作通常已经生效，所以是「提示」而不是「失败」）。
CONFIG_SAVE_FAILED = "改动已生效，但没写进配置文件 —— 下次启动可能按旧值来，请重启管理器后再试一次"


def failure_text(action: str, detail: Any = "") -> str:
    """一句中文 + 下一步。detail 只作补充，不代替主句（异常对象本身留给日志）。"""
    text = f"{action}没有完成，请再试一次"
    tail = str(detail or "").strip()
    if tail:
        text += f"（{tail}）"
    return text + "；还是不行就到「日志」页把最近几行发给维护者"


# ──────────────────────── ① 风险汇集 ────────────────────────

#: 三个档位：拦（必须先处理）/ 提醒（可以继续）/ 只说一声。
RISK_BLOCK = "block"
RISK_WARN = "warn"
RISK_INFO = "info"

#: 风险来源的固定顺序（前端按这个顺序弹；同一来源只出现一次）。
RISK_SOURCES: tuple[str, ...] = ("alert", "conflict", "crash", "injection", "watchdog")


@dataclass(frozen=True)
class Risk:
    """一条给用户看的前置风险（判据、文案、附带数据都在这一个对象里）。"""

    key: str
    level: str
    message: str
    detail: dict[str, Any] = field(default_factory=dict)

    def payload(self) -> dict[str, Any]:
        return {"key": self.key, "level": self.level, "message": self.message, **self.detail}


def _risk(key: str, level: str, message: str, **detail: Any) -> Risk:
    return Risk(key=key, level=level, message=message, detail=detail)


def risk_from_alerts(overview: Mapping[str, Any] | None) -> Risk | None:
    """公告里的 critical 预警：**每次点一键启动都要拦**（不记已读、没有开关）。"""
    critical = [item for item in ((overview or {}).get("critical") or [])
                if isinstance(item, Mapping)]
    if not critical:
        return None
    return _risk("alert", RISK_BLOCK,
                 f"有 {len(critical)} 条异常状态预警：先按弹窗里的说明处理，再启动",
                 count=len(critical))


def risk_from_conflicts(risks: Mapping[str, Any] | None) -> Risk | None:
    """Mod 冲突 / 崩溃记忆（crashwatch.prelaunch_risks 的结论）。

    判据（静态冲突 + 历史崩过的组合）在崩溃用例层；这里只决定**要不要拦**：blocking
    为真就必须弹确认框，让用户选「仍然启动 / 先去清理」。
    """
    data = dict(risks or {})
    conflicts = [str(item) for item in (data.get("conflicts") or [])]
    memories = [item for item in (data.get("memories") or []) if isinstance(item, Mapping)]
    if not (data.get("blocking") or conflicts or memories):
        return None
    parts: list[str] = []
    if conflicts:
        parts.append(f"{len(conflicts)} 组 Mod 资源冲突")
    if memories:
        parts.append(f"{len(memories)} 套以前崩过的组合")
    return _risk("conflict", RISK_BLOCK,
                 "这套 Mod 有风险（" + "、".join(parts) + "）：先确认要不要继续启动",
                 conflicts=conflicts, memories=memories)


def risk_from_crash_bundle(fresh: Mapping[str, Any] | None,
                           latest: Mapping[str, Any] | None = None) -> Risk | None:
    """刚生成的崩溃包 / 最近一次崩溃包 —— 只提醒，不拦（用户可能就想进去复现）。"""
    bundle = fresh or latest
    if not isinstance(bundle, Mapping) or not bundle:
        return None
    path = str(bundle.get("path") or bundle.get("zip") or "")
    return _risk("crash", RISK_WARN,
                 "上次运行留下了崩溃记录：" + (path or "见「日志」页的崩溃包"),
                 path=path)


def risk_from_injection(notice: Mapping[str, Any] | None) -> Risk | None:
    """「这局游戏没带上 ReShade / Mod」的主动告知（injecttrace.pending_notice）。

    弹过之后由前端调 dismiss_injection_notice 撤回，所以这里**不清除**。
    """
    if not isinstance(notice, Mapping) or not notice:
        return None
    return _risk("injection", RISK_INFO,
                 str(notice.get("message") or "这局游戏没带上 ReShade / Mod"),
                 key_hint=str(notice.get("key") or ""))


def risk_from_watchdog(report: Mapping[str, Any] | None) -> Risk | None:
    """文件守护：关键文件被反复删掉（多半是杀毒）。

    **只读**：只做存在性判断 + 读历史计数，不下载、不补齐（补齐是自检的事）。
    """
    if not isinstance(report, Mapping) or not report.get("alert"):
        return None
    payload = dict(report.get("alert") or {})
    labels = "、".join(str(item.get("label") or "") for item in (payload.get("items") or [])
                      if isinstance(item, Mapping))
    return _risk("watchdog", RISK_WARN,
                 "关键文件不见了" + (f"：{labels}" if labels else "")
                 + " —— 多半是杀毒软件删除，请把管理器目录加进白名单",
                 alert=payload)


def collect_risks(*risks: Risk | None) -> list[Risk]:
    """按 RISK_SOURCES 的固定顺序收拢（空项丢掉，同一来源只留一条）。"""
    found = {item.key: item for item in risks if item is not None}
    return [found[key] for key in RISK_SOURCES if key in found]


def blocking_risks(risks: Iterable[Risk]) -> list[Risk]:
    """真正要**拦下来**的那几条 —— 「要不要拦」只在这一处判。"""
    return [item for item in risks if item.level == RISK_BLOCK]


def launch_blocked(risks: Iterable[Risk]) -> bool:
    """一键启动该不该先弹确认框（有 block 就必须弹）。"""
    return bool(blocking_risks(list(risks)))


def block_message(risks: Iterable[Risk]) -> str:
    """拦下来时给用户的话：说清**是什么**、**下一步做什么**。"""
    blockers = blocking_risks(list(risks))
    if not blockers:
        return ""
    head = "；".join(item.message for item in blockers)
    return (head + "\n\n可以先到「设置 → 还原游戏本体」清一遍，"
            "或把冲突里的某个 Mod 先取消勾选，再启动。")


def risk_summary(risks: Iterable[Risk]) -> dict[str, Any]:
    """汇集后的形状：前端一次拿全（按顺序、带拦截结论）。"""
    items = list(risks)
    return {
        "risks": [item.payload() for item in items],
        "blocking": len(blocking_risks(items)),
        "blocked": launch_blocked(items),
        "message": block_message(items),
    }


def alerts_verdict(overview: Mapping[str, Any] | None, fallback_hold: int) -> dict[str, Any]:
    """prelaunch_alerts 的三件套（有 critical 就必须强制确认、前端要强制停留）。"""
    data = dict(overview or {})
    critical = [item for item in (data.get("critical") or []) if isinstance(item, Mapping)]
    return {
        "blocking": bool(critical),
        "alerts": critical,
        "hold_seconds": int(data.get("hold_seconds") or fallback_hold),
    }


def announcements_after_seen(current: Sequence[Mapping[str, Any]],
                             ids: Sequence[str] | None
                             ) -> tuple[list[Mapping[str, Any]], int]:
    """弹过的公告标记已读后，本地那份缓存该剩哪些（只对 info/warning 有意义）。"""
    seen = {str(item) for item in (ids or [])}
    left = [item for item in current if str(item.get("id")) not in seen]
    return left, len(left)


def conflict_report(state: Mapping[str, Any] | None) -> dict[str, Any]:
    """冲突结论的读回形状（自检没写过就返回空）。

    ok 不是 False 代表「这份结论没算成」—— 那种情况必须当成**没有结论**，否则界面会拿
    半份数据让用户去关 Mod。
    """
    data = dict(state or {})
    conflicts = [str(item) for item in (data.get("conflicts") or [])]
    groups = [item for item in (data.get("groups") or []) if isinstance(item, Mapping)]
    if data.get("ok") is not False:
        conflicts, groups = [], []
    return {"ok": True, "groups": groups, "conflicts": conflicts,
            "checked_at": str(data.get("at_text") or "")}


@dataclass(frozen=True)
class ConflictPlan:
    """按用户选的「要保留」算出该取消勾选谁（空 refuse + 空 drop = 什么都不用做）。"""

    refuse: str = ""
    drop: tuple[str, ...] = ()
    remaining: tuple[str, ...] = ()
    keep: tuple[str, ...] = ()


def conflict_plan(report: Mapping[str, Any] | None, keep: Sequence[str] | None,
                  selected: Sequence[str] | None) -> ConflictPlan:
    """只改**勾选**（selected_mods），绝不动用户的 Mod 库（数据安全红线）。

    没有可处理的冲突时如实拒绝 —— 而不是「看起来点了、其实什么都没变」。
    """
    keep_ids = {str(item) for item in (keep or []) if str(item)}
    involved: list[str] = []
    for group in (report or {}).get("groups") or []:
        for entry in group.get("mods") or []:
            mod_id = str((entry or {}).get("id") or "")
            if mod_id:
                involved.append(mod_id)
    involved = list(dict.fromkeys(involved))
    if not involved:
        return ConflictPlan(
            refuse="当前没有可以自动处理的冲突（可能已经清过，或是手动放进 Mods 的目录）")
    drop = tuple(mod_id for mod_id in involved if mod_id not in keep_ids)
    remaining = tuple(str(item) for item in (selected or []) if str(item) not in set(drop))
    return ConflictPlan(drop=drop, remaining=remaining, keep=tuple(sorted(keep_ids)))


def alert_choice(action: str) -> tuple[str, str]:
    """异常状态弹窗里用户选的动作 + 那行日志：restore / hold / launch（其余按「仍然启动」）。"""
    raw = str(action or "").strip().lower()
    label = {"restore": "还原配置", "hold": "保持配置但不启动"}.get(raw, "仍然启动")
    return (raw if raw in ("restore", "hold") else "launch", label)


def antivirus_failure(ports: session_ports.Ports) -> dict[str, Any]:
    """杀毒检测失败时的降级形状 —— 这条线坏掉绝不能影响启动。"""
    return {"supported": False,
            "note": "检测失败：这条线暂时不可用，重启管理器后再试一次",
            "detections": [], "missing": [], "exclusions": [], "wanted": [],
            "applied": None, "admin": False}

# ──────────────────────── ② 启动门禁顺序 ────────────────────────


@dataclass(frozen=True)
class LaunchStep:
    """一键启动的一步：做什么（key 派发到接口层）+ 什么条件跳过。"""

    key: str
    label: str
    #: 热重载要不要跑这一步（热重载只重铺 Mod，见 HOT_RELOAD_NOTE）。
    in_hot_reload: bool = False
    #: 游戏正在运行时跳过（文件被占用，跑了也只是刷错误）。
    skip_when_running: bool = False
    #: 跳过时给用户看的那句话（空串 = 不会因条件被跳过）。
    skip_message: str = ""


#: 一键启动要做的事，**顺序只写这一处**。
#:
#: 为什么是这个顺序（每一条都是踩过的）：
#:
#:   1. manual_mods —— 先把用户手动丢进 Mod 库的目录收编，后面的 staging 才数得到它们；
#:   2. components —— 随包资产（离线、秒级）+ 只补**缺失**的在线组件（不联网、不拖慢
#:      启动）；游戏在跑时跳过（WinError 5 / WinError 32 全是这一步撞出来的）；
#:   3. injections —— 必须用 launcher.ensure_injections（它内部写注入库并同步签名），
#:      别换成 initialize.ensure_all：后者只管文件层、**不写注入库**；
#:   4. stage —— 重铺 staging（热重载唯一要跑的一步）。
LAUNCH_STEPS: tuple[LaunchStep, ...] = (
    LaunchStep("manual_mods", "收编手动 Mod"),
    LaunchStep(
        "components", "补齐随包资产与在线组件",
        skip_when_running=True,
        skip_message=("游戏正在运行 —— 跳过补资产/补组件（文件被占用，这一步只会刷失败；"
                      "退出游戏后再点「一键启动」）"),
    ),
    LaunchStep("injections", "同步 XXMI 注入库并做初始化自检"),
    LaunchStep("stage", "按当前勾选重铺 Mod（staging）", in_hot_reload=True),
)

#: 热重载为什么不走 prepare_launch：那会跑 ensure_all 展开 nvngx_dlssnr.dll（103 MB，实测
#: 4 秒），而游戏正跑着、那些文件本来就被占用（WinError 5 / WinError 32）—— 用户报的
#: 「卡一下」就是这么来的，而且对热重载毫无用处（进程已经加载完了，磁盘上换掉也不会重读）。
HOT_RELOAD_NOTE = "热重载只重铺 Mod + 发 F10（不展开 103 MB 资产、不碰被占用的文件）"

#: 热重载的游戏没在跑时给用户的话（不做任何动作，免得以为「点了没反应」）。
HOT_RELOAD_NOT_RUNNING = ("终末地当前没有运行 —— 先点「一键启动」；"
                          "热重载只对运行中的游戏生效")

#: 重复请求时返回体里的那句话（前端照它显示「正在进行中」）。
LAUNCH_DUPLICATE_MESSAGE = "启动流程正在进行中（已忽略这次重复请求）"

#: 皮肤总开关关着时那句日志。
PREPARE_SKIN_OFF_LOG = "皮肤 Mod 已关闭：本次生成控制器不放入任何皮肤（Mods 会清空）"


def launch_plan(*, hot_reload: bool, game_running: bool) -> list[tuple[LaunchStep, str]]:
    """这次启动要跑哪几步：返回 (步骤, 跳过原因)；跳过原因空串 = 该跑。

    接口层照这个派发，别另写一套 if —— 顺序与跳过条件都在 LAUNCH_STEPS 上。
    """
    plan: list[tuple[LaunchStep, str]] = []
    for step in LAUNCH_STEPS:
        if hot_reload and not step.in_hot_reload:
            plan.append((step, HOT_RELOAD_NOTE))
        elif step.skip_when_running and game_running:
            plan.append((step, step.skip_message))
        else:
            plan.append((step, ""))
    return plan


def prepare_selection(selection: Iterable[str] | None,
                      effective: Sequence[str]) -> list[str]:
    """没显式传选择时沿用「真正要 stage 的那批」（皮肤总开关关掉时它是空）。

    这样无参调用（CLI / 自检）不会把选择清空，也不会出现「一键启动关了皮肤、再点一次
    生成控制器又把它装回去」。
    """
    return list(effective) if selection is None else list(selection)


def persist_selection(efmi_injection: bool, selected: Sequence[str]) -> list[str] | None:
    """皮肤总开关关着返回 None（别把用户自己的勾选清掉，否则界面上勾选全都没了）。"""
    return list(selected) if efmi_injection else None


def hot_reload_message(sent: Mapping[str, Any]) -> str:
    """热重载给用户的那句话（发 F10 成功/失败两种口径）。"""
    data = dict(sent or {})
    if data.get("ok"):
        return f"已热重载：配置已重铺 + 已向 {data.get('window')!r} 发送 F10"
    return str(data.get("message") or "热重载失败")


def asset_row(item: Any) -> dict[str, Any]:
    """随包资产一行（ensure_all 的返回项 → 前端能读的形状）。"""
    return {"name": item.name, "group": item.group,
            "status": item.status, "message": item.message}


def component_row(item: Mapping[str, Any]) -> dict[str, Any]:
    """在线组件一行（ensure_all 的返回项 → 前端能读的形状）。"""
    return {"key": item.get("key", ""), "status": item.get("status", ""),
            "message": item.get("message", "")}


def component_step_errors(asset_error: Any = "", component_error: Any = "") -> list[str]:
    """两类失败各自独立收账（一边失败不影响另一边）。"""
    errors: list[str] = []
    if asset_error:
        errors.append(f"随包资产：{asset_error}")
    if component_error:
        errors.append(f"在线组件：{component_error}")
    return errors


#: 强制关闭游戏时要处理的进程名（按顺序）。
FORCE_CLOSE_IMAGES: tuple[str, ...] = ("Endfield.exe", "migoto_loader2.exe", "loader.exe")
#: taskkill 说明「本来就没在跑」的输出特征 —— 那不是错误，不该报给用户。
FORCE_CLOSE_SILENT = ("not found", "No tasks", "没有运行", "没有找到", "找不到")


def force_close_outcome(returncode: int, stdout: str) -> tuple[bool, str]:
    """taskkill 的结果归类：返回 (成功了没, 错误文案)；本来就没在跑不算错。"""
    if returncode == 0:
        return True, ""
    output = str(stdout or "").strip()
    if any(marker in output for marker in FORCE_CLOSE_SILENT):
        return False, ""
    return False, output


#: 查「XXMI 还在不在跑」时没配置路径的那句话。
XXMI_NOT_CONFIGURED = "未配置 XXMI Launcher"
#: 游戏进程名（两种写法都认：带 .exe 与不带）。
GAME_IMAGE_NAMES: tuple[str, ...] = ("Endfield.exe", "Endfield")

# ──────────────────────── ③ 注入守卫链 ────────────────────────


@dataclass(frozen=True)
class GuardStep:
    """守卫链上的一步：只登记给用户看的名字（顺序由 GUARD_STEPS 定）。"""

    key: str
    label: str


#: 注入守卫这条链的顺序，**只写这一处**：
#: 反作弊安全模式 → 停注入 → 审计 → 备份净化 → 还原。
#:
#: 为什么是这五步：
#:   * 先立安全模式 —— 它一开，注入库就不再列 ReShade 底座，后面的「停注入」才停得住；
#:   * 再停注入 —— 把已经在游戏目录里的 proxy / plugin 搬走；
#:   * **然后才审计** —— 审计要查的是「清完之后还剩什么」，顺序反了会把刚搬走的又报一遍；
#:   * 「备份净化」是一步 —— 搬之前先整体备份（只移动、可还原），所以它俩拆不开；
#:   * 还原永远在最后 —— 前面任何一步没做完都不该先还原。
GUARD_STEPS: tuple[GuardStep, ...] = (
    GuardStep("safe_mode", "反作弊安全模式"),
    GuardStep("stop_injection", "停注入"),
    GuardStep("audit", "审计游戏目录"),
    GuardStep("purge", "备份净化"),
    GuardStep("restore", "还原"),
)

#: 还原时游戏正在运行 —— 直接拒绝（运行中搬 proxy/dll 会因占用失败，而「部分成功」
#: 正是「还原完 poser 还注入」那次误判的来源）。
RESTORE_RUNNING_REFUSAL = (
    "终末地正在运行 —— 还原要移动游戏目录里的 proxy 与插件 dll，运行中会因占用失败。\n\n"
    "请先退出游戏，再点一次「还原游戏本体」。"
)

#: 还原为原版后要关掉的开关（下次启动铺不铺的唯一依据）。只清文件不关开关，用户会以为
#: 还原无效 —— 下一次「一键启动」又原样铺回去（2026-11-29 用户实测报的就是这个）。
VANILLA_SWITCH_KEYS: tuple[str, ...] = (
    "poser_injection",
    "secondary_motion_injection",
    "minimal_injection",
    "dlss5_addon_enabled",
    "firstperson_addon_enabled",
)
#: 另外单独补的那个总闸键。
VANILLA_EXTRA_KEY = "reshade_disabled"


def guard_stage(key: str) -> str:
    """链上位置（日志前缀）：亮出「第几步/共几步」，事后能按时间线读顺序。"""
    order = tuple(step.key for step in GUARD_STEPS)
    if key not in order:
        return f"注入守卫[{key}]"
    index = order.index(key) + 1
    return f"注入守卫[{index}/{len(order)} {GUARD_STEPS[index - 1].label}]"


def vanilla_switch_keys(getter: Any) -> list[str]:
    """还原为原版后该关哪些开关：只列**当前开着**的（幂等；空列表 = 不用写盘）。

    这些开关是**下次启动铺不铺**的唯一依据：只清文件不关开关，用户点完还原看起来
    「游戏干净了」，下一次「一键启动」又原样铺回去，他就以为还原无效。
    """
    keys = [key for key in VANILLA_SWITCH_KEYS if bool(getter(key))]
    if not bool(getter(VANILLA_EXTRA_KEY)):
        keys.append(VANILLA_EXTRA_KEY)
    return keys


def switches_disabled_suffix(disabled: Sequence[str]) -> str:
    """净化成功后那半句：告诉用户「下次启动不会再铺回来」。"""
    if disabled:
        return (f"；已同时关闭 {len(disabled)} 个注入开关"
                f"（{'、'.join(str(item) for item in disabled)}），下次启动不会再铺回来")
    return "；注入开关本来就是关的，下次启动不会铺回来"


def audit_extras(findings: Any, multi_instance: int) -> dict[str, Any]:
    """「游戏目录体检」必须补上的两个字段（数据本来就有，只是审计没给）。

    2026-10-04 修前后端不匹配：设置页结果框读 injections / multi_instance，而 audit 只给
    findings / counts ⇒ 界面上恒显示「第三方注入文件：0 个」、多实例警告永不出现。
    """
    return {"injections": len(findings or []), "multi_instance": int(multi_instance or 0)}


def clean_injection_logs(result: Mapping[str, Any]) -> list[str]:
    """「停注入」那一步的留痕（禁用了哪些 / 恢复了哪些 / 哪些 plugin payload 被停）。"""
    lines = [f"game injection disabled: {item}" for item in (result.get("disabled") or [])]
    lines += [f"game module restored: {item}" for item in (result.get("restored") or [])]
    lines += [f"plugin payload disabled: {item}" for item in (result.get("plugins") or [])]
    return lines


def cleared_injections_message(result: Mapping[str, Any]) -> str:
    """清除完第三方注入后给用户的话（搬走几项、备份在哪、怎么撤回）。"""
    moved = result.get("moved") or []
    if not moved:
        return ""
    return (f"已清除 {len(moved)} 项第三方注入；备份在 {result.get('backup_dir')}"
            "（同页「撤销清除」可原样放回）")


def _basename(path: Any) -> str:
    text = str(path or "").replace(chr(92), "/")
    return text.rsplit("/", 1)[-1] if text else ""


def restore_incomplete_message(*, errors: Sequence[Any],
                               holders: Mapping[str, Sequence[Mapping[str, Any]]],
                               killed: Sequence[int], locked: bool) -> str:
    """还原没做完时的整段说明：谁锁着哪个文件、下一步该关掉哪个进程。

    用户 2026-11-29 原话「加个进程追踪，提示要关掉哪个」：真正锁文件的是游戏目录自带的
    PlatformProcess.exe —— 它不在托盘里、名字也不在任何名单中，用户只能瞎猜。
    """
    head = f"还原没有完成：{len(errors)} 项没移走。"
    if holders:
        lines = [
            f"{row.get('name') or '未知程序'}（PID {row.get('pid')}）锁着 {_basename(path)}"
            for path, rows in holders.items() for row in rows
        ]
        head += "\n\n占用它们的是：\n· " + "\n· ".join(lines[:8])
        if killed:
            head += f"\n\n已结束其中 {len(killed)} 个进程，请再点一次「还原游戏本体」。"
        else:
            head += ("\n\n上面的进程本程序没能结束（可能是受保护进程）。请在任务管理器里把"
                     "它们结束掉，或者重启电脑，再点一次「还原游戏本体」。")
    elif locked:
        head += ("\n\n这些文件正被其它进程占用，但查不出具体是哪个（可能来自系统服务或杀毒"
                 "软件）。把官方启动器彻底退出（托盘也要退）后再点一次「还原游戏本体」。")
    elif errors:
        head += "请退出游戏、关闭启动器后重试。"
    detail = ("\n· " + "\n· ".join(str(item) for item in errors[:8])) if errors else ""
    return head + detail


def blocked_pids(holders: Mapping[str, Sequence[Mapping[str, Any]]],
                 allowed: Iterable[str]) -> list[int]:
    """哪些持锁进程属于「还原本来就该收掉的」那几个（按 pid 去重）。

    其它的只列出来让用户自己关 —— 本程序不替用户结束不相干的进程。
    """
    names = {str(name).lower() for name in allowed}
    return sorted({
        int(row.get("pid") or 0)
        for rows in holders.values() for row in rows
        if str(row.get("name") or "").lower() in names and int(row.get("pid") or 0) > 0
    })


@dataclass(frozen=True)
class PersistPlan:
    """「拨动即装卸」之后要不要把开关写进配置。"""

    write: bool = False
    result: dict[str, Any] = field(default_factory=dict)


def persist_decision(result: Any) -> PersistPlan:
    """写配置的判据 = **「动作确实发生了」或「明确成功」**。

    * ok=True（含「本来就是目标状态、无需改动」这种幂等成功）⇒ 写；
    * ok=False 但 actions 非空（做了一半，例如「找不到 sbm 注入源」时仍写好了管理器配置）
      ⇒ **也写** —— 用户点的就是「开/关」，他的意愿必须被记下，否则下次自检会按旧配置
      把它反向做回去；遗留问题由 message / warnings 告知；
    * 失败且什么都没做（未定位到游戏目录、dll 被游戏占用…）⇒ 一个字都不改，前端把开关
      拨回原位；这里负责把原因补成**人话**（remove_injection 失败时原本只有 warnings，
      界面只能弹「未知原因」）。
    """
    data = dict(result) if isinstance(result, Mapping) else {"ok": True}
    warnings = [str(item) for item in (data.get("warnings") or [])]
    ok = data.get("ok", True) is not False
    acted = bool(data.get("actions"))
    if ok or acted:
        return PersistPlan(write=True, result=data)
    message = str(data.get("message") or "").strip()
    data["message"] = message or ("；".join(warnings) if warnings else FAILED_NO_DETAIL)
    return PersistPlan(write=False, result=data)


def official_verify_message(verify: Mapping[str, Any], remaining: Sequence[Any]) -> str:
    """复检的结论：**下载完再检查大小**，还对不上就指向官方启动器。

    用户 2026-12-04 的口径：修复进度要能在下载页看见、跑完再检查大小，还对不上就提示
    「可能存在其他未完全还原项，请通过官方启动器修复剩余部分」。
    """
    if verify.get("ok"):
        return "官方文件已修复完成：游戏目录与官方一致"
    if str(verify.get("state") or "") in ("no_game_dir", "official_unknown", "error"):
        return str(verify.get("message") or "复检失败")
    return (f"还有 {len(remaining)} 个文件与官方不一致 —— 可能存在其他未完全还原项，"
            "请通过官方启动器修复剩余部分")


# ──────────────────────── ④ 组件与插件（界面侧编排） ────────────────────────

#: 轻量版不含 ReShade：连下载都不做（本版本没有这个能力，也不写配置）。
LITE_RESHADE_REFUSAL = "轻量版不含 ReShade 相关功能"

#: update_component 认的名字（认不出 = 报未知组件，而不是静默什么都不做）。
UPDATE_COMPONENT_NAMES: tuple[str, ...] = ("reshade", "secondary_motion", "jiggle_efmi")


def update_component_rows(report: Mapping[str, Any],
                          display: Mapping[str, str]) -> list[dict[str, Any]]:
    """把 updates.check_updates 的分段结果压成一张列表（前端直接渲染）。

    ⚠️ 2026-10-18 补（接 RabbitFX 时发现）：接口一直返回分段 dict，而设置页与依赖页都在找
    r.components —— 找不到就当成「没有可检查的组件」⇒ 用户点「检查组件更新」什么都看不到。
    接进来的组件等于白接。
    """
    rows: list[dict[str, Any]] = []
    for key, label in display.items():
        row = (report or {}).get(key)
        if isinstance(row, Mapping):
            rows.append(update_component_row(row, key, str(label)))
    builtin = (report or {}).get("builtin")
    if isinstance(builtin, Mapping):
        for key, row in builtin.items():
            if isinstance(row, Mapping):
                rows.append(update_component_row(row, str(key), str(key)))
    return rows


def update_component_row(row: Mapping[str, Any], key: str, display: str) -> dict[str, Any]:
    """一行组件更新信息（表里没有显示名时退回用 key）。"""
    return {
        "key": key,
        "display": str(row.get("display") or display or key),
        "current": str(row.get("current") or ""),
        "latest": str(row.get("latest") or ""),
        "update_available": bool(row.get("update_available")),
        "installed": bool(row.get("installed") or row.get("current")),
    }


def jiggle_up_to_date(current: Any, latest: Any, parse_version: Any = None) -> bool:
    """本地已是最新就不用下（一个字节都不下）。

    parse_version 由接口层传进来 —— 领域层不认识 version 门面（也不该 import 它）。
    """
    if not current or parse_version is None:
        return False
    return bool(parse_version(latest) <= parse_version(current))


def jiggle_no_asset_message(repo: str) -> str:
    return f"上游 {repo} 的 Release 里没有可用的纯 Mod 包（请稍后再试，或到上游仓库手动下载）"


def poser_needs_pack(pack_ready: Any) -> bool:
    """安装包不在位才去取；在位就一个字节都不下。

    2026-10-03 第二次修（用户：「mmd 的 Mod 的开关关了之后再点就打不开了」）：无条件
    force=True 的副作用是每点一次「开」都要重下整个安装包，网络一慢开关就又打不开。
    """
    return not bool(pack_ready)


def poser_pack_failed(pack: Mapping[str, Any] | None) -> bool:
    """本地没有、下载也失败 ⇒ 如实报错，别再往下走（否则失败会被下一步掩盖）。"""
    return bool(pack) and not pack.get("ok") and not pack.get("status")


def poser_log_missing(path: Any) -> dict[str, Any]:
    """「功能还没用过」不是错误：ok=True + missing=True，前端按普通提示展示。

    以前这里回 ok=False，设置页的 run() 每次都弹一条**红色** toast，连点几次就把界面糊满。
    """
    return {"ok": True, "missing": True,
            "message": "还没有 Poser 日志（进过一次游戏才会有）",
            "lines": [], "path": str(path)}


def component_install_failed(key: str, detail: Any) -> dict[str, Any]:
    return {"ok": False, "changed": False, "key": key,
            "message": failure_text(f"安装 {key}", detail)}


def unknown_component(name: str) -> dict[str, Any]:
    return {"ok": False, "message": f"未知组件：{name}（刷新界面后再试一次）"}


def firstperson_sync_log(result: Mapping[str, Any]) -> str:
    """第一人称设置写进「生效那份」ReShade.ini 之后的日志（有改动才留痕）。

    用户 2026-10-04 原话：「这个要加进一键下载流程里，每次下载第一人称 mod 时都要改」。
    只靠一键启动不够 —— 用户完全可能装完直接进游戏，那时生效那份 ini 还是出厂值
    （Language=0 英文、Font 空 ⇒ 中文画方块）。
    """
    if not (result.get("enhancer") or result.get("style") or result.get("created")):
        return ""
    return ("第一人称设置已随组件安装写入生效那份 ReShade.ini"
            f"（第一人称 {result.get('enhancer', 0)} 项、字体 {result.get('style', 0)} 项）")
