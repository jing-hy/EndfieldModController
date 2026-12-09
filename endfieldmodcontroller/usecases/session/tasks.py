# SPDX-License-Identifier: AGPL-3.0-only
"""任务调度：四类后台任务的**阶段、进度聚合、取消判定、完成后的缓存失效**。

    api/mixins/{download,store}.py   （清洗参数 → 调这里 → 把结果映射回 js_api 形状）
                ↓ 只依赖
    usecases/session/tasks.py        （本文件：只判断、只算、只拼文案，不碰 IO）

四类任务（`ports.STATE_KEYS` 里登记的台账）：**Mod 下载**（`mod_dl` / `mod_dl_pending`：
队列去重、批次重置、暂停/终止判定、进度聚合、卡死判定、收尾文案）、**商城索引**
（`store_task`：只许一个、TTL 两档、状态行文案）、**组件/依赖更新**与**自更新**
（`dep_task` / `official_task`：进度体由各自门面维护，这里只管四类合起来的条数与速度）。

⚠️ **本文件不 import 任何门面、也不 import `os` / `subprocess` / 线程**（红线测试钉住）：
"怎么动手"（调 `moddl` / 起线程 / 读写文件）全在接口层，这里的每个函数只吃普通 dict
（台账由接口层在**锁内**取出、交给这里判断、再写回 —— 锁是并发原语，留在接口层）。
"""
from __future__ import annotations

from typing import Any, Callable, Iterable, Sequence

#: 还在"干活"的下载状态（卡死判定只认这几个：等着的任务本来就没数据往来）。
STALLABLE_STATUSES = ("下载中", "解压中")
#: 「继续」要放回待办队列的状态。
RESUMABLE_STATUSES = ("已暂停", "已终止")
#: 暂停时给用户看的那半句（**保留断点**是这里唯一的承诺）。
PAUSED_NOTE = "暂停中（点「继续」会从断点接着下）"
CONTROL_REFUSALS: dict[str, str] = {
    "pause": "这一类下载暂时不支持暂停",
    "resume": "这一类下载暂时不支持继续",
    "cancel": "这一类下载暂时不支持终止",
    "clear": "只能清除 Mod 下载队列的记录",
}
#: 商城后台任务按类型给的开场白（索引刷新与批量扫描共用同一套状态行）。
STORE_OPENING_LINES = {"index": "正在刷新索引…", "scan": "准备中…"}


# ─────────────────────── ① Mod 下载队列 ───────────────────────


def queue_item(link: str, name: str) -> dict[str, Any]:
    """新任务项的初始形状（`origin_url` 记用户粘的那个，香蕉网常是页面地址）。"""
    return {
        "url": link, "origin_url": link, "name": name, "status": "等待中",
        "percent": 0, "received": 0, "size": 0, "message": "", "path": "",
    }


def split_new_links(items: Sequence[dict[str, Any]], links: Sequence[str]) -> tuple[list[str], int]:
    """从待加链接里挑出队列还没有的（同来源 URL 只留一个），并给出跳过数。

    商城里连点同一个 Mod 不该下两份 —— 判据是 `origin_url`（退回 `url`）。
    """
    known = {str(item.get("origin_url") or item.get("url") or "") for item in items}
    fresh = [link for link in links if link not in known]
    return fresh, len(links) - len(fresh)


def start_batch(state: dict[str, Any] | None, *, started_at: str,
                downloads_dir: str) -> dict[str, Any]:
    """开一批新任务（或续接上一批）：**保留已入库的 items**，只重置批次标志。

    ⚠️ 2026-11-28（用户：「本次已入库不应该下完就清零」）：旧逻辑在上一批结束时重建台账，
    把已入库的项整份丢掉 ⇒ 卡片消失。现在只重置批次标志；重启（台账为空）才整份重开。
    """
    if not state or not state.get("items"):
        return {"cancel": False, "pause": False, "started_at": started_at,
                "done": False, "dir": downloads_dir, "items": []}
    state["done"] = False
    state["cancel"] = False
    state["pause"] = False
    state["started_at"] = started_at
    state["dir"] = downloads_dir
    return state


def already_queued(current: Sequence[dict[str, Any]], skipped: int) -> dict[str, Any]:
    """一个都没加进去时的载荷（**照样如实回报跳过了几个**）。"""
    items = list(current)
    return {"ok": True, "added": 0, "skipped": skipped, "queued": len(items),
            "message": "这些已经在下载队列里了", "items": items}


def queue_message(*, added: int, skipped: int, queued: int, downloads_dir: str) -> str:
    """「加入了几个、跳过几个、现在队列多长」那一行日志。"""
    extra = f"（另有 {skipped} 个已在队列里，跳过）" if skipped else ""
    return f"Mod 下载: 加入 {added} 个任务{extra}，当前队列 {queued} 个 → {downloads_dir}"


def add_result(*, added: int, skipped: int, items: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """`start_mod_download` 的返回形状（字段是老契约，一个都不许少）。"""
    rows = list(items)
    return {"ok": True, "added": added, "total": added, "skipped": skipped,
            "queued": len(rows), "items": rows}


# ─────────────────────── ② 暂停 / 终止 / 继续 / 清除 ───────────────────────


def set_stop_flags(state: dict[str, Any], *, paused: bool) -> None:
    """只立一个标志：暂停与终止互斥（点暂停就得清掉终止，反过来也一样）。"""
    state["pause"] = bool(paused)
    state["cancel"] = not bool(paused)


def is_stopped(state: dict[str, Any]) -> bool:
    """用户点过暂停或终止了吗 —— 两者都让 worker 在下个数据块边界停下。"""
    return bool(state.get("cancel") or state.get("pause"))


def stop_labels(paused: bool, *, cleaned: bool = True) -> tuple[str, str]:
    """停下时写进任务的状态与说明：**都不是失败**，且暂停要明说还能续。

    `cleaned` 区分口径：收尾写「已终止（半成品已清掉）」，`moddl.download()` 回传的只写「已终止」。
    """
    if paused:
        return "已暂停", PAUSED_NOTE
    return "已终止", "已终止（半成品已清掉）" if cleaned else "已终止"


def stop_log(*, paused: bool) -> str:
    """用户点暂停 / 终止时写的那一行。"""
    return "Mod 下载: 用户点了暂停（保留断点）" if paused else "Mod 下载: 用户点了终止"


def resume_plan(items: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """把「已暂停 / 已终止」的任务放回待办：状态改回等待中、清掉说明。

    ⚠️ 2026-10-07 起「继续」与「追加任务」共用同一套机制（放回待办 + 按 worker 标记
    决定要不要起线程）；以前两条路各写一份判断，正是两个 worker 并发的温床。
    """
    pending = [item for item in items if item.get("status") in RESUMABLE_STATUSES]
    for item in pending:
        item["status"] = "等待中"
        item["message"] = ""
    return pending


def clear_refusal(active_count: int) -> dict[str, Any] | None:
    """「清除记录」的判据：还有任务在跑就**如实拒绝**（不能把正在下的也抹掉）。"""
    if active_count:
        return {"ok": False, "message": f"还有 {active_count} 个任务在跑，等它们结束再清"}
    return None


def empty_queue() -> dict[str, Any]:
    """清空后的台账形状（重启态）。"""
    return {"items": [], "done": True, "started_at": "", "dir": ""}


def control_refusal(task_id: str, *, kind: str, action: str) -> dict[str, Any] | None:
    """下载页的暂停/继续/终止/清除只支持 Mod 队列 —— 别的类型要**如实拒绝**。

    不给"点了没反应"的假按钮：依赖 / 组件下载是 `ensure_all` 顺下来的一条流程，
    没有"停在中间"的语义。
    """
    if task_id and task_id != kind:
        return {"ok": False, "message": CONTROL_REFUSALS.get(action, "这一类下载暂时不支持该操作")}
    return None


# ─────────────────────── ③ worker 取件与收尾 ───────────────────────


def worker_finished(state: dict[str, Any]) -> tuple[bool, bool]:
    """worker 取不到活了：把批次标记为结束，并回报用户是「暂停 / 终止 / 跑完」。"""
    state["done"] = True
    return bool(state.get("pause")), bool(state.get("cancel"))


def worker_finished_message(*, paused: bool, stopped: bool, counts: dict[str, Any]) -> str:
    """worker 退出时那一行：**用户停的**与**全部结束**必须分开说。

    ⚠️ 2026-10-04（用户报过「暂停显示已下载并入库 1 个」）：用户主动停的时候不能写
    "全部结束"——他会以为没停下；也不能把"已下完并入库的那几个"说成还在跑。
    """
    imported = int(counts.get("imported") or 0)
    if paused or stopped:
        tail = "其余保留断点，点「继续」接着下" if paused else "半成品已清理"
        return (f"Mod 下载: 已{'暂停' if paused else '终止'}"
                f"（本次已完成入库 {imported} 个，{tail}）")
    return (f"Mod 下载: 全部结束（入库 {imported}，"
            f"需手动解压 {int(counts.get('manual') or 0)}，"
            f"失败 {int(counts.get('failed') or 0)}）")


def worker_crashed(exc: BaseException) -> str:
    """worker 崩了的那一行（**故障原文只进日志**，界面上不出现英文异常）。"""
    return f"Mod 下载: 工作线程异常（{exc}）"


# ─────────────────────── ④ 进度聚合与卡死判定 ───────────────────────


def progress_totals(items: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """字节口径的总进度与总速度（下载页与依赖页那根进度条读它）。"""
    return {
        "done_bytes": sum(int(item.get("received") or 0) for item in items),
        "total_bytes": sum(int(item.get("size") or 0) for item in items),
        "speed_bps": sum(float(item.get("speed_bps") or 0.0) for item in items),
    }


def stall_message(limit_seconds: float) -> str:
    """卡死判定给用户看的那句话（含下一步：可重试、或开加速器后重试）。"""
    return (f"超过 {int(limit_seconds) // 60} 分钟没有任何数据往来，"
            "判定为卡死（线路断了 / 站点不通）—— 可重试，或开加速器后重试")


def stall_scan(items: Iterable[dict[str, Any]], *, now: float,
               limit_seconds: float) -> list[dict[str, Any]]:
    """把长时间**零字节增长**的任务就地判成失败，返回被判定的那些（调用方据此写日志）：
    判据是"没有数据往来"而不是总时长 —— 正常慢速下载每几秒都会有字节进来，不能误伤。
    """
    stalled: list[dict[str, Any]] = []
    for item in items:
        if item.get("status") not in STALLABLE_STATUSES:
            continue
        if now - float(item.get("last_tick") or now) <= limit_seconds:
            continue
        item["status"] = "失败"
        item["message"] = stall_message(limit_seconds)
        item["stalled"] = True
        stalled.append(item)
    return stalled

def stall_log(item: dict[str, Any]) -> str:
    """卡死一条的日志行。"""
    return f"Mod 下载: {item.get('name') or item.get('url')} 卡死（长时间无数据），已判失败"


def progress_tick(item: dict[str, Any], history: list[tuple[float, int]], *, done: int,
                  total: int, now: float, wall_clock: float, window: float = 5.0,
                  min_span: float = 0.5) -> None:
    """一次字节进度回调：写百分比 + 用**滑动窗口**（最近 5 秒）算速度。

    为什么用窗口：**总字节 / 总耗时**会被开头那段探测拖低，**瞬时值**又会跳
    （用户 2026-10-02：「下载过程要有进度条显示速度」）。
    """
    item["received"] = int(done)
    item["size"] = int(total or 0)
    item["percent"] = int(done * 100 / total) if total else 0
    item["last_tick"] = wall_clock          # 卡死检测用（见 mod_download_progress）
    history.append((now, int(done)))
    while len(history) > 1 and now - history[0][0] > window:
        history.pop(0)
    span = now - history[0][0]
    if span >= min_span:
        item["speed_bps"] = max(0, int(done - history[0][1])) / span


def download_progress_payload(*, items: Sequence[dict[str, Any]], done: bool, state: dict[str, Any],
                              counts: dict[str, Any], downloads_dir: str,
                              boost: dict[str, Any]) -> dict[str, Any]:
    """`mod_download_progress` 的返回（**老契约，字段一个都不许少**）。

    ⚠️ 2026-10-03：加速状态那几个（policy / threads / accelerating / last_report）**必须
    一起返回** —— 曾经写进局部 payload 却忘了带进返回值，前端永远拿到空值。
    """
    totals = progress_totals(items)
    return {
        "ok": True,
        "items": list(items),
        "done": bool(done),
        "counts": counts,
        "dir": state.get("dir", downloads_dir),
        "started_at": state.get("started_at", ""),
        "done_bytes": totals["done_bytes"],
        "total_bytes": totals["total_bytes"],
        "speed_bps": totals["speed_bps"],
        "policy": boost.get("policy", ""),
        "threads": boost.get("threads", 0),
        "accelerating": boost.get("accelerating", False),
        "last_report": boost.get("last_report", {}),
    }


def fill_cover_data(items: Iterable[dict[str, Any]], *, data_uri: Callable[[str], str]) -> None:
    """把封面临时转成 data URI 并缓存在任务上（**只转一次**）：WebView2 里 `file://`
    读不到本地图，而封面文件随后就会被收尾清掉。data_uri 是接口层给的"怎么读"。
    """
    for item in items:
        if item.get("cover") and "cover_data" not in item:
            item["cover_data"] = data_uri(str(item["cover"]))


def active_summary(*, mod_active: int, mod_speed: float,
                   dep: dict[str, Any] | None = None,
                   avatars: dict[str, Any] | None = None,
                   official: dict[str, Any] | None = None) -> dict[str, Any]:
    """**四类任务合起来**算"几个在跑、总速度多少"（侧栏徽标读它）。

    依赖 / 自更新任务各算一条（它们没有字节口径的 size，只报 `speed_bps`）；
    角色立绘任务只算条数（它不报速度）。
    """
    active = int(mod_active)
    speed = float(mod_speed)
    for task in (dep, official):
        current = task or {}
        if current.get("running"):
            active += 1
            speed += float(current.get("speed_bps") or 0.0)
    if (avatars or {}).get("running"):
        active += 1
    return {"active": active, "speed_bps": speed}


# ─────────────────────── ⑤ 任务项阶段（下载结果 → 任务行）───────────────────────


def gamebanana_note(profile: dict[str, Any], *, version: str, file_count: int,
                    aux_files: int) -> str:
    """任务行上那句「香蕉网来的、什么版本、按哪条更新记录的清单下的」。

    用户 2026-10-04 的口径是「先看最新版需要下什么，再决定下哪些」；没有更新记录时才
    说"按更新时间取最新主包"。
    """
    notes = [f"香蕉网：{profile.get('name') or ''}"]
    if profile.get("author"):
        notes.append(f"作者 {profile['author']}")
    if version:
        notes.append(str(version))
    latest = profile.get("latest_update") or {}
    if latest:
        label = f"最新更新 v{latest['version']}" if latest.get("version") else "最新更新"
        notes.append(f"按{label}的资源清单下载 {1 + aux_files} 个文件")
        if latest.get("text"):
            notes.append(f"更新说明：{str(latest['text'])[:120]}")
        missing = profile.get("required_missing") or []
        if missing:
            notes.append(f"（清单里有 {len(missing)} 个文件已被作者删除，已跳过）")
    elif file_count > 1:
        notes.append(f"共 {file_count} 个文件，这个页面没有更新记录，按更新时间取最新主包")
    if aux_files:
        notes.append(f"另有 {aux_files} 个配套文件会一并下载")
    return " · ".join(notes)


def foreign_game_message(game: str) -> str:
    """这个 Mod 不属于终末地时给用户的提示（空串 = 不用提示）。"""
    name = str(game or "")
    if not name or "endfield" in name.lower():
        return ""
    return f"⚠ 这个 Mod 属于「{name}」，不是终末地的"


def gamebanana_fields(profile: dict[str, Any], *, picked: dict[str, Any], aux_files: Sequence[Any],
                      mod_id: int, current_name: str = "") -> dict[str, Any]:
    """香蕉网探测结果 → 任务行要写的字段（标题/作者/分类/真实直链/说明…）。

    ⚠️ 分类只在站点给了 path 时写（拿不到就别写空值，否则会把"未知"当"有分类"）；
    url 必须换成 picked 里的**真实文件直链**，页面地址留在 `origin_url`。
    """
    fields: dict[str, Any] = {
        "title": profile.get("name") or "",
        "author": profile.get("author") or "",
        "game": profile.get("game") or "",
        "page": profile.get("page", ""),
    }
    category = profile.get("category") or {}
    if category.get("path"):
        fields["site_category"] = str(category["path"])
        fields["site_category_root"] = str(category.get("root") or "")
        fields["site_id"] = str(mod_id)
    version = picked.get("version") or profile.get("version") or ""
    fields["version"] = version
    fields["url"] = picked["url"]
    fields["name"] = picked.get("file") or current_name or ""
    fields["note"] = gamebanana_note(
        profile, version=str(version or ""),
        file_count=len(profile.get("files") or []), aux_files=len(aux_files))
    foreign = foreign_game_message(str(profile.get("game") or ""))
    if foreign:
        fields["message"] = foreign
    return fields


def banana_unreachable(exc: BaseException) -> tuple[dict[str, Any], str]:
    """访问不上香蕉网：任务行字段 + 日志行（**整批里其它任务照常跑**）。

    下一步写在里面（检查 VPN / 加速器），英文异常原文只截 120 字进括号。
    """
    detail = str(exc)[:120]
    fields = {"status": "失败", "unreachable": True,
              "message": ("访问不上香蕉网（超时 / DNS / 证书 / 地区限制）—— "
                          "建议检查 VPN 或加速器后重试。" + (f"（{detail}）" if detail else ""))}
    return fields, f"Mod 下载: 香蕉网 访问失败：{exc}"


def download_failed(error: str, *, slow: bool) -> dict[str, Any]:
    """下载没拿到文件时写进任务行的字段（「慢到被放弃」要能和「文件坏了」区分开）。"""
    fields: dict[str, Any] = {"status": "失败", "message": error or "下载失败"}
    if slow:
        fields["slow"] = True
    return fields


def manual_extract_fields(*, path: Any, library_dir: Any, message: str) -> dict[str, Any]:
    """「需手动解压」——**必须给出文件在哪、要放到哪**，别只写"请手动解压"。

    ⚠️ 2026-10-03 用户原话：「下载或拖入解压失败或不支持没有弹出目标库和文件原位置，
    让用户手动解压」——只写"把文件夹拖进 Mod 库"是不够的，他不知道那个文件在哪。
    """
    return {"status": "需手动解压", "source_path": str(path),
            "target_dir": str(library_dir), "message": message}


def import_succeeded(result: dict[str, Any]) -> dict[str, Any]:
    """入库成功时写进任务行的字段（状态/编号/分组/待确认/警告与给用户看的那一句）。

    ⚠️ **「已解压进库」与「库里多了个 Mod」不是一回事**（2026-11-29 现场：香蕉网
    「基石配色-管理员」只带一个 .bem，没有 .ini ⇒ 不会成为 Mod 条目）。所以 warning
    单独挂出来，前端据此换成黄色徽章并说清原因，而不是一句绿色「已入库」让人去服装页白找。
    """
    warning = str(result.get("warning") or "")
    return {
        "status": "已入库",
        "mod_id": result.get("mod_id", ""),
        "group": result.get("group", ""),
        "need_confirm": bool(result.get("need_confirm")),
        "warning": warning,
        "message": warning or result.get("name") or "已解压进 Mod 库",
    }


def import_failed(result: dict[str, Any], *, fallback_path: Any, fallback_dir: Any,
                  hint: str) -> dict[str, Any]:
    """解压/入库失败时写进任务行的字段：**优先用解析结果给的路径**，没有才退回本次的。

    `_import_archive_file` 拿到的那个 path 才是最终落盘的文件（可能已被按内容补过后缀）。
    """
    return {"status": "需手动解压",
            "source_path": str(result.get("source_path") or fallback_path),
            "target_dir": str(result.get("target_dir") or fallback_dir),
            "message": result.get("message") or hint}


def source_sidecar_fields(item: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """`mod.meta.json` 里**只补来源类字段**（返回"只补空的默认值"与"以本次为准的覆盖值"）。

    ⚠️⚠️ **绝不碰 kind / group / character**：`core.infer_kind_and_group()` 只要看到
    meta 里有 kind 就**整块跳过自动判据**（那句"用户显式指定过"）—— 在这里写 kind 等于
    把自动识别永久冻住，正是"看着接了、其实把判据废了"。
    """
    defaults: dict[str, Any] = {}
    if item.get("mod_id"):
        defaults["id"] = str(item["mod_id"])
    name = str(item.get("title") or item.get("name") or "")
    if name:
        defaults["name"] = name
    overrides: dict[str, Any] = {}
    if item.get("site_category"):
        overrides = {"source": "gamebanana",
                     "source_id": str(item.get("site_id") or ""),
                     "source_page": str(item.get("page") or ""),
                     "site_category": str(item["site_category"]),
                     "site_category_root": str(item.get("site_category_root") or "")}
    return defaults, overrides


def same_source(info: dict[str, Any], *, source_url: str, file_url: str) -> bool:
    """库里的 download-info 与这次下载**确认同源**吗（只认网址**完全相等**，不猜名字）。

    用户 2026-10-03：「对于确认下载地址一致的，要在入库的时候移出旧的」——
    名字相同但来源不同的两个包（作者重发）绝不能误伤。
    """
    src = str(source_url or "").strip()
    fil = str(file_url or "").strip()
    if src and str(info.get("来源网址") or "").strip() == src:
        return True
    return bool(fil and str(info.get("文件网址") or "").strip() == fil)


def needs_mods_rescan(*, imported: bool, wrote_metadata: bool, cover_saved: bool) -> bool:
    """入库收尾之后 Mod 列表缓存是不是**已经过期**（完成后的缓存失效）。

    ⚠️ 2026-11-29（用户：「有图片，不重启识别不到」）：收尾刚改过库目录（写
    `mod.meta.json`、拷 `cover.jpg`、还可能移走旧版），而 `_mods()` 的扫描结果在
    **解压那一刻**就缓存好了 —— 不失效的话前端拿到的仍是"没有封面"的旧列表。
    这里只**清缓存**（下一次列表请求会重扫），不在下载线程里做重活。
    """
    return bool(imported or wrote_metadata or cover_saved)


# ─────────────────────── ⑥ 商城索引任务 ───────────────────────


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