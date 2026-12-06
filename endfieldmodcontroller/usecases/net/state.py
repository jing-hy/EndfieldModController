# SPDX-License-Identifier: AGPL-3.0-only
"""多线下载器的**进程内状态**：线路成绩的 DNS 冷却、加速是否在跑、用户选的策略与镜像。

这里只有内存里的几个字典与锁，不碰文件也不碰网络 —— 所以可以随便单测。
门面 `fastnet` re-export 的是**同一批对象**（`_STATE` / `_DNS_DEAD` / `_TOKEN_CACHE`），
patch 任一处两边都生效。"""
from __future__ import annotations

import threading
import time
from typing import Any

from ...net.constants import DEFAULT_LINES, LINE_MODES, POLICIES

# ⚠️ 2026-10-04：**DNS 解析失败的线路必须被临时跳过**。
# 原逻辑把 `getaddrinfo failed` 当成"全网故障、不计入这条线路的失败"（本意很对：
# 一次 DNS 抖动不该把好线路冤枉掉）—— 但后果是**域名已经没了的线路永远不进冷却、
# 永远排在候选里**，每次下载都先白试它一遍。用户实测现场：日志里一秒内刷了十几遍
# 「线路 gh.xmly.dev 失败：getaddrinfo failed」+「下载失败：所有线路都失败」。
# 现在给它单独一个**短冷却**（不动既有缓存结构）：域名真死了，也只会每 10 分钟白试一次。
_DNS_DEAD: dict[str, float] = {}   # 冷却时长 `DNS_DEAD_TTL` 在 net/constants.py


# 全局：当前是否有加速下载在跑（给界面显示"加速中 / 已关闭"）
_STATE_LOCK = threading.Lock()
_STATE: dict[str, Any] = {"active": 0, "last": None, "policy": "auto", "line_mode": "auto"}


def set_policy(policy: str) -> None:
    with _STATE_LOCK:
        _STATE["policy"] = policy if policy in POLICIES else "auto"


def get_policy() -> str:
    with _STATE_LOCK:
        return str(_STATE.get("policy") or "auto")


def set_line_mode(mode: str) -> None:
    with _STATE_LOCK:
        _STATE["line_mode"] = mode if mode in LINE_MODES else "auto"


def get_line_mode() -> str:
    with _STATE_LOCK:
        return str(_STATE.get("line_mode") or "auto")


# ── 「GitHub 镜像源」：用户明确指定走哪一条（2026-11-18 用户要求）─────────
#
# 用户原话：「另外要加一下 github 镜像表」+ 截图（界面上「选择源」的单选列表：
# 每项一个名字 + 地址、选中的打勾、旁边还有「测试连通性」）。
# 语义：
#   ""        = 自动（沿用原来的"直连优先，慢/断才换镜像"，镜像内部按实测速度排序）
#   "direct"  = 只用直连
#   "<host>"  = 优先用这条镜像（其余线路仍然兜底，免得那条也挂了就彻底下不动）
# 注意它和 `line_mode` 不是一回事：line_mode 决定"要不要用镜像"，这里决定"用哪一条"。
MIRROR_MODES = ("", "direct")


def _known_mirror_names() -> list[str]:
    return [line.name for line in DEFAULT_LINES[1:]]


def set_mirror(name: str) -> None:
    """选定镜像源；不认识的名字一律当"自动"（绝不因为一个脏值把下载搞停）。"""
    value = str(name or "").strip()
    if value not in MIRROR_MODES and value not in _known_mirror_names():
        value = ""
    with _STATE_LOCK:
        _STATE["mirror"] = value


def get_mirror() -> str:
    with _STATE_LOCK:
        return str(_STATE.get("mirror") or "")


def status() -> dict[str, Any]:
    """界面用：加速是否正在进行、上一次的结果。"""
    with _STATE_LOCK:
        return {
            "policy": _STATE.get("policy"),
            "line_mode": _STATE.get("line_mode"),
            "active": int(_STATE.get("active") or 0),
            "boosting": bool(_STATE.get("active")),
            "last": _STATE.get("last"),
        }


# 「本机有没有 GitHub token」的进程内缓存（None = 还没探过）。
# 探测本身在 `net/env.py`（要读环境变量），这里只记结论 —— 让判定函数保持纯内存。
_TOKEN_CACHE: list[bool | None] = [None]


def token_present() -> bool:
    """本机有没有可用的 GitHub token（读进程内结论；没探过就是"没有"）。

    **探测在编排层做**（`download_file` 开头调端口 `environment.github_token_present()`，
    结论写进 `_TOKEN_CACHE`）—— 本文件不碰环境变量，才能保持纯内存、可单测。
    缓存对象与门面 `fastnet._TOKEN_CACHE` 是同一个 list，测试直接写它即可。
    """
    return bool(_TOKEN_CACHE[0])


def ensure_token(ports: Any) -> bool:
    """第一次需要时探一次 token，之后用缓存（判据与"检查更新"同一处）。"""
    if _TOKEN_CACHE[0] is None:
        _TOKEN_CACHE[0] = bool(ports.environment.github_token_present())
    return bool(_TOKEN_CACHE[0])


def _note_speed(done: int, total: int) -> None:
    """把"当下这次下载的速度"记进**全局状态**，让任何界面都能读到。

    ⚠️ 2026-10-04（用户报「进度条只是刷新慢，**速度卡一直横线**」）：
    速度原先只在 `api._make_dep_progress().byte_progress` 里算，而**一键启动**那条路
    （`launcher.launch` → `runtime_deps.ensure_all(progress=...)`）**根本没传 byte_progress**
    ⇒ 依赖页读 `_dep_task.speed_bps` 永远是 0 ⇒ 横线；进度也只能靠"一项完成跳一下"。
    现在改成**在 fastnet 内部采样**（任何调用方、任何路径都经过这里），UI 通过
    `global_speed()` 就能拿到实时速度 —— 不再依赖调用方记不记得接线。
    """
    now = time.time()
    with _STATE_LOCK:
        previous = _STATE.get("speed_sample")
        if not previous:
            _STATE["speed_sample"] = (now, int(done))
            return
        prev_at, prev_done = previous
        span = now - prev_at
        # ⚠️⚠️ **基准点只在间隔够长时才滑动**（2026-10-04 实测踩到）：
        # 回调是"每读 256 KB 一次"，实测间隔只有 **0.12 秒** —— 如果每次都把基准点推到最新，
        # `span` 就永远到不了 0.4 秒，速度**永远算不出来**（实测 `global_speed()` 一直是 0）。
        # 现在保持基准点不动、直到攒够 0.4 秒再算一次并滑动 —— 短间隔的采样直接忽略。
        if span < 0.4:
            return
        if done >= prev_done:
            instant = (int(done) - int(prev_done)) / span
            old = float(_STATE.get("speed_bps") or 0.0)
            _STATE["speed_bps"] = instant if old <= 0 else old * 0.6 + instant * 0.4
            _STATE["speed_at"] = now
        _STATE["speed_sample"] = (now, int(done))


def global_speed() -> float:
    """最近一次下载的平滑速度（MB/s 的字节口径 = B/s）；超过 3 秒没有新数据就归零。

    归零是**故意的**：下载之间的空档（解压 / 安装 / 校验）不该继续挂着一个早就不动的
    速度值，那会让用户以为卡住了（用户 2026-10-03 报过同类现象）。
    """
    with _STATE_LOCK:
        value = float(_STATE.get("speed_bps") or 0.0)
        at = float(_STATE.get("speed_at") or 0.0)
    return value if (time.time() - at) <= 3.0 else 0.0