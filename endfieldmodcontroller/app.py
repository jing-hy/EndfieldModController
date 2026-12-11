# SPDX-License-Identifier: AGPL-3.0-only
"""EndfieldModController desktop entry point —— 门面（**组合根 + 旧名兼容面**）。

分层（2026-12-12 v2 重构 · 卡 #38「外壳与入口」）：

* **顺序与判断** —— `usecases/app/`：`startup`（启动顺序唯一）、`shutdown`（退出顺序唯一）、
  `lock`（单实例的三条判据与接管）、`overlay_wiring`（待命/建窗/监督/就绪）、`trace`（打点）；
* **「怎么动手」** —— `shell/`：`paths` / `single_instance` / `temp` / `webview` /
  `desktop` / `runtime`，os / ctypes / subprocess / webview 只出现在那里；
* **端口与组合根** —— `usecases/app/ports.py`（Protocol）+ `adapters/app_ports.py`（薄转发），
  本文件调 `build_ports()` 注入。

⚠️ **为什么这里还保留这些旧名**：`tests/misc/test_single_instance.py`、
   `test_zombie_reclaim.py`、`tests/diagnostics/test_stale_temp_cleanup.py` 与
   `scripts/who_is_running.py` 直接 import 或**打桩**它们
   （`_instance_root / _our_windows / _pid_alive / _process_fingerprint / _taskkill_pid /
   _log_reclaim / _cleanup_stale_mei_dirs` …）。改名 = 运行时 AttributeError；
   而适配器若绕过门面直接调 `shell/`，打桩会**静默失效** —— 测试看着绿、事故照样复现。
   所以这层同名转发是**接线的一部分**，不是历史包袱（删之前先读 `adapters/app_ports.py`）。
"""
from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path

from .adapters.app_ports import build_ports as _build_ports
from .api import EndfieldModControllerApi  # noqa: F401 —— 对外符号（旧代码可能按 app.X 取用）
from .shell import paths as _shell_paths
from .shell import single_instance as _shell_si
from .shell import temp as _shell_temp
from .shell import webview as _shell_webview
from .usecases.app import lock as _lock
from .usecases.app import startup as _startup

# ── 常量与模块：**同一个对象**，不是副本（patch 与状态共享才不会失真）────────────
#: 只读资源目录（实现在 `shell/paths.py`）。
WEB_DIR = _shell_paths.WEB_DIR
#: 防多开的锁文件名（实现在 `shell/paths.py`）。
_LOCK_NAME = _shell_paths.LOCK_NAME
#: 本程序窗口的标题前缀（实现在 `shell/single_instance.py`）。
_TITLE_PREFIX = _shell_si._TITLE_PREFIX
#: `OpenProcess` 的最小权限（实现在 `shell/single_instance.py`）。
_PROCESS_QUERY_LIMITED_INFORMATION = _shell_si._PROCESS_QUERY_LIMITED_INFORMATION
#: 残骸锁的年龄阈值（判断在 `usecases/app/lock.py`）。
ZOMBIE_LOCK_AGE = _lock.ZOMBIE_LOCK_AGE
#: `_MEI*` 残留的年龄阈值（实现在 `shell/temp.py`）。
STALE_MEI_MIN_AGE_SECONDS = _shell_temp.STALE_MEI_MIN_AGE_SECONDS
#: pywebview 模块本体（没装时为 None）；判断"装没装"用 `shell.webview.available()`。
webview = _shell_webview.webview

# ── 接口层原语：别名即同一对象（名字沿用拆包前，测试与脚本按旧名取用）──────────────
#: 只读资源根（`web/` 等）。
_resource_root = _shell_paths.resource_root
#: 窗口要加载的页面（有 Vite 产物用它，否则回退原生页面）。
_index_html = _shell_paths.index_html
#: 本进程该用的**数据根**（防多开的锁就放它下面）。
_instance_root = _shell_paths.instance_root
#: 锁文件写了多久（约等于这个实例已经存活多久）。
_lock_age_seconds = _shell_si.lock_age_seconds
#: 结束一个**已确认是残骸**的实例进程（无窗口 + 锁很老）。失败静默。
_taskkill_pid = _shell_si.taskkill_pid
#: 进程指纹 = `<exe 全路径小写>|<创建时间>`；取不到返回空串。
_process_fingerprint = _shell_si.process_fingerprint
#: 这个 PID 是不是还活着。
_pid_alive = _shell_si.pid_alive
#: 屏幕上属于本程序的**可见窗口**（标题以 `EndfieldModController` 开头）。
_our_windows = _shell_si.our_windows
#: 把已经开着的那个窗口拉到最前面（双击图标 = 想看到它，而不是"没反应"）。
_focus_our_window = _shell_si.focus_our_window
#: 读锁内容（兼容老格式：纯 PID 文本）。
_read_lock = _shell_si.read_lock
#: 删掉 `%TEMP%` 下**上次没删掉**的 `_MEI*` 目录。
_cleanup_stale_mei_dirs = _shell_temp.cleanup_stale_mei_dirs


def _lock_path() -> Path:
    """防多开的锁文件：`<数据根>/runtime/.mc.lock`。

    数据根走**本模块的** `_instance_root()`（不是 `shell/paths.py` 自己那份）：
    `tests/misc/test_single_instance.py` 按 `app._instance_root` 打桩换数据根，
    锁必须跟着换地方。
    """
    return _shell_paths.lock_path(_instance_root())


# ── 编排入口：注入端口（顺序与判断在 `usecases/app/`）─────────────────────────


def main(argv: list[str] | None = None) -> int:
    """程序入口 —— 启动顺序在 `usecases/app/startup.py`，本文件只注入端口。"""
    return _startup.run(_build_ports(), argv)


def _already_running() -> bool:
    """判断是否已经有控制器在跑（三件套判据见 `usecases/app/lock.py`）。"""
    return _lock.already_running(_build_ports())


def _release_lock() -> None:
    """退出前把锁还回去（**内容还是自己的 PID 才删**，别误删别人接管后的锁）。"""
    return _lock.release(_build_ports())


def _warn_already_running() -> None:
    """已有实例在跑：先把那个窗口拉到前台，再写一行日志，然后安静退出。"""
    return _lock.warn_already_running(_build_ports())


def _log_reclaim(pid: int, age: float) -> None:
    """接管残骸后写一行说明（`_already_running` 判成残骸时调它）。"""
    return _lock.reclaim_notice(_build_ports(), pid, age)


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "EndfieldModControllerApi", "STALE_MEI_MIN_AGE_SECONDS", "WEB_DIR", "ZOMBIE_LOCK_AGE",
    "_LOCK_NAME", "_PROCESS_QUERY_LIMITED_INFORMATION", "_TITLE_PREFIX", "_already_running",
    "_cleanup_stale_mei_dirs", "_focus_our_window", "_index_html", "_instance_root",
    "_lock_age_seconds", "_lock_path", "_log_reclaim", "_our_windows", "_pid_alive",
    "_process_fingerprint", "_read_lock", "_release_lock", "_resource_root", "_taskkill_pid",
    "_warn_already_running", "main", "webview",
]
