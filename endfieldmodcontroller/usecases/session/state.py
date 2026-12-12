# SPDX-License-Identifier: AGPL-3.0-only
"""会话状态：界面读到的状态从哪来、什么时候失效、什么时候重算。

这一层只做**判断**（该不该清缓存、首启算不算"没初始化"、总闸与开关对不上怎么收敛、
预热按什么顺序收尾），不碰任何 IO：需要"动手"的地方由接口层把动作/事实传进来。
"""
from __future__ import annotations

from typing import Any, Callable, Iterable

from ...messages import msg
from . import ports as session_ports

#: 预热收尾的**唯一顺序**（接口层按这个列表派发，别再在 mixin 里另写一遍）。
#:
#: 顺序有讲究，别重排：
#:   * `scan_library` 抢在"界面就绪"之前 —— 首屏 `get_state()` 进来时缓存已经填好，
#:     用户不用等列表（2026-10-07 实测反馈）；
#:   * 其余都要先等 `ui_ready`，否则会和"创建窗口 + WebView2 加载"抢 CPU；
#:   * `store_index` 排最后：它只发起线程、不等待，商城页轮询的是同一条任务状态；
#:   * `update_check` 收尾才联网（首屏只"举手"，见 `RequestUpdateRefresh`）。
WARM_UP_STEPS: tuple[str, ...] = (
    "scan_mods",
    "ui_ready",
    "autofill_config",
    "cleanup_selfupdate",
    "character_sync",
    "sbm_data_sync",
    "mod_backup",
    "alerts",
    "file_watchdog",
    # 商城的「已安装」名单：库扫描之后建一次（用户要求启动时就备好），
    # 排在 store_index 之前，商城页第一次打开就有数。
    "installed_index",
    "store_index",
    "update_check",
)


# ─────────────────────────── Mod 列表缓存 ───────────────────────────


def mods_generation(ports: session_ports.Ports) -> int:
    """当前缓存代次（`getattr` 兜底由 State 端口负责）。"""
    return int(ports.state.get("mods_gen", 0) or 0)


def invalidate_mods(ports: session_ports.Ports) -> None:
    """只让 Mod 列表缓存失效。

    **绝不能顺手清任务表**（`dep_task` / `store_task`）：那是下载/索引任务的进度状态，
    跟 Mod 列表没关系。用户"切个页面"就会触发重扫，清了任务表 ⇒ 正在跑的后台线程
    下一句访问就崩，界面上就是"切个页面下载就从头再来"。
    """
    ports.state.set("mods_cache", None)
    ports.state.set("mods_gen", mods_generation(ports) + 1)
    # 商城卡片的「已安装」名单**跟着库走**：库一变（下载入库 / 移出 / 删除 / 重命名 /
    # 导入）就必须重算，否则用户会看到"库里明明有，商城还标着要下载"（2026-12-12）。
    ports.state.set("installed_rows", None)


def installed_rows_snapshot(ports: session_ports.Ports, build: Callable[[], Any],
                           lock: Any) -> Any:
    """商城「已安装」用的**库中 Mod 名单**（带缓存；规则与 mods_snapshot 完全一致）。

    用户 2026-12-12 要求「启动和 Mod 库变更时刷新一份库中 mod 列表」：名单在启动预热时
    建一次、被 invalidate_mods 清掉后下次要用时重建 —— 商城页每次滚动都读它，
    不该每次都把整个库重读一遍（每个 Mod 还要读一次 download-info.json）。
    代次校验照抄 Mod 列表那份：扫描期间库变了就丢掉这份结果重来。
    """
    cached = ports.state.get("installed_rows")
    if cached is not None:
        return cached
    with lock:
        cached = ports.state.get("installed_rows")
        if cached is not None:
            return cached
        while True:
            generation = mods_generation(ports)
            result = build()
            if generation == mods_generation(ports):
                ports.state.set("installed_rows", result)
                return result


def mods_snapshot(ports: session_ports.Ports, scan: Callable[[], Any],
                  lock: Any) -> Any:
    """Mod 列表（带缓存）。**并发安全 + 不许写回过期结果**。

    预热线程会在"界面就绪之前"先扫一次，于是会有"预热正在扫、同时有人 invalidate"
    的窗口：不管它，预热那次扫出来的**旧列表**会盖在 invalidate 之后 ⇒ 用户看到的是
    加 Mod 之前的状态。代次号就是干这个的：扫描期间代次变了 ⇒ 这份结果作废、重扫。
    """
    cached = ports.state.get("mods_cache")
    if cached is not None:
        return cached
    with lock:
        cached = ports.state.get("mods_cache")
        if cached is not None:
            return cached
        while True:
            generation = mods_generation(ports)
            result = scan()
            if generation == mods_generation(ports):
                ports.state.set("mods_cache", result)
                return result


# ─────────────────────────── 首启 / 待更新 ───────────────────────────


def first_run_report(components: dict[str, Any], controller_ready: bool,
                     onboarding_done: bool) -> dict[str, Any]:
    """首启判定：三个内置组件里**任何一个没装**（或控制器产物没生成）就算未初始化。

    `missing_required` 只收 `required` 的（XXMI / XXMI-Libs / EFMI）—— 前端点
    「一键启动」前先看它，有就直接跳「下载」页；Poser 是可选插件，不进这个清单。
    """
    missing = [key for key, item in (components or {}).items() if not item.get("present")]
    missing_required = [key for key, item in (components or {}).items()
                        if item.get("required") and not item.get("present")]
    return {
        "first_run": bool(missing) or not controller_ready,
        "missing_components": missing,
        "missing_required": missing_required,
        "onboarding_done": bool(onboarding_done),
    }


def app_update_entry(version: str, repo: str, install_dir: str,
                     peek: dict[str, Any]) -> dict[str, Any]:
    """把"管理器自己"当成一项可更新的依赖（置顶显示）—— 只用磁盘缓存拼状态文案。

    ⚠️ 这里**绝不发网络请求**：它被 `get_state()` 调用，而 `get_state()` 跑在 GUI 线程上。
    """
    entry: dict[str, Any] = {
        "display": "EndfieldModController（本管理器）",
        "source": repo,
        "install_dir": install_dir,
        "present": True,
        "required": True,
        "needed": False,
        "enabled": True,
        "version": version,
        "status": f"v{version}",
        "is_app": True,
    }
    latest = str(peek.get("latest") or "")
    entry["latest"] = latest
    entry["update_available"] = bool(peek.get("update_available"))
    if peek.get("error"):
        entry["status"] = f"v{version}（检查失败：{str(peek['error'])[:40]}）"
    elif peek.get("update_available"):
        entry["status"] = f"v{version} → v{latest} 可更新"
        entry["needed"] = True
    elif latest:
        entry["status"] = f"v{version} 已是最新"
    return entry


# ─────────────────────────── 总闸一致性 ───────────────────────────


def master_switch_conflicts(config: Any, dependents: Iterable[str]) -> list[str]:
    """总闸开着时，依赖它的那几个开关**必须都是"关"**；返回这次要纠正的键。

    为什么配置会不一致：老版本里总闸默认关、统一管理器默认开 ⇒ 用户升级后就是
    "两个都为真"，而 `set_reshade_disabled()` 只在用户点它的那一刻收敛其它开关，
    配置自己不会回头纠正 ⇒ 界面一直显示成两个都开着（底座其实不注入，但看着自相矛盾）。

    幂等：一致时返回空列表（调用方据此**不写盘**）。
    """
    if not bool(getattr(config, "reshade_disabled", False)):
        return []
    return [key for key in dependents if bool(getattr(config, key, False))]


def master_switch_message(changed: Iterable[str]) -> str:
    return ("「禁用所有 ReShade 注入」开着 → 已把依赖它的开关收敛为关："
            + "、".join(changed))


# ─────────────────────────── 自动检测回填 ───────────────────────────


def autodetect_fill(detected: dict[str, Any], current: dict[str, Any]
                    ) -> tuple[dict[str, str], dict[str, str]]:
    """只回填**当前为空**的字段 —— 不覆盖用户显式填过的路径。

    返回 `(filled, skipped)`：`skipped` 是"检测到了但已有值"，只报告、不覆盖。
    """
    filled: dict[str, str] = {}
    skipped: dict[str, str] = {}
    for key, value in (detected or {}).items():
        if not value:
            continue
        if str(current.get(key, "") or "").strip():
            skipped[key] = value
        else:
            filled[key] = value
    return filled, skipped


def autodetect_message(filled: dict[str, str]) -> str:
    return msg("state.autodetect_filled", names="、".join(filled)) if filled else msg("state.autodetect_nothing")


# ─────────────────────────── 面板状态 ───────────────────────────


def panel_status(backend: str, enabled: bool, ready: bool, path: str,
                 hotkey: str, actions_present: bool, reshade_status: dict[str, Any] | None = None
                 ) -> dict[str, Any]:
    """统一面板状态（启动页与设置页共用的**唯一判断**）。

    2026-11-29：默认载体是**外部覆盖层**，ReShade addon 只在用户把
    `panel_backend="reshade"` 时才用。前端只读 `ready` 与 `message`，其余字段按载体补齐。
    """
    if backend == "overlay":
        if not enabled:
            return {
                "backend": "overlay", "enabled": False, "ready": False, "possible": False,
                "reason": msg("state.panel_switch_off"), "path": path, "hotkey": hotkey,
                "message": msg("state.panel_closed_reopen_in_settings"),
                "addon_present": False, "actions_present": actions_present,
            }
        return {
            "backend": "overlay", "ready": ready, "possible": ready,
            "reason": "" if ready else msg("state.panel_missing_frontend_artifact", path=path), "path": path, "hotkey": hotkey,
            "message": (msg("state.panel_overlay_ready", hotkey=hotkey)
                        if ready else msg("state.panel_unavailable_missing", path=path)),
            "addon_present": False, "actions_present": actions_present,
        }
    if backend == "off":
        return {"backend": "off", "ready": False, "possible": False, "reason": msg("state.panel_backend_off_reason"),
                "message": msg("state.panel_closed_backend_off")}
    status = dict(reshade_status or {})
    status["backend"] = "reshade"
    status["message"] = ("统一面板（ReShade 内）已经就位" if status.get("ready")
                         else f"统一面板（ReShade 内）不可用：{status.get('reason') or '未就绪'}")
    return status


# ─────────────────────────── 选择裁剪 ───────────────────────────


def split_selection(current: Iterable[Any], existing: Iterable[str]
                    ) -> tuple[list[str], list[str]]:
    """把"库里已经没有了、但还留在勾选里"的 id 拆出来。

    用户 2026-10-01 原话：「如果手动删 mod 库中文件，会导致 mod 库选中 0 个，但是启动
    提示崩溃风险」—— `selected_mods` 是上一次的快照，删了文件就再也对不上。
    """
    existing_set = set(existing)
    kept = [str(item) for item in current if str(item) in existing_set]
    dropped = [str(item) for item in current if str(item) not in existing_set]
    return kept, dropped


def stale_staging_names(current_names: Iterable[str], kept_ids: set[str],
                        expected: Iterable[str], mods_resolved: bool) -> list[str]:
    """staging 里那些**与当前勾选对不上**的 `MC_*` 目录名（空勾选时 = 全部）。

    `expected` 由接口层用 `core.safe_name` 算好传进来（领域层不认识那个门面）。
    反查失败（`mods_resolved=False`）时**不动 staging** —— 宁可留着，也不误删。
    """
    names = [str(name) for name in current_names]
    if not names:
        return []
    if not kept_ids:
        return names
    if not mods_resolved:
        return []
    wanted = set(expected)
    return [name for name in names if name not in wanted]


def selection_prune_message(dropped: list[str], kept_count: int) -> str:
    return msg("state.selection_prune", dropped=len(dropped), kept=kept_count)


def stale_staging_message(stale: list[str], staging_path: Any) -> str:
    return msg("state.stale_staging", count=len(stale), path=staging_path)


# ─────────────────────────── 快照装配的零散判断 ───────────────────────────


def component_addon_echo(config: Any) -> dict[str, Any]:
    """`get_state().component_addon_status.config` —— **前端唯一能读到它们的路径**。

    2026-10-06 我连着改错两次才定位：这里以前硬编码两个键，而 `component_addon_status()`
    是**另一个同名方法**（前端根本不读它）⇒ 字段加在那儿等于没加 ⇒ 40 系那一行仍然是灰的。
    """
    return {
        "dlss5_addon_enabled": bool(getattr(config, "dlss5_addon_enabled", True)),
        "firstperson_addon_enabled": bool(getattr(config, "firstperson_addon_enabled", True)),
    }


def warming(warm_done: bool) -> bool:
    """首屏的 `warming` 标志（预热没收尾 ⇒ 前端稍后再刷一次）。"""
    return not warm_done


# ─────────────────── 预热各步"要不要留痕、留什么话" ───────────────────
#
# 这些函数返回**空串 = 这次不必写日志**。调用方一律 self._note_if(text)，
# 于是"什么情况该说一句"不再散落成十几个 if。


def selfupdate_cleanup_message(removed: list[str]) -> str:
    return f"清理上次更新残留: {', '.join(removed)}" if removed else ""


def character_sync_message(report: dict[str, Any]) -> str:
    if not report.get("changed"):
        return ""
    return msg("state.character_sync_done", added=len(report.get("added") or []),
               total=report.get("local_count"))


def sbm_message(report: dict[str, Any]) -> str:
    if not report.get("changed"):
        return ""
    names = "、".join(str(x) for x in (report.get("added") or [])[:6])
    return msg("state.sbm_done", added=len(report.get("added") or []), names=names,
               repo=report.get("repo"), ref=report.get("ref"))


def alerts_message(unread: int, critical: int) -> str:
    if not unread and not critical:
        return ""
    text = f"公告检查：未读公告 {unread} 条"
    if critical:
        text += f"，异常状态预警 {critical} 条（点「一键启动」时会强制确认）"
    return text


def file_watchdog_message(report: dict[str, Any]) -> str:
    """守护正常运行才留痕（真的报警时由 get_state 带给前端弹窗）。"""
    if report.get("alert"):
        return ""
    return msg("state.file_watchdog_ok", checked=report.get("checked", 0))


def config_reload_needed(has_unsaved: bool, path: Any, mtime: float, last_mtime: Any) -> bool:
    """磁盘上那份配置是不是该重新读一遍（用户 2026-10-03：「改一下就读一次」）。

    **内存里有未落盘的改动时绝不重载**：此刻磁盘比内存旧，reload 会把刚改的值整份丢掉，
    紧接着 save() 再把旧值写回去 —— 用户看到的就是「关掉之后过一会又自己打开」。
    判据用 mtime（比每次读文件便宜），只有真的变了才重新 load。
    """
    if has_unsaved:
        return False
    return bool(path) and bool(mtime) and mtime != (last_mtime or None)


def fastnet_settings(config: Any) -> dict[str, Any]:
    """下载加速 / 线路 / 镜像 / 代理 —— 只在下载时生效，构造与热重载各按它装一次。"""
    return {
        "policy": getattr(config, "download_boost", "auto"),
        "line": getattr(config, "download_line", "auto"),
        "mirror": getattr(config, "download_mirror", ""),
        "proxy": getattr(config, "download_proxy", ""),
    }


def initial_session_state() -> dict[str, Any]:
    """新会话的初始会话态（键与 ports.STATE_KEYS 对齐；**只描述值**）。

    锁 / Event / 线程这些并发原语由接口层自己造 —— 端口只管状态存取。

    当初这堆初始化写成「config setter 里顺带跑」，于是任何 api.config = xxx 都会把
    正在跑的下载任务状态清空、换掉 _ui_ready 事件、再起一个预热线程。现在归位：
    构造时**一次装配**，清单只在这里。
    """
    return {
        "mods_cache": None,
        "mods_gen": 0,
        "installed_rows": None,
        "dep_task": None,
        "mod_dl": {"done": True, "items": [], "cancel": False, "pause": False},
        "mod_dl_pending": [],
        "mod_dl_running": False,
        "avatar_task": None,
        "official_task": None,
        "store_task": None,
        "announcements": [],
        "warm_done": False,
        "update_checking": False,
        "update_check_wanted": False,
        "modbackup_running": False,
        "launch_intent_at": 0.0,
        "xxmi_launched_at": 0.0,
    }


# ═══════════════════ 统一面板：按载体挑判据 ═══════════════════


def panel_backend(config: Any) -> str:
    """面板载体（缺省 overlay）—— 规范化只做一次，别在别处再写一遍。"""
    return str(getattr(config, "panel_backend", "overlay") or "overlay").strip().lower()


def panel_hotkey(config: Any, default: str) -> str:
    """面板热键（没配就用载体给的默认值）。"""
    return str(getattr(config, "panel_hotkey", "") or default)


def panel_status_view(*, backend: str, enabled: bool, ready: bool, path: str, hotkey: str,
                      actions_present: bool, reshade_status: Callable[[], dict[str, Any]]
                      ) -> dict[str, Any]:
    """统一面板状态：按载体挑判据，**只有真用 ReShade 时才去问它**（省一次状态探测）。"""
    status = reshade_status() if backend == "reshade" else None
    return panel_status(backend, enabled, ready, path, hotkey, actions_present, status)


# ═══════════════════ 勾选裁剪后的收尾（core 域）═══════════════════

#: 重建 staging 之后那句（没勾选时 = 清空 staging；**Mod 库一个文件都不动**）。
RESTAGE_DONE = "已按剩下的勾选重建 staging（未勾选时清空；Mod 库未动）"


def restage_kept_manual_message(kept_manual: Iterable[Any]) -> str:
    """用户自己放进 Mods 的目录一律不动，但要说出来（空串 = 这次没有这类目录）。"""
    names = [str(name) for name in kept_manual]
    if not names:
        return ""
    shown = "、".join(names[:6])
    return (f"保留 {len(names)} 个不是控制器生成的目录（你自己放进 Mods 的）："
            + shown + ("…" if len(names) > 6 else ""))


def restage_failed_message(exc: Any) -> str:
    return msg("state.restage_failed", error=exc)


# ═══════════════════ 后台下载任务互斥 ═══════════════════


def dep_busy(task: dict[str, Any], wanted: str) -> dict[str, Any] | None:
    """有别的下载任务在跑 ⇒ 给「想开始新任务」的入口一个**明确的拒绝**（没有就 None）。

    ⚠️ 2026-10-16 修（反馈者报「更新不了」）：这些入口原来一律静默返回另一个任务的进度，
    对用户来说等于「点了没反应」，更坏的是徽章会把组件任务的进度当成自更新的进度，于是
    「提示更新包已下载 → 其实什么都没下 → 程序还是旧版」，日志里一个字都没有。
    现在改成：如实拒绝 + 落日志，让前端能明确告诉用户「先把正在跑的下载等完」。
    """
    if not task.get("running"):
        return None
    if task.get("app_update"):
        what = msg("state.task_what_app_update")
    elif task.get("full"):
        what = msg("state.task_what_full_update")
    else:
        what = msg("state.task_what_downloading")
    return {
        "ok": False,
        "busy": True,
        "running": True,
        "app_update": bool(task.get("app_update")),
        "percent": float(task.get("percent") or 0.0),
        "message": msg("state.dep_busy", what=what, wanted=wanted),
    }


def dep_busy_log(wanted: str, message: str) -> str:
    return msg("state.dep_busy_log", wanted=wanted, message=message)


# ═══════════════════ 打开路径的白名单 ═══════════════════


def open_path_rejection(*, exists: bool, target: str, name: str, allowed: bool,
                        executable: bool) -> dict[str, Any] | None:
    """只允许打开**本程序自己的目录**与游戏目录，而且**不直接运行**可执行文件。

    前端传什么就打开什么，而 Windows 上 os.startfile 对 exe/bat/lnk 是**执行**
    —— 一旦页面里被注入脚本，就是「任意代码执行」。
    """
    if not exists:
        return {"ok": False, "message": msg("state.path_missing", path=target)}
    if not allowed:
        return {"ok": False,
                "message": msg("state.open_path_not_allowed", path=target)}
    if executable:
        return {"ok": False,
                "message": msg("state.open_executable_refused", name=name)}
    return None


# ═══════════════════ Mod 库：扫描与改库（mods 域）═══════════════════

#: 一次改库的收尾顺序（**只写在这里**）：① 先落痕，用户要知道动了什么；② 再让 Mod 列表
#: 缓存失效。⚠️ 失效必须放在写盘/改目录**之后**（提前失效会让并发的扫描读到改到一半的
#: 库）；⚠️ 失败的改动不失效（磁盘没变，重扫全库只是更慢）——partial = 可能改了一半
#: （删除这类），仍要失效。
MOD_CHANGE_ORDER: tuple[str, ...] = ("log", "invalidate")


def scan_event_message(total: int) -> str:
    return msg("state.scan_event", total=total)


def selection_without(selected: Iterable[Any], mod_id: str) -> tuple[bool, list[str]]:
    """勾选里去掉某个 Mod：返回 (有没有改动, 新的勾选)。只改**勾选**，绝不碰 Mod 库。"""
    current = [str(item) for item in (selected or [])]
    if mod_id not in current:
        return False, current
    return True, [item for item in current if item != mod_id]


#: 用户主动移出/删掉的触摸 Mod ⇒ 记住「不要自动装回来」，否则下次一键启动又装一份。
OPT_OUT_REASONS: dict[str, str] = {"removed": "用户移出 Mod 库", "purged": "用户彻底删除"}
