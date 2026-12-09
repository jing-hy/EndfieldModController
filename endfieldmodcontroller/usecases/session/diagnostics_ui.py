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


def export_failed_result() -> dict[str, Any]:
    """导出失败：**中文短句 + 下一步**。

    ⚠️ 异常本身由接口层写进诊断日志（`diagnostics.log_exception`）—— 那才是它该去的地方；
    直接把英文异常丢给前端等于让用户读一段看不懂的栈（项目原则：失败给一句人话 + 下一步）。
    """
    return {"ok": False,
            "message": "导出诊断包失败。请先点「打开日志目录」确认日志能读，再重试一次。"}


# ─────────────────────── ③ 依赖 / 组件 / 自更新任务 ───────────────────────

#: 任务类别：自更新与"依赖/组件更新"是**互斥的两类**（同一时刻只允许一个在跑）。
APP_UPDATE_TASK = "app_update"
DEPENDENCY_TASK = "dependency"

#: 入口判据的三个结果：起新任务 / 给已有进度 / 如实拒绝。
ENTRY_START = "start"
ENTRY_PROGRESS = "progress"
ENTRY_BUSY = "busy"

#: 「一键更新」里**总是会产生一条结果**的第三方组件数（乳摇 / Poser / EndfieldJiggle）。
#: ⚠️ 往批量流程里加一项，这里与 `tests/selfupdate/test_update_estimate.py` 要一起改。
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
        "message": "准备安装缺失依赖..." if only_missing else "准备中...",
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
        "message": "正在检查程序更新…",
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
    def progress(current: int, total: int, key: str, status: str) -> None:
        task = task_of()
        if task is None:
            return
        task["message"] = f"{key}: {status}"
        log = task.get("log")
        if log is None:
            log = task["log"] = []
        log.append(f"{key}: {status}")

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
        task["percent"] = min(99.0, (done + min(max(inner, 0.0), 1.0)) / total_items * 100.0)
        expected_all = int(task.get("expected_bytes", 0) or 0)
        if expected_all > 0:
            # **一位小数**（2026-10-03 用户报「23.76781745624384% 这是什么百分数」）
            task["byte_percent"] = round(
                min(99.0, int(task["computed_bytes"]) / expected_all * 100.0), 1)
        if expected:
            task["message"] = (f"{key}: {received / 1048576:.1f}/"
                               f"{expected / 1048576:.1f} MB")
        else:
            task["message"] = f"{key}: 下载中 {received / 1048576:.1f} MB"
        # 实时速度（依赖页顶部卡片）：前后两次采样的字节差 / 时间差，指数平滑免得每个分块乱跳
        at = now()
        prev_bytes, prev_at = task.get("_speed_bytes"), task.get("_speed_at")
        if prev_bytes is not None and prev_at is not None and at > float(prev_at):
            instant = (int(received) - int(prev_bytes)) / (at - float(prev_at))
            if instant >= 0:
                old = float(task.get("speed_bps") or 0.0)
                task["speed_bps"] = instant if old <= 0 else old * 0.6 + instant * 0.4
        task["_speed_bytes"] = int(received)
        task["_speed_at"] = at
        task["bytes_received"] = int(received)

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
            "message": "未开始", "log": [], "results": [],
            "speed_bps": float(speed_bps or 0.0), "bytes_received": 0}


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
    """轮询返回给前端的进度快照：**内部字段不进载荷**（`_speed_bytes` / `_speed_at` 是记账用的）。"""
    snapshot = dict(task)
    snapshot.pop("_speed_bytes", None)
    snapshot.pop("_speed_at", None)
    return snapshot


def update_total_estimate(*, assets: int, builtin_count: int, dlss5_count: int,
                          dependency_rows: int) -> int:
    """「一键更新」的分母预估：各项相加，至少 1。

    ⚠️ **不许写 `还有几项 or 1`**（2026-10-03 / 2026-10-04 各踩一次）：清单为空 = 真的
    没有要处理的项，`0 or 1` 会**凭空把分母加 1**，完成时"100%"和"N/N 项"就对不上。
    """
    return max(int(assets) + int(builtin_count) + int(dlss5_count)
               + int(dependency_rows) + EXTERNAL_COMPONENTS, 1)


def stage_timer(log: Callable[[str], None], label: str, now: Callable[[], float]
                ) -> Callable[[str], None]:
    """一个阶段的计时器：**先报开始、完成再报秒数**。

    2026-11-07 用户报「更新依赖，为什么最开始一下这么慢，在干什么」—— 41 秒里
    launch.log 一行都没有，界面看起来像卡死。现在每个阶段进来/出去各留一行。
    """
    started = float(now())
    log(f"[组件] {label}：开始")

    def done(extra: str = "") -> None:
        tail = f"，{extra}" if extra else ""
        log(f"[组件] {label}：完成 用时 {float(now()) - started:.1f}s{tail}")

    return done


def stage_done_marker(task: dict[str, Any] | None, results: Sequence[Any], mark: list[int]) -> None:
    """一个阶段跑完：把"已完成项数"设为**当前累计的结果条数**（绝对量，重复调用也安全）。"""
    if task is None:
        return
    added = len(results) - mark[0]
    mark[0] = len(results)
    task["current"] = len(results)
    task["total"] = max(int(task.get("total", 0) or 0), len(results), 1)
    task["percent"] = min(99.0, len(results) / task["total"] * 100.0)
    log = task.get("log")
    if log is None:
        log = task["log"] = []
    log.append(f"阶段完成：新增 {added} 项，累计 {len(results)}/{task['total']} 项")


def full_update_denominator(*, dependency_rows: int, asset_count: int,
                            dlss5_count: int) -> int:
    """一键更新的**分母**：开工时一次算准，中途不再变动。

    ⚠️ 同样是"不许 `or 1`"的教训：空清单要加 **0**，凭空加 1 会让完成时对不上。
    "+4" 是固定阶段数（依赖 / 资产 / DLSS5 / 收尾），别改成算出来的值。
    """
    return max(int(dependency_rows), 1) + int(dlss5_count) + int(asset_count) + 4


def full_update_complete(task: dict[str, Any], results: Sequence[Any],
                         computed_bytes: int) -> None:
    """一键更新**收尾对齐**：进度、字节、结果三样同时落到"完成"。

    ⚠⚠ 2026-10-03 / 2026-10-04 连着两次用户反馈「进度条到最后不是 100%，跟实际不符」：
    以前"算百分比"和"算字节"是两段各自跑，中途又被阶段回调覆盖 ⇒ 收尾时 percent 停在
    99.x、bytes 停在半路。现在**由结果条数直接决定** percent、由最终字节决定 byte_percent，
    两边都取 100/100，收尾只此一处。
    """
    done = len(results)
    task["results"] = list(results)
    task["current"] = done
    task["total"] = max(done, 1)
    task["percent"] = 100.0
    final_bytes = int(task.get("computed_bytes") or computed_bytes or 0)
    task["bytes_received"] = final_bytes
    task["expected_bytes"] = final_bytes
    task["byte_percent"] = 100.0
    task["message"] = "完成"


def full_update_logs(results: Sequence[Any]) -> list[str]:
    """一键更新收尾要写进 launch.log 的那几行（失败几项 + 成功几项，都在这里定措辞）。"""
    failed = [f"{getattr(item, 'key', '')}: {getattr(item, 'status', '')}"
              for item in results if getattr(item, "ok", False) is False]
    if failed:
        return ["[组件] 一键更新：完成，但有 " + str(len(failed)) + " 项失败："
                + "；".join(failed)]
    return [f"[组件] 一键更新：全部成功（{len(results)} 项）"]


def failure_log(label: str, exc: BaseException) -> str:
    """任务异常收尾时写进日志的那一行（**带中文前缀**，方便按关键词搜时间线）。"""
    return f"[组件] {label}失败：{exc}"


# ─────────────────────── ④ 自更新任务体 ───────────────────────


def app_update_check_failure(info: dict[str, Any]) -> str:
    """检查更新这一步的结果：**空串 = 可以继续**；否则是给用户看的中文原因。"""
    error = str(info.get("error") or "")
    return f"检查更新失败：{error}" if error else ""


def app_update_already_latest(info: dict[str, Any]) -> str:
    """已是最新版时的那句话（空串 = 有更新，继续下载）。"""
    if info.get("update_available"):
        return ""
    return f"v{info.get('current')} 已是最新"


def app_update_downloading(latest: Any) -> str:
    return f"正在下载 v{latest}…"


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
    return f"自更新{status}：{message}"
