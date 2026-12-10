# SPDX-License-Identifier: AGPL-3.0-only
"""商城索引任务的调度：**该不该拉、进度怎么记、结束怎么说**（纯判断，不碰 IO）。

     api/mixins/store.py        （调 modstore 门面、写任务表 —— "怎么动手"）
                ↓ 只依赖
     usecases/session/index_tasks.py（本文件）

与 tasks.py 的分工：那个管 **Mod 下载队列 / 组件更新 / 自更新** 的任务；
这里管 **商城索引**（全量补索 / 强制重建 / 顶部增量 / 批量扫描 / 一键更新）的任务。
两块的状态行字段一样（前端只认一套），但判据完全不同，所以分成两个文件。
"""
from __future__ import annotations

from typing import Any, Iterable, Sequence

#: 商城索引"该不该真去拉"的三种结论。
INDEX_CACHED = "cached"
INDEX_STALE_ONLY = "stale"
INDEX_BUILD = "build"
#: 商城后台任务按类型给的开场白（索引刷新与批量扫描共用同一套状态行）。
STORE_OPENING_LINES = {"index": "正在刷新索引…", "scan": "准备中…"}

def installed_source_ok(source: str, sid: str) -> bool:
    """这一条算不算「从香蕉网下载来的」（判据只此一处）。

    只认 meta 里的 `source == "gamebanana"` + **数字** `source_id`；
    手工放进库的、或来源明确标成别的，**一律不参与** —— 宁可漏标"已安装"，
    也不要把用户自己整理的 Mod 说成"网上那个"。
    """
    if not str(sid).isdigit():
        return False
    text = str(source or "").strip().lower()
    return not text or text == "gamebanana"


def installed_time(parsed: Any, mtime: float) -> float:
    """本地这份是什么时候下的：优先 download-info 里的时间，没有就退回**目录时间**。

    退回目录时间而不是当成 1970 年 —— 那会把库里每个 Mod 都判成"有更新"。
    """
    return float(parsed or 0.0) or float(mtime or 0.0)


def index_action(cached: dict[str, Any], *, allow_build: bool, force: bool) -> str:
    """取全量索引该干什么：`cached`（用缓存）/ `stale`（只报过期，不发网络）/ `build`（真去拉）。

    ⚠️ **GUI 线程上绝不发网络请求**：这个方法会被界面按需调用，而拉一次索引是 15 个请求
    ⇒ `allow_build=False` 时最多只回一个"已过期"的空索引，真正的拉取只该由后台线程做。
    """
    if cached.get("items") and not force:
        return INDEX_CACHED
    if not allow_build:
        return INDEX_STALE_ONLY
    return INDEX_BUILD


def stale_index_payload() -> dict[str, Any]:
    """没有可用缓存、又不许发网络时回给界面的形状（`stale=True` 让前端显示"正在准备"）。"""
    return {"items": [], "total": 0, "stale": True}


def store_task_guard(current: dict[str, Any] | None) -> dict[str, Any] | None:
    """商城后台任务**同一时刻只允许一个**：两个并发会重复拉同一份索引，既慢又给站点添压力。"""
    task = current or {}
    if task.get("running"):
        return {"ok": False, "message": f"上一个商城任务还在跑（{task.get('message') or ''}）"}
    return None


def store_task_record(kind: str, *, started_at: str) -> dict[str, Any]:
    """新任务的状态行（索引刷新与批量扫描共用同一套，开场白也统一 —— 用户 2026-11-07
    要求自动刷新与手动刷新"显示一样"）。"""
    return {"kind": kind, "running": True,
            "message": STORE_OPENING_LINES.get(kind, "准备中…"),
            "result": {}, "started_at": started_at}


def store_status_payload(task: dict[str, Any] | None, *, scan: dict[str, Any]) -> dict[str, Any]:
    """前端轮询的商城任务状态（进度 + 上次批量扫描结果，两件事共用一个入口）。"""
    current = task or {}
    return {"ok": True,
            "running": bool(current.get("running")),
            "kind": str(current.get("kind") or ""),
            "message": str(current.get("message") or ""),
            "result": current.get("result") or {},
            "scan": scan}


def store_done_fields(message: str, *, result: Any = None) -> dict[str, Any]:
    """任务正常结束时回写状态行的字段（running 一定要落回 False，否则进度条永远转）。"""
    fields: dict[str, Any] = {"running": False, "message": message}
    if result is not None:
        fields["result"] = result
    return fields


def store_failure_fields(*, what: str, exc: BaseException) -> dict[str, Any]:
    """任务失败时回写状态行：**用中文说清是哪一步失败**，不把英文异常直接给前端。"""
    return {"running": False, "message": f"{what}失败：{exc}"}


def store_failure_log(*, what: str, exc: BaseException) -> str:
    """失败那行日志（同一句给日志页，方便事后对时间线）。"""
    return f"商城: {what}失败（{exc}）"


def format_age(seconds: Any) -> str:
    """把"多少秒以前"说成人话（索引状态提示用）。"""
    try:
        value = max(0.0, float(seconds or 0))
    except (TypeError, ValueError):
        value = 0.0
    if value < 120:
        return "刚刚"
    if value < 3600:
        return f"{int(value // 60)} 分钟前"
    if value < 86400:
        return f"{int(value // 3600)} 小时前"
    return f"{int(value // 86400)} 天前"


def index_message(index: dict[str, Any], state: dict[str, Any]) -> str:
    """索引任务结束后给用户看的一句话 —— **必须如实**（刷新失败/残缺不许说"就绪"）。

    旧实现无论刷新成功、失败还是残缺都写"索引就绪（N 个 Mod）"，于是"少了一批 Mod"
    与"用的是几天前的数据"都看不出来（2026-11-07 用户实测）。
    """
    items = int(state.get("items") or 0)
    total = int(state.get("total") or items)
    if index.get("reused_cache"):
        age_text = format_age(state.get("age"))
        which = "上次缓存的索引" if age_text == "刚刚" else f"{age_text}的索引"
        return f"索引刷新失败，暂用{which}（{items} 个 Mod）—— 下次进商城会自动重试"
    if not state.get("complete"):
        parts = [f"索引不完整（{items}/{total} 个 Mod"]
        failed = len(state.get("failed_pages") or [])
        if failed:
            parts.append(f"，{failed} 页没取到")
        reused = int(state.get("reused") or 0)
        if reused:
            parts.append(f"，已补回 {reused} 条旧条目")
        return "".join(parts) + "）—— 稍后会自动重试，也可点「刷新索引」立即重来"
    return f"索引就绪（{items} 个 Mod）"


def prefetch_wanted(state: dict[str, Any], *, has_items: bool,
                    ttl_complete: float, ttl_incomplete: float) -> bool:
    """这份索引"还该不该拉"：**完整**索引按一天算；**残缺**索引 10 分钟后就能再试。

    残缺不该等一整天 —— 那段时间里被漏掉的 Mod 用户根本看不到。空索引一律算"该拉"。
    """
    if not has_items:
        return False
    fresh_enough = (ttl_complete if state.get("complete")
                    else min(ttl_complete, ttl_incomplete))
    return bool(float(state.get("age") or 0) < fresh_enough)


def prefetch_cached_payload(state: dict[str, Any]) -> dict[str, Any]:
    """缓存够新就直接返回的载荷（"多久以前更新过、共几个、完不完整"）。"""
    return {"ok": True, "cached": True, "total": int(state.get("items") or 0),
            "age": int(float(state.get("age") or 0)),
            "complete": bool(state.get("complete"))}


def warm_up_log(result: dict[str, Any]) -> str:
    """开机预热刷商城索引之后写的那一行（让人看得出"这次刷了/没刷、为什么"）。"""
    if result.get("ok") and result.get("started"):
        return "商城索引：程序启动后自动刷新已开始（进度见商城页状态行）"
    if result.get("cached"):
        return (f"商城索引：{format_age(result.get('age'))}更新过"
                f"（{result.get('total') or 0} 个 Mod），本次不刷新")
    return f"商城索引：自动刷新未开始（{result.get('message') or '未知原因'}）"


def head_refresh_skip(result: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """顶部增量刷新的**跳过**分支：给前端的载荷 + 一行日志（busy / 还没索引）。

    前端不该因此报错（这两条都是"稍后会自己好"的正常状态）；日志必须有，
    否则用户在界面上完全判断不出"顶部到底刷过没有"（2026-11-07 实测）。
    """
    busy = bool(result.get("busy"))
    need_full = bool(result.get("need_full"))
    payload: dict[str, Any] = {"ok": False, "added": 0, "busy": busy, "need_full": need_full}
    if busy:
        return ({**payload, "message": "索引正在全量刷新，稍后自动继续"},
                "商城: 顶部增量刷新跳过（正在全量刷新）")
    if need_full:
        return ({**payload, "message": "还没有本地索引，先做一次全量索引"},
                "商城: 顶部增量刷新跳过（还没有本地索引）")
    return payload, ""


def head_refresh_payload(result: dict[str, Any], *, counts: dict[str, Any],
                         index: dict[str, Any]) -> dict[str, Any]:
    """顶部增量刷新成功时的载荷：加了几条 + 与列表同源的分类计数 + 索引状态。"""
    return {"ok": True, "added": int(result.get("added") or 0),
            "counts": counts, "index": index}


def head_refresh_log(result: dict[str, Any], *, index_items: int) -> str:
    """成功也要落一行（+N 条）；只写"索引 N 小时前"时用户根本看不出刷没刷。"""
    return f"商城: 顶部增量刷新 +{int(result.get('added') or 0)} 条（索引 {index_items} 个）"


def scan_payload(verdict: dict[str, Any], *, checked_at: str, index_size: int) -> dict[str, Any]:
    """批量扫描的结果载荷（落盘与状态行共用同一份）。"""
    return {**verdict, "checked_at": checked_at, "index_size": index_size}


def scan_summary(verdict: dict[str, Any]) -> str:
    """扫描完成时状态行上那句话（有更新几个、远端找不到几个）。"""
    return (f"扫描完成：{len(verdict.get('updates') or [])} 个有更新，"
            f"{len(verdict.get('missing') or [])} 个远端已找不到")


def scan_log(verdict: dict[str, Any]) -> str:
    """扫描完成那行日志（多带一个"检查了几个"）。"""
    return (f"商城: 批量扫描完成 —— 检查 {int(verdict.get('scanned') or 0)} 个，"
            f"有更新 {len(verdict.get('updates') or [])} 个，"
            f"远端已找不到 {len(verdict.get('missing') or [])} 个")


def store_bad_request_message(detail: Any, *, hint: str = "") -> str:
    """站点**明确拒绝**时的中文说明（hint 用于区分"参数问题"这类细分）。"""
    suffix = f"（{hint}）" if hint else ""
    return f"香蕉网拒绝了这次请求{suffix}：{detail}"


def store_unreachable_message(detail: Any = "") -> str:
    """连不上香蕉网时的中文说明 —— **下一步怎么做写在里面**（检查 VPN / 加速器）。"""
    text = "访问不上香蕉网（超时 / DNS / 证书 / 地区限制）—— 建议检查 VPN 或加速器后重试。"
    suffix = str(detail or "")
    return text + (f"（{suffix}）" if suffix else "")


def store_reject_log(detail: Any) -> str:
    """顶部增量刷新被站点拒绝时那行日志。"""
    return f"商城: 顶部增量刷新失败（香蕉网拒绝）：{detail}"


def store_unreachable_log(detail: Any) -> str:
    """顶部增量刷新连不上时那行日志。"""
    return f"商城: 顶部增量刷新失败（连不上香蕉网）：{detail}"


def update_request(ids: Sequence[Any], *, saved_rows: Sequence[Any]
                   ) -> tuple[list[int], dict[str, Any] | None]:
    """「一键更新」要更新的 id 清单 + 清单为空时给用户的那句原因。

    用户勾的优先，没勾就用上次扫描结果；**只认正整数**（0 / 负数 / 非数字都是脏数据，
    不该拼成 .../mods/0 这种地址）。空清单要分成两种原因说清楚，别让用户对着"未知原因"发呆。
    """
    wanted = _int_list(ids)
    if not wanted:
        if not saved_rows:
            return [], {"ok": False, "message": "还没有可用的扫描结果 —— 先点「索引更新」"}
        wanted = _int_list([
            row.get("source_id") if isinstance(row, dict) else 0 for row in saved_rows])
    cleaned = [mod_id for mod_id in wanted if mod_id > 0]
    if not cleaned:
        return [], {"ok": False, "message": "没有要更新的东西（列表里没有可用的 Mod 编号）"}
    return cleaned, None


def _int_list(values: Iterable[Any]) -> list[int]:
    """把一串可能带脏值的东西转成整数列表（转不动的直接丢）。"""
    out: list[int] = []
    for value in values:
        try:
            out.append(int(value))
        except (TypeError, ValueError):
            continue
    return out