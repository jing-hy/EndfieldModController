# SPDX-License-Identifier: AGPL-3.0-only
"""诊断 / 更新界面：**界面侧编排**（读哪几份日志、导出前后说什么、进度条怎么记账）。

    api/mixins/{logs,update,deps}.py  （清洗参数 → 调这里 → 调门面 → 把结果映射回 js_api 形状）
                    ↓ 只依赖
    usecases/session/diagnostics_ui.py（本文件：只判断、只拼文案，不碰 IO、不看时钟）

三条边界（红线测试钉住）：

* **不碰 OS**：读写文件、起线程、走子进程都在接口层；
* **不看时钟**：要"现在几秒"的地方由接口层把 `now()` 传进来（本文件不许 import time）；
* **不 import 门面**：要"动手"就接一个可调用对象，顺序与判断留在这里。
"""
from __future__ import annotations

from typing import Any, Callable, Iterable, Sequence

from ...messages import msg

# ─────────────────────────── ① 日志页 ───────────────────────────

#: 日志页默认读多少行、上限多少。
#: `tail` 直接来自前端：传 None / 字符串会让 `int()` 抛异常、**整个日志页打不开**。
LOG_TAIL_DEFAULT = 300
LOG_TAIL_MAX = 5000
#: 前端 JS 错误写进日志时的最大长度（再长会把 launch.log 撑爆且没人看）。
FRONTEND_ERROR_MAX = 2000
#: 前端错误里带几个"最近调用过的接口"（再多就喧宾夺主）。
FRONTEND_ERROR_CALLS = 4


def tail_count(tail: Any) -> int:
    """前端传的 `tail` 夹到 1..5000（非法值退回默认 300）。"""
    try:
        value = int(tail or LOG_TAIL_DEFAULT)
    except (TypeError, ValueError):
        return LOG_TAIL_DEFAULT
    return max(1, min(value, LOG_TAIL_MAX))


def log_sources(primary: str, extras: Iterable[str]) -> list[tuple[str, bool]]:
    """日志页要读哪几份、按什么顺序、哪一份**不加分隔头**。

    `launch.log` 是主时间线（不加分隔头，读起来才连成一条）；addon 那两份按
    loader 目录 → 游戏目录的顺序追加。**同一个文件只读一次**：loader 就装在游戏目录里时
    那两份指向同一个路径，读两遍等于同一段日志出现两遍（用户 Ctrl+F 会以为写重了）。
    """
    sources: list[tuple[str, bool]] = []
    seen: set[str] = set()
    for path in (str(primary or ""), *(str(item or "") for item in extras)):
        if not path or path in seen:
            continue
        seen.add(path)
        sources.append((path, path == str(primary or "")))
    return sources


def log_timeline(blocks: Iterable[tuple[str, bool, Sequence[str]]], count: int) -> str:
    """把几份日志并成**一条时间线**：副日志前面加 `===== 路径 =====`，整体取末尾 count 行。"""
    lines: list[str] = []
    for label, is_primary, chunk in blocks:
        if not is_primary:
            lines.append(f"===== {label} =====")
        lines.extend(chunk)
    return "\n".join(lines[-max(int(count), 1):])


def clear_extra_targets(candidates: Iterable[str]) -> list[str]:
    """`clear_launch_log` 在 `diagnostics.clear_logs` 之外**还要删哪几个** addon 日志。

    顺序固定：loader 目录那份 → 游戏目录那份；同一个文件只删一次（理由同 `log_sources`，
    否则返回给前端的 `removed` 会把同一个路径报两遍）。
    """
    targets: list[str] = []
    for path in candidates:
        text = str(path or "")
        if text and text not in targets:
            targets.append(text)
    return targets


def frontend_error_text(message: str, recent: Iterable[str]) -> str:
    """前端 JS 错误写进日志时的正文：带**最近调过哪几个接口**（前端崩了也能看出是点哪崩的）。"""
    calls = [str(item) for item in recent][-FRONTEND_ERROR_CALLS:]
    context = f"（最近调用：{' → '.join(calls)}）" if calls else ""
    return f"前端错误: {message}{context}"[:FRONTEND_ERROR_MAX]


# ─────────────────────────── ② 诊断包导出 ───────────────────────────


def export_ok_result(path: Any) -> dict[str, Any]:
    """导出成功：给前端的路径（前端直接拿去做"打开文件夹"）。"""
    return {"ok": True, "path": str(path)}


#: 界面"还活着"的判据：最后一次请求距今不超过这么多秒。
#: 前端平时每 3 秒左右来一次 `get_state()`（空闲时 ~5 秒），留一倍余量。
UI_ALIVE_SECONDS = 10.0


def ui_gone(last_seen: Any, now: Any) -> bool:
    """界面是不是已经没了（导出诊断包时判"这一趟的提示还能不能弹出来"）。

    `pywebview` 只认**最后注册的那个窗口**的关闭事件：用户关掉控制器（或游戏退出时
    管理器跟着走）之后，后端照样跑完导出，但提示框永远弹不出来 —— 2026-12-13 的反馈
    正是"日志里写着已导出、用户说没生成"。界面此刻还会不会来请求，是唯一可靠的判据。

    ⚠️ `last_seen` 为 None = 还没收到过界面请求（纯命令行 / 首屏之前）⇒ **不判**，
    保持原来的行为，免得在正常导出时多写一行日志。
    """
    if last_seen is None:
        return False
    try:
        return (float(now) - float(last_seen)) > UI_ALIVE_SECONDS
    except (TypeError, ValueError):
        return False


def export_orphan_result(path: Any) -> dict[str, Any]:
    """导出成功、但**界面已经不在了**：包里什么都有，只是这趟没人会弹窗。

    前端拿到 `ok=True, ui_gone=True` 也不该再弹（`path` 仍然是真路径）——
    这条主要给日志与将来的托盘/命令行入口用。
    """
    return {"ok": True, "path": str(path), "ui_gone": True}


def export_failed_result() -> dict[str, Any]:
    """导出失败：**中文短句 + 下一步**。

    ⚠️ 异常本身由接口层写进诊断日志（`diagnostics.log_exception`）—— 那才是它该去的地方；
    直接把英文异常丢给前端等于让用户读一段看不懂的栈（项目原则：失败给一句人话 + 下一步）。
    """
    return {"ok": False,
            "message": msg("diagnostics.export_failed")}


# ─────────────────────── ③ 依赖 / 组件 / 自更新任务 ───────────────────────

#: 任务类别：自更新与"依赖/组件更新"是**互斥的两类**（同一时刻只允许一个在跑）。
APP_UPDATE_TASK = "app_update"
DEPENDENCY_TASK = "dependency"

#: 入口判据的三个结果：起新任务 / 给已有进度 / 如实拒绝。
ENTRY_START = "start"
ENTRY_PROGRESS = "progress"
ENTRY_BUSY = "busy"

#: 「一键更新」里**总是会产生一条结果**的第三方组件数（乳摇 / Poser）。
#: ⚠️ 往批量流程里加一项，这里与 `tests/selfupdate/test_update_estimate.py` 要一起改。
#: ⚠️ 2026-12-12（卡 #40）：触摸形变 Mod 不再由本程序下载 ⇒ 这一项从 3 变 2。
EXTERNAL_COMPONENTS = 3


def update_entry_action(task: dict[str, Any] | None, *, kind: str) -> str:
    """三个入口（依赖更新 / 一键更新 / 自更新）该干什么：`start` / `progress` / `busy`。

    ⚠️ 2026-10-16（反馈者只说「更新不了」）：旧写法一律"有任务在跑就给它的进度"，
    于是组件更新在跑时点「程序更新」，徽章拿的是**别人的**进度、结束又按"已下载"收尾
    （其实一个字节都没下）。判据：
      * 跑的是**自己这一类** ⇒ 给进度（重复点自己不算被别的任务挡住）；
      * 跑的是**别的**任务 ⇒ 如实拒绝，让界面能说清"先把正在跑的那个等完"。
    """
    running = dict(task or {})
    if not running.get("running"):
        return ENTRY_START
    same_kind = bool(running.get(APP_UPDATE_TASK)) == (kind == APP_UPDATE_TASK)
    return ENTRY_PROGRESS if same_kind else ENTRY_BUSY


def new_dependency_task(*, dry_run: bool, only_missing: bool,
                        include_builtin: bool) -> dict[str, Any]:
    """「安装依赖 / 安装内置组件」新任务的初始形状（与自更新、一键更新同一套字段）。"""
    return {
        "running": True,
        "dry_run": bool(dry_run),
        "only_missing": bool(only_missing),
        "include_builtin": bool(include_builtin),
        "current": 0,
        "total": 0,
        "percent": 0.0,
        "message": msg("task.preparing_missing_deps") if only_missing else msg("task.preparing"),
        "log": [],
        "results": [],
    }


def new_app_update_task() -> dict[str, Any]:
    """「程序自更新」新任务的初始形状：`app_update=True` 是前端认它的唯一标记。"""
    return {
        "running": True,
        "current": 0,
        "total": 1,
        "percent": 0.0,
        "message": msg("task.checking_app_update"),
        "log": [],
        "results": [],
        APP_UPDATE_TASK: True,
    }


def dep_progress_handlers(task_of: Callable[[], dict[str, Any] | None], now: Callable[[], float]
                          ) -> tuple[Callable[..., None], Callable[..., None], Callable[..., None]]:
    """依赖/组件任务的进度三件套：`(progress, byte_progress, bump)`。

    **全局进度 = 已完成项数 / 预估总项数**（不是"某个模块报的 current/total"）。
    2026-10-01 用户反馈「进度条和实际下载不符，现在进度条只管 3 个组件」：以前每个模块
    各自覆盖 `task["total"]`，谁最后调用谁说了算（最后是 `runtime_deps.ensure_all`，
    它报 total=3）；现在各模块报的 (current,total) 只用来显示"当前在做什么"，
    全局进度由 `bump()` 按**实际完成的项数**累加。
    """
    _STATUS_LABELS = {
        "start": "开始",
        "checking": "检查中",
        "installed": "已安装",
        "up_to_date": "已是最新",
        "skipped": "已跳过",
        "present": "已就位",
        "complete": "已完成",
        "update_available": "有新版本",
        "needs_install": "待安装",
        "error": msg("common.failed"),
    }

    def progress(current: int, total: int, key: str, status: str) -> None:
        task = task_of()
        if task is None:
            return
        display_status = _STATUS_LABELS.get(str(status), str(status))
        line = f"{key}: {display_status}"
        task["message"] = line
        # 同一组件状态未变化时不重复刷屏（如重试/多处重复上报 installed / checking）
        last_by_key = task.get("_last_status_by_key")
        if last_by_key is None:
            last_by_key = task["_last_status_by_key"] = {}
        if last_by_key.get(key) == display_status:
            return
        last_by_key[key] = display_status
        log = task.get("log")
        if log is None:
            log = task["log"] = []
        log.append(line)

    def byte_progress(index: int, total: int, key: str, received: int, expected: int) -> None:
        task = task_of()
        if task is None:
            return
        done = int(task.get("current", 0) or 0)
        total_items = max(int(task.get("total", 0) or 0), 1)
        inner = (received / expected) if expected else 0.0
        # ⚠️ **必须按组件 key 记账，绝不能直接累加**（2026-10-07 用户报「88968.2 MB /
        # 246303.5 MB 这下载又是啥 bug」）：这个回调每 256 KB 调一次，received 是"当前这一个
        # 文件"的累计已下值 ⇒ 直接累加会让 240 MB 的包滚成 230 GB（虚高约 1024 倍）。
        ledger = task.get("_byte_ledger")
        if ledger is None:
            ledger = task["_byte_ledger"] = {}
        prev_received, prev_expected = ledger.get(key) or (0, 0)
        ledger[key] = (int(received), int(expected))
        task["computed_bytes"] = max(0, int(task.get("computed_bytes", 0) or 0)
                                     - int(prev_received) + int(received))
        if expected:
            task["expected_bytes"] = max(0, int(task.get("expected_bytes", 0) or 0)
                                         - int(prev_expected) + int(expected))
        expected_all = int(task.get("expected_bytes", 0) or 0)
        computed_all = int(task.get("computed_bytes", 0) or 0)
        if expected_all > 0:
            # 统一按总字节算进度（不再在 plan_ready 下强行退回项数均分），确保进度条与「已下/总大小」完全一致
            byte_pct = round(min(99.0, computed_all / expected_all * 100.0), 1)
            task["byte_percent"] = byte_pct
            task["percent"] = byte_pct
        else:
            overall = min(99.0, (done + min(max(inner, 0.0), 1.0)) / total_items * 100.0)
            prev_pct = float(task.get("percent") or 0.0)
            monotone = round(max(prev_pct, overall), 1)
            task["percent"] = monotone
            task["byte_percent"] = monotone
        # received == 0 且 expected > 0 为开下前的总分母预登记，不刷 message、不污染速度采样
        if received <= 0 and expected > 0:
            return
        if expected:
            task["message"] = (f"{key}: {received / 1048576:.1f}/"
                               f"{expected / 1048576:.1f} MB")
        else:
            task["message"] = f"{key}: 下载中 {received / 1048576:.1f} MB"
        # 实时速度（依赖页顶部卡片）：
        # 1. 必须用跨文件单调累计的 computed_bytes（而不是单文件 received），
        #    避免切换下一个文件或并发回调时基准跌回 0 导致速度失真；
        # 2. 必须攒够最小采样窗口（0.4s）才计算并滑动基准点，避免 1~5ms 的
        #    缓冲突发回调把瞬时速度算成几百 MB/s、与进度条实际推进速度脱节。
        at = now()
        total_done = int(task["computed_bytes"])
        prev_bytes, prev_at = task.get("_speed_bytes"), task.get("_speed_at")
        if prev_bytes is None or prev_at is None:
            task["_speed_bytes"] = total_done
            task["_speed_at"] = at
        else:
            span = at - float(prev_at)
            if span >= SPEED_SAMPLE_MIN_SECONDS:
                delta = total_done - int(prev_bytes)
                if delta >= 0:
                    instant = delta / span
                    old = float(task.get("speed_bps") or 0.0)
                    task["speed_bps"] = instant if old <= 0 else old * 0.6 + instant * 0.4
                task["_speed_bytes"] = total_done
                task["_speed_at"] = at
        task["bytes_received"] = total_done

    def bump(count: int = 1, label: str = "") -> None:
        task = task_of()
        if task is None:
            return
        task["current"] = int(task.get("current", 0) or 0) + max(int(count), 0)
        task["total"] = max(int(task.get("total", 0) or 0), task["current"], 1)
        task["percent"] = min(99.0, task["current"] / task["total"] * 100.0)
        if label:
            task["message"] = label

    return progress, byte_progress, bump


def no_dep_task_payload(speed_bps: Any) -> dict[str, Any]:
    """还没有任务时的轮询载荷（字段与"有任务"时**一模一样**，前端不需要分支）。"""
    return {"running": False, "current": 0, "total": 0, "percent": 0.0,
            "message": msg("task.not_started"), "log": [], "results": [],
            "speed_bps": float(speed_bps or 0.0), "bytes_received": 0}


#: 速度采样最小时间窗口（秒）：与 usecases/net/state.py 的 _note_speed 对齐，
#: 防止毫秒级突发回调算出虚高速度，确保显示速度与进度条实际推进速度一致。
SPEED_SAMPLE_MIN_SECONDS = 0.4

#: 速度样本多久算"旧"（秒）。超过就把 speed_bps 归零，改用全局速度。
SPEED_STALE_SECONDS = 3.0


def speed_is_stale(task: dict[str, Any], now: float) -> bool:
    """这份快照里的速度还能不能信。

    ⚠️ 速度只在"刚刚还在下载"时有效：下载之间的空档（解压 / 安装 / 校验）超过 3 秒就报 0，
    否则卡片会一直挂着一个早就不动的速度值，看着像卡住了；**没在跑**当然也不作数。
    """
    if not task.get("running"):
        return True
    at = task.get("_speed_at")
    if at is None:
        return True
    return bool(float(now) - float(at) > SPEED_STALE_SECONDS)


def dep_snapshot_payload(task: dict[str, Any]) -> dict[str, Any]:
    """轮询返回给前端的进度快照：**内部字段不进载荷**（`_speed_bytes` / `_speed_at` 等是记账用的）。"""
    snapshot = dict(task)
    snapshot.pop("_speed_bytes", None)
    snapshot.pop("_speed_at", None)
    snapshot.pop("_last_status_by_key", None)
    return snapshot


def update_total_estimate(*, assets: int, builtin_count: int, dlss5_count: int,
                          dependency_rows: int) -> int:
    """「一键更新」的分母预估：各项相加，至少 1。

    ⚠️ **不许写 `还有几项 or 1`**（2026-10-03 / 2026-10-04 各踩一次）：清单为空 = 真的
    没有要处理的项，`0 or 1` 会**凭空把分母加 1**，完成时"100%"和"N/N 项"就对不上。
    """
    return max(int(assets) + int(builtin_count) + int(dlss5_count)
               + int(dependency_rows) + EXTERNAL_COMPONENTS, 1)


# ─────────────────────── ④ 自更新任务体 ───────────────────────


# ─────────────────── ④ 强力修复 / 依赖清空（维护动作）───────────────────

#: 强力修复的两步**顺序固定**（先还原、再清依赖），接口层照这个清单派发。
REPAIR_STEPS: tuple[str, ...] = ("clean_game_dir", "reset_dependencies")


def repair_start_message() -> str:
    return msg("repair.start_message")


def repair_refusal(game_running: bool) -> dict[str, Any] | None:
    """游戏在跑就**不许动游戏目录**：净化要搬走它正占用的 dll，必然失败并留半截现场。"""
    if not game_running:
        return None
    return {"ok": False, "aborted": "game_running",
            "message": msg("repair.game_running_exit_first")}


def repair_clean_abort(exc: BaseException | None = None,
                       cleaned: dict[str, Any] | None = None) -> dict[str, Any]:
    """① 净化没成功 ⇒ **中止，什么都不清**（数据安全红线：失败保留原状）。

    ⚠️ 这条判据不能松：失败还往下清 = 把唯一还原点删掉。
    """
    payload: dict[str, Any] = {"ok": False, "aborted": "clean_failed"}
    if cleaned is not None:
        payload["clean"] = cleaned
    if exc is not None:
        payload["message"] = msg("repair.abort_clean_failed")
        return payload
    detail = str((cleaned or {}).get("message") or msg("common.unknown_reason"))
    payload["message"] = msg("repair.abort_restore_failed", detail=detail)
    return payload


def repair_abort_log(exc: BaseException | None, cleaned: dict[str, Any] | None) -> str:
    """中止那一刻写进 launch.log 的那一行（日志留证据，界面只给中文短句）。"""
    detail = f"净化游戏目录出错（{exc}）" if exc is not None else str(
        (cleaned or {}).get("message") or "未知原因")
    return msg("repair.abort_log", detail=detail)


def repair_cleaned_message(cleaned: dict[str, Any]) -> str:
    moved = list(cleaned.get("moved") or [])
    return msg("repair.cleaned_message", count=len(moved),
               backup=cleaned.get("backup_dir") or msg("common.no_backup_needed"))


def repair_result(cleaned: dict[str, Any], reset: dict[str, Any]) -> dict[str, Any]:
    """强力修复的最终载荷（① 还原 → ② 清依赖 的顺序由 REPAIR_STEPS 固定）。"""
    moved = list(cleaned.get("moved") or [])
    backup_dir = str(cleaned.get("backup_dir") or "")
    return {
        "ok": bool(reset.get("ok")),
        "clean": cleaned,
        "reset": reset,
        "moved": len(moved),
        "backup_dir": backup_dir,
        "message": msg("repair.completed", moved=len(moved),
                        backup=backup_dir or msg("common.no_backup_needed"),
                        removed=len(reset.get("removed") or [])),
    }


#: 清依赖时**必须原样写回**的路径设置（删 config.json 前记下、清完立刻写回）。
#: 不写回 ⇒ 库放在自定义盘的用户重启后会发现"库没了"（数据根换了、路径回到默认）。
PRESERVED_KEYS: tuple[str, ...] = (
    "library_dir", "mod_backup_dir", "mod_backup_enabled", "game_exe",
    "staging_mods_dir", "xxmi_launcher", "reshade_injection")


def reset_restore_verdict(restore: dict[str, Any], backups_left: Sequence[Any]
                          ) -> tuple[dict[str, Any] | None, str]:
    """① 还原游戏本体这一步的结论：`(中止载荷 or None, 要写进日志的那一行)`。

    ⚠️⚠️ **还原失败就不许往下清**（2026-10-04 审计发现的 P0）：原顺序是「还原 → 无条件
    rmtree(runtime)」，而还原结果**返回后从未被检查**。而 runtime/game_backup 里放的是
    **唯一一份"净化前"的游戏目录文件** —— 还原本身失败时再把它删掉，用户就永久停在
    "净化后"：游戏目录缺 d3dcompiler_47.dll / vulkan-1.dll，第三方注入已被移走，
    **而且再也没有任何办法还原**。取舍很明确：**宁可让用户手动再点一次，也不能把唯一的
    还原点清掉。**

    ⚠️⚠️ **"没有备份可还原" ≠ "还原失败"**（2026-10-05 修 —— 用户实测「依赖清空并重新
    下载按了报错」，日志原话「已中止 —— 游戏本体还原未成功（没有找到任何游戏目录备份）」）。
    这个按钮**第一次**跑就会把唯一的还原点（runtime/game_backup）一起删掉 ⇒ 第二次点
    必然报"没有找到备份"，可那时游戏目录**本来就是上次还原过的样子**。
    所以：**没有备份 ⇒ 没有还原点可删 ⇒ 放行**；只有"确实还有备份却还原不了"
    （清单损坏 / 文件被占用 / 备份源缺失）才继续中止。
    """
    if restore.get("ok", True) and not restore.get("errors"):
        return None, ""
    if not backups_left:
        return None, "依赖清空: 没有游戏目录备份可还原（游戏目录已是上次还原过的状态）→ 继续清空"
    detail = (restore.get("message")
              or "；".join(str(item) for item in (restore.get("errors") or []))
              or "未知原因")
    message = ("已中止：**没能把游戏本体还原成原版**，所以这次没有清空任何东西。\n\n"
               f"原因：{detail}\n\n"
               "为什么必须中止：runtime/game_backup 里是你唯一一份「净化前」的备份，"
               "清空 runtime 会把它一起删掉 —— 那样游戏目录就再也回不去了。\n\n"
               "可以先把游戏目录里被移走的文件手动放回（备份就在 runtime/game_backup 下），"
               "或者点「一键还原游戏本体」成功之后再回来清空。")
    return ({"ok": False, "aborted": "restore_failed", "message": message, "restore": restore},
            f"依赖清空: 已中止 —— 游戏本体还原未成功（{detail}）")


def reset_kept_names(keep_game_backup: bool, backup_dir_name: str) -> set[str]:
    """runtime 里**不许删**的那些名字（强力修复复用时保留净化备份）。

    keep_game_backup=True：那条路径刚把游戏目录里的第三方注入搬进
    runtime/game_backup/<时间戳>/，那是用户唯一能「撤销清除」的东西 —— 清依赖不必连它一起清。
    """
    return {backup_dir_name} if keep_game_backup else set()


def reset_result(removed: Sequence[str], failed: Sequence[str], restore: dict[str, Any]
                 ) -> dict[str, Any]:
    """依赖清空的载荷（字段沿用老契约）+ 给用户那句"删了几个、还有几个没删掉"。"""
    detail = f"（{', '.join(list(failed)[:5])}）" if failed else ""
    return {
        "ok": True,
        "removed": list(removed),
        "failed": list(failed),
        "restore": restore,
        "kept": ["Mod 库", "Mod 备份仓", "程序 exe", "路径设置"],
        "message": msg("reset.dependencies_cleared", removed=len(removed),
                        failed=len(failed), detail=detail),
    }


def app_update_check_failure(info: dict[str, Any]) -> str:
    """检查更新这一步的结果：**空串 = 可以继续**；否则是给用户看的中文原因。"""
    error = str(info.get("error") or "")
    return f"检查更新失败：{error}" if error else ""


def app_update_already_latest(info: dict[str, Any]) -> str:
    """已是最新版时的那句话（空串 = 有更新，继续下载）。"""
    if info.get("update_available"):
        return ""
    return msg("task.app_update_already_latest", current=info.get("current"))


def app_update_downloading(latest: Any) -> str:
    return msg("task.app_update_downloading", latest=latest)


def app_update_progress(task: dict[str, Any], done: int, total: int, *,
                        latest: Any, now: float) -> None:
    """自更新下载进度：**百分比、字节、实时速度、日志四样都要动**。

    ⚠️⚠️ 2026-10-03 用户报「**安装日志一直不动，也没下载速度，条在走**」：
    原来这里只写 percent ⇒ 进度条会走，而日志框纹丝不动、速度卡片永远是「—」，
    用户根本看不出下载有没有在动。
    """
    if not total:
        return
    task["percent"] = min(99.0, done * 100.0 / total)
    task["message"] = f"下载 v{latest}：{done // 1048576}/{max(total // 1048576, 1)} MB"
    task["bytes_received"] = int(done)
    task["expected_bytes"] = int(total)
    task["byte_percent"] = round(min(99.0, done * 100.0 / total), 1)
    task["running"] = True
    prev_bytes, prev_at = task.get("_speed_bytes"), task.get("_speed_at")
    if prev_bytes is not None and prev_at is not None and now > float(prev_at):
        instant = (int(done) - int(prev_bytes)) / (now - float(prev_at))
        if instant >= 0:
            old = float(task.get("speed_bps") or 0.0)
            task["speed_bps"] = instant if old <= 0 else old * 0.6 + instant * 0.4
    task["_speed_bytes"] = int(done)
    task["_speed_at"] = now
    pct = int(done * 100 / total)
    last_pct = int(task.get("_upd_last_pct", -10))
    last_at = float(task.get("_upd_last_at", 0.0))
    # 每跨过 10% 或距上次超过 3 秒记一条（别刷屏）
    if pct >= last_pct + 10 or (now - last_at) > 3.0:
        speed = float(task.get("speed_bps") or 0.0)
        speed_text = f"  {speed / 1048576:.2f} MB/s" if speed > 0 else ""
        log = task.get("log")
        if log is None:
            log = task["log"] = []
        log.append(f"下载更新包 v{latest}：{pct}%"
                   f"（{done / 1048576:.1f}/{total / 1048576:.1f} MB）{speed_text}")
        task["_upd_last_pct"] = pct
        task["_upd_last_at"] = now


def app_update_downloaded(task: dict[str, Any], latest: Any) -> tuple[str, str]:
    """下载完成 ⇒ **先停下、交给用户决定何时安装**（用户 2026-10-01 要求弹窗二选一）。

    返回 `(状态, 给用户的话)`：前端看到 `status="已下载"` 会弹确认框 ——
    立即 → `apply_app_update()`（替换 + 自动重启）；稍后 → 保留更新包，
    下次启动时由 `pending_update()` 提示。
    """
    task["message"] = f"v{latest} 已下载完成，等待你选择何时安装"
    task["pending_apply"] = True
    return "已下载", f"v{latest} 已下载完成，可以立即重启安装，或稍后再说"


def app_update_finish(task: dict[str, Any], status: str, message: str) -> str:
    """一次自更新的收尾：回写状态行，返回**要不要额外写一行日志**（空串 = 不写）。

    ⚠️ 失败/异常也必须落到 launch.log：以前只写内存里的任务状态，程序一退就没了，
    事后根本查不出"那一项失败"到底是什么（2026-10-01 实测踩到）。
    """
    task["results"] = [{"key": "endfieldmodcontroller", "status": status, "message": message}]
    task["message"] = message
    task["percent"] = 100.0
    if status in ("已更新", "已是最新"):
        return ""
    return msg("task.app_update_finished", status=status, message=message)
