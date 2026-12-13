# SPDX-License-Identifier: AGPL-3.0-only
"""前端接口层（`api/mixins/`）的会话端口（**由用例层声明**，接口层实现，组合根注入）。

    api/mixins/*.py          （参数清洗 → 调用例 → 把结果映射回 js_api 形状）
            ↓ 只依赖
    usecases/session/*.py    （会话状态 / 任务调度 / 启动预检 / 导入会话 / 设置保存 / 组件开关 / 诊断界面）
            ↓ 只依赖
    usecases/session/ports.py（本文件：Protocol）
            ↑ 实现
    adapters/session_ports.py（薄转发到既有门面与 `launcher` / `diagnostics`）

三个端口的边界按"谁能碰 OS / 谁能碰界面"划：

* **Observe** —— 事件推送与日志（界面要看的文案、诊断留痕）；
* **State** —— 界面状态存储（api 实例上的**可变会话态**：Mod 缓存代次、任务表、导入会话、公告…）；
* **Clock** —— 时间（单调钟、性能计数、时间戳文本）。

⚠️ 本文件不 import `adapters/`、不 import `..api`、也不 import 任何门面（红线测试钉住）。
用例层要"动手"时**不在这里加动作端口**：由接口层把这些动作作为参数传进来
（例如 `mods_snapshot(ports, scan=core.scan_library)`）—— 顺序与判断留在用例层，
"怎么动手"留在接口层，端口只描述"会话需要外部提供什么"。
"""
from __future__ import annotations

from typing import Any, Protocol

#: `State.get/set/pop` 的键名（= api 实例上的 `_<key>` 属性）。
#:
#: 只登记**会话状态**；线程/锁这类并发原语（`_mods_lock` / `_ui_ready` …）不进端口，
#: 由接口层自己持有。新增键时在这里补一行说明，免得"某个 key 没人知道是什么"。
STATE_KEYS: dict[str, str] = {
    # ── Mod 列表缓存（见 `usecases/session/state.py` 的代次规则）──
    "mods_cache": "Mod 列表缓存本体（None = 已失效，下次重扫）",
    "mods_gen": "缓存代次：失效时 +1，正在扫的那份据此判断是否过期",
    "installed_rows": "商城「已安装」用的库中 Mod 名单（None = 已失效，下次重扫）",
    # ── 后台任务表（见 `usecases/session/tasks.py`）──
    "dep_task": "组件/依赖更新任务的进度快照",
    "dep_pending": "依赖更新待跑队列",
    "store_task": "商城索引任务的进度快照",
    "mod_dl": "按 url 索引的 Mod 下载任务表",
    "mod_dl_pending": "待下载的 Mod 队列",
    # ── 导入会话（见 `usecases/session/imports.py`）──
    "import_sessions": "分段导入会话表（session_id → 临时文件/来源信息）",
    # ── 首屏与预热（见 `usecases/session/state.py`）──
    "announcements": "未读公告（预热线程填，首屏读）",
    "warm_done": "后台预热是否收尾（决定首屏 `warming` 标志）",
    "update_check_wanted": "首屏只「举手」、等预热收尾再联网检查更新",
    "update_checking": "更新检查线程是否在跑（同一时刻只留一个）",
}


class Observe(Protocol):
    """事件推送与日志：界面文案与诊断留痕的**唯一出口**。"""

    def log(self, message: str, *, level: str = "INFO") -> None:
        """写一行运行日志（用户在「日志」页能看到）。

        `level` 只影响行首那个级别标记。以前调用方在正文里手写 "WARN ..."，
        行首却还是 `[INFO ]`（2026-12-13 用户当场问「为啥还是 info 级」）——
        真要标级别就传进来，别再往正文里塞。
        """
        ...

    def event(self, message: str, *, category: str = "ui") -> None:
        """记一条界面事件（判断"前端到底调没调这个接口"时看它）。"""
        ...


class State(Protocol):
    """界面状态存储：api 实例上的可变会话态（键见 :data:`STATE_KEYS`）。

    ⚠️ 这里是**存取**，不是**判断**。"什么时候失效、失效后怎么算"在
    `usecases/session/*.py`；适配器只做 `getattr/setattr/dict.pop`。
    """

    def get(self, key: str, default: Any = None) -> Any: ...

    def set(self, key: str, value: Any) -> None: ...

    def pop(self, key: str, default: Any = None) -> Any:
        """取出并**移除**一个会话态（导入会话收尾用它，语义是"这份会话没了"）。"""
        ...


class Clock(Protocol):
    """时间：单调钟 / 性能计数 / 时间戳文本。"""

    def monotonic(self) -> float: ...

    def perf_counter(self) -> float: ...

    def stamp(self, fmt: str = "%Y-%m-%d %H:%M:%S") -> str: ...


class Ports(Protocol):
    """组合根注入给会话用例的一整组端口（只声明形状；载体由接口层提供，不反向依赖本层）。"""

    observe: Observe
    state: State
    clock: Clock
