# SPDX-License-Identifier: AGPL-3.0-only
"""外壳与入口的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/app/startup.py     （启动先做什么、什么时候分流、什么时候建窗）
            ↓ 只依赖
    usecases/app/ports.py       （本文件：Protocol）
            ↑ 实现
    adapters/app_ports.py       （薄转发到 shell/* 与门面，零判断）

⚠️ 本文件不 import `adapters/`、不 import `shell/*` 的实现：只描述形状。
⚠️ 覆盖层那组（`Overlay`）是**临时缝**：覆盖层域的分层由另一路并行做，本卡只把
   `app.py` 里那几段原样搬进 `usecases/app/overlay_wiring.py`，仍调用现有 `overlay_host`
   的符号；主控合卡后统一接线（届时这一组端口整体换成覆盖层域自己的端口）。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol


class Paths(Protocol):
    """在哪：只读资源根、要加载的页面、数据根、锁文件位置。"""

    def resource_root(self) -> Any: ...

    def index_html(self) -> Any: ...

    def instance_root(self) -> Any: ...

    def lock_path(self) -> Any: ...


class Instance(Protocol):
    """单实例锁的原语：锁读写、进程指纹、PID 存活、窗口枚举、结束残骸。"""

    def exists(self, lock: Any) -> bool: ...

    def read_lock(self, lock: Any) -> dict[str, Any]: ...

    def write_lock(self, lock: Any) -> bool: ...

    def unlink(self, lock: Any) -> None: ...

    def lock_age_seconds(self, lock: Any) -> float | None: ...

    def pid_alive(self, pid: int) -> bool: ...

    def process_fingerprint(self, pid: int) -> str: ...

    def our_windows(self) -> list[int]: ...

    def focus_window(self) -> bool: ...

    def taskkill(self, pid: int) -> None: ...

    def current_pid(self) -> int: ...


class Temp(Protocol):
    """PyInstaller onefile 的临时残留：环境变量与 `_MEI*` 目录。"""

    def drop_leaked_env(self) -> list[str]: ...

    def cleanup_stale_mei_dirs(self) -> list[str]: ...


class Webview(Protocol):
    """窗口与 GUI 循环（pywebview 只出现在实现侧）。"""

    def available(self) -> bool: ...

    def background_color(self, theme: Any) -> str: ...

    def create_main_window(self, title: str, url: str, js_api: Any,
                           background_color: str) -> Any: ...

    def create_overlay_window(self, title: str, url: str, js_api: Any) -> Any: ...

    def attach_closing(self, window: Any, handler: Callable[[], bool]) -> None: ...

    def start(self, on_ready: Callable[[], Any] | None = None) -> None: ...


class Desktop(Protocol):
    """桌面启动：数据根搬迁与桌面旧 exe 回收。"""

    def relocate_if_needed(self) -> dict[str, Any] | None: ...

    def schedule_source_cleanup(self) -> None: ...


class Trace(Protocol):
    """启动时间线打点。"""

    def mark(self, name: str) -> Any: ...


class Logs(Protocol):
    """运行日志：写一行、启动清理旧日志、接管残骸的说明。"""

    def append(self, config: Any, message: str) -> None: ...

    def auto_clear(self, config: Any) -> dict[str, Any]: ...

    def reclaim_notice(self, pid: int, age: float) -> None: ...


class Config(Protocol):
    """读配置（判断"要不要防多开"这一步只要一个 single_instance 字段）。"""

    def load(self) -> Any: ...


class Environment(Protocol):
    """当前版本形态：Lite 的窗口标题要加后缀。"""

    def is_lite(self) -> bool: ...


class Runtime(Protocol):
    """进程/线程原语：时钟、停止旗标、线程、退出钩子、硬退出、标准输出。"""

    def monotonic(self) -> float: ...

    def now(self) -> float: ...

    def new_event(self) -> Any: ...

    def start_thread(self, name: str, target: Callable[[], None]) -> None: ...

    def at_exit(self, hook: Callable[[], None]) -> None: ...

    def hard_exit(self, code: int) -> None: ...

    def command_line(self) -> list[str]: ...

    def stdout_utf8(self) -> None: ...

    def print_line(self, text: str) -> None: ...


class Application(Protocol):
    """界面接口的载体（命令行模式与窗口加载的是同一个对象）。"""

    def create_api(self) -> Any: ...


class Automation(Protocol):
    """本机无障碍 / 自动化通道（Web 服务）。"""

    def start(self, config: Any, *, log: Callable[[str], None],
              port: int = 0) -> dict[str, Any]: ...

    def stop(self) -> None: ...


class Overlay(Protocol):
    """临时缝：直接转发现有 `overlay_host` / `overlay_api` 的符号（等覆盖层域分层后替换）。"""

    def html_path(self) -> Any: ...

    def html_ready(self) -> bool: ...

    def default_hotkey(self) -> str: ...

    def panel_alpha(self) -> float: ...

    def panel_alpha_light(self) -> float: ...

    def create_api(self, api: Any, *, hotkey: str, scale: float) -> Any: ...

    def create_host(self, window: Any, *, hotkey: str, alpha: float, scale: float,
                    log: Callable[[str], None],
                    on_moved: Callable[[int, int], None]) -> Any: ...

    def ready(self, running_since: float, now: float) -> bool: ...

    def injected_in_process(self, pid: int) -> bool: ...

    def evaluate_gate(self, *, running: bool, running_since: float, now: float,
                      launch_intent_at: float, xxmi_seen: bool,
                      injected: bool) -> dict[str, Any]: ...


class Launch(Protocol):
    """一键启动域的旁观事实：XXMI 在不在、游戏退出后清掉采样证据。"""

    def xxmi_process_running(self, config: Any) -> bool: ...

    def forget_watch_evidence(self) -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    paths: Paths
    instance: Instance
    temp: Temp
    webview: Webview
    desktop: Desktop
    trace: Trace
    logs: Logs
    config: Config
    environment: Environment
    runtime: Runtime
    application: Application
    automation: Automation
    overlay: Overlay
    launch: Launch
