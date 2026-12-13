# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/sbm/inject.py   （先等什么、再注入什么、失败了怎么记）
            ↓ 只依赖
    usecases/sbm/ports.py    （本文件：Protocol）
            ↑ 实现
    adapters/sbm_ports.py    （薄转发到 sbm/*，零判断；注入与等待在这里起线程/睡眠）

⚠️ 本文件不 import `adapters/`、也不 import `sbm/*` 的实现：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

from ...messages import msg

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]


class Files(Protocol):
    """磁盘：读、写、建目录、枚举、备份名、proxy 判据、容错读外部 JSON。"""

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def read_bytes(self, path: Any) -> bytes: ...

    def read_text(self, path: Any, *, encoding: str = "utf-8",
                  errors: str = "strict") -> str: ...

    def read_json(self, path: Any) -> dict[str, Any]: ...

    def write_json(self, path: Any, payload: Any) -> None: ...

    def write_text_atomic(self, path: Any, text: str) -> None: ...

    def write_bytes_atomic(self, path: Any, data: bytes) -> None: ...

    def mkdir(self, path: Any) -> None: ...

    def copy(self, src: Any, dst: Any) -> None: ...

    def replace(self, src: Any, dst: Any) -> None: ...

    def copytree(self, src: Any, dst: Any, *, dirs_exist_ok: bool = False) -> None: ...

    def move(self, src: Any, dst: Any) -> None: ...

    def temporary(self, prefix: str) -> Any: ...

    def unlink(self, path: Any) -> None: ...

    def stat_size(self, path: Any) -> int: ...

    def list_dir(self, path: Any) -> list[Any]: ...

    def glob(self, directory: Any, pattern: str) -> list[Any]: ...

    def unique_sibling(self, path: Any) -> Any: ...

    def is_proxy(self, path: Any) -> bool: ...


class Layout(Protocol):
    """东西在哪：游戏目录 / 工具目录 / 管理器 settings / 插件落点与数据根。"""

    def game_dir(self, config: Any) -> Any: ...

    def tool_dir(self, config: Any) -> Any: ...

    def manager_exe(self, config: Any) -> Any: ...

    def manager_settings_path(self, tool: Any) -> Any: ...

    def data_dir(self, game: Any) -> Any: ...

    def plugin_target(self, game: Any) -> Any: ...

    def plugin_dir(self, game: Any) -> Any: ...

    def runtime_status_path(self, game: Any) -> Any: ...

    def plugin_log_path(self, game: Any) -> Any: ...

    def state_path(self, config: Any) -> Any: ...

    def version_file(self, tool: Any) -> Any: ...

    def loader_owner(self, game: Any) -> str: ...


class Payload(Protocol):
    """载荷源：随包 assets 优先、工具目录其次；逐文件挑第一个存在的。"""

    def assets_root_of(self, data_root: Any) -> Any: ...

    def candidates(self, assets: Any, tool_dir: Any) -> list[Any]: ...

    def pick_first(self, candidates: list[Any], *relative: str) -> Any: ...

    def same_content(self, left: Any, right: Any) -> bool: ...


class State(Protocol):
    """外部程序写的状态与我们的 version.txt（读取一律容错）。"""

    def plugin_runtime(self, game: Any) -> dict[str, Any]: ...

    def log_tail(self, game: Any, lines: int = 6) -> list[str]: ...

    def read_version(self, root: Any) -> str: ...

    def pack_version(self, tool_dir: Any) -> str: ...

    def version_from_name(self, name: str) -> str: ...

    def read_json(self, path: Any) -> dict[str, Any]: ...

    def write_json(self, path: Any, payload: Any) -> None: ...

    def write_version(self, tool: Any, version: str) -> None: ...


class Inject(Protocol):
    """进程与注入原语（这里起线程/睡眠；用例层只做顺序与判断）。"""

    def find_process_id(self, process_name: str) -> int: ...

    def process_alive(self, pid: int) -> bool: ...

    def loaded_modules(self, pid: int) -> list[str]: ...

    def modules_readable(self, pid: int) -> bool:
        """这一次模块枚举**到底读到了没有**（反作弊会让它一直读不到，别当成"模块不存在"）。"""
        ...

    def inject_dll(self, pid: int, dll_path: Any) -> None: ...

    def wait_for_process(self, process_name: str, timeout: float,
                         interval: float = 0.5) -> int: ...

    def wait_for_module(self, pid: int, module_name: str, timeout: float,
                        interval: float = 0.5) -> bool: ...

    def il2cpp_ready(self, pid: int) -> bool:
        """IL2CPP 现在能不能注入（读得到模块看 GameAssembly.dll，读不到看游戏窗口）。"""
        ...

    def wait_for_il2cpp(self, pid: int, timeout: float,
                        interval: float = 0.5) -> bool: ...

    def is_module_loaded(self, pid: int, module_name: str) -> bool: ...


class Archives(Protocol):
    """压缩包：解包 + 下钻到含管理器 exe 的那一层。"""

    def extract(self, archive: Any, dest: Any) -> None: ...

    def descend_to_manager(self, root: Any, depth: int = 3) -> Any: ...


class Processes(Protocol):
    """进程：拉起乳摇自己的管理器（分离方式）+ 后台线程与睡眠（**注入等待在这里，不在用例层**）。"""

    def spawn_detached(self, exe: Any) -> None: ...

    def start_background(self, worker: Callable[[], None]) -> None: ...

    def sleep(self, seconds: float) -> None: ...


class Originals(Protocol):
    """系统模块原版取回（本地不留官方副本，按官方 CDN 取回）。"""

    def download_official(self, config: Any, name: str,
                          log: Logger = None) -> dict[str, Any]: ...


class Observe(Protocol):
    """留痕：记注入时间线、读/写注入结果。"""

    def record_timeline(self, config: Any, phase: str, note: str = "") -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    layout: Layout
    payload: Payload
    state: State
    inject: Inject
    archives: Archives
    processes: Processes
    originals: Originals
    observe: Observe


def build_ports() -> Any:
    """组合根（仅在测试里被 `fakes` 替换；生产实现见 `adapters/sbm_ports.build_ports`）。"""
    raise NotImplementedError(msg("sbm.ports_composition_root"))


__all__ = [
    "Archives", "Files", "Inject", "Layout", "Observe", "Originals", "Payload", "Ports",
    "Processes", "State", "build_ports",
]
