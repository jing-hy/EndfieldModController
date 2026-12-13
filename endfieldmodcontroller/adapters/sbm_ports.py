# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇的端口实现：把 `usecases/sbm/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要装、先等谁、失败了怎么记，一律在 `usecases/sbm/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `secondary_motion.py` 的写法一一对应；
* **转发用模块属性**（`_layout.game_dir`），不用 `from ..sbm.layout import game_dir` ——
  测试按 `sbm.layout.game_dir` 打桩时才能生效；
* **线程与睡眠在这里**（`start_background` / `sleep`）：用例层只写顺序，不起线程。
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

from .. import injecttrace
from ..sbm import archives as _archives
from ..sbm import files as _files
from ..sbm import inject as _inject
from ..sbm import layout as _layout
from ..sbm import originals as _originals
from ..sbm import payload as _payload
from ..sbm import procs as _procs
from ..sbm import state as _state


class SbmPorts:
    """八个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "layout", "payload", "state", "inject", "archives",
                 "processes", "originals", "observe")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.layout = LayoutAdapter()
        self.payload = PayloadAdapter()
        self.state = StateAdapter()
        self.inject = InjectAdapter()
        self.archives = ArchivesAdapter()
        self.processes = ProcessesAdapter()
        self.originals = OriginalsAdapter()
        self.observe = ObserveAdapter()


def build_ports() -> SbmPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return SbmPorts()


class FilesAdapter:
    """磁盘原语。"""

    def is_file(self, path: Any) -> bool:
        return _files.is_file(path)

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(path)

    def read_bytes(self, path: Any) -> bytes:
        return _files.read_bytes(path)

    def read_text(self, path: Any, *, encoding: str = "utf-8",
                  errors: str = "strict") -> str:
        return _files.read_text(path, encoding=encoding, errors=errors)

    def read_json(self, path: Any) -> dict[str, Any]:
        return _files.read_json(path)

    def write_json(self, path: Any, payload: Any) -> None:
        return _files.write_json(path, payload)

    def write_text_atomic(self, path: Any, text: str) -> None:
        return _files.write_text_atomic(path, text)

    def write_bytes_atomic(self, path: Any, data: bytes) -> None:
        return _files.write_bytes_atomic(path, data)

    def mkdir(self, path: Any) -> None:
        return _files.mkdir(path)

    def copy(self, src: Any, dst: Any) -> None:
        return _files.copy(src, dst)

    def replace(self, src: Any, dst: Any) -> None:
        return _files.replace(src, dst)

    def copytree(self, src: Any, dst: Any, *, dirs_exist_ok: bool = False) -> None:
        return _files.copytree(src, dst, dirs_exist_ok=dirs_exist_ok)

    def move(self, src: Any, dst: Any) -> None:
        return _files.move(src, dst)

    def temporary(self, prefix: str) -> Any:
        return _files.temporary(prefix)

    def unlink(self, path: Any) -> None:
        return _files.unlink(path)

    def stat_size(self, path: Any) -> int:
        return _files.stat_size(path)

    def list_dir(self, path: Any) -> list[Any]:
        return _files.list_dir(path)

    def glob(self, directory: Any, pattern: str) -> list[Any]:
        return _files.glob(directory, pattern)

    def unique_sibling(self, path: Any) -> Any:
        return _files.unique_sibling(path)

    def is_proxy(self, path: Any) -> bool:
        return _files.is_proxy(path)


class LayoutAdapter:
    """东西在哪。"""

    def game_dir(self, config: Any) -> Any:
        return _layout.game_dir(config)

    def tool_dir(self, config: Any) -> Any:
        return _layout.tool_dir(config)

    def manager_exe(self, config: Any) -> Any:
        return _layout.manager_exe(config)

    def manager_settings_path(self, tool: Any) -> Any:
        return _layout.manager_settings_path(tool)

    def data_dir(self, game: Any) -> Any:
        return _layout.data_dir(game)

    def plugin_target(self, game: Any) -> Any:
        return _layout.plugin_target(game)

    def plugin_dir(self, game: Any) -> Any:
        return _layout.plugin_dir(game)

    def runtime_status_path(self, game: Any) -> Any:
        return _layout.runtime_status_path(game)

    def plugin_log_path(self, game: Any) -> Any:
        return _layout.plugin_log_path(game)

    def state_path(self, config: Any) -> Any:
        return _layout.state_path(config)

    def version_file(self, tool: Any) -> Any:
        return _layout.version_file(tool)

    def loader_owner(self, game: Any) -> str:
        return _layout.loader_owner(game)


class PayloadAdapter:
    """载荷源。"""

    def assets_root_of(self, data_root: Any) -> Any:
        return _payload.assets_root_of(data_root)

    def candidates(self, assets: Any, tool_dir: Any) -> list[Any]:
        return _payload.candidates(assets, tool_dir)

    def pick_first(self, candidates: list[Any], *relative: str) -> Any:
        return _payload.pick_first(candidates, *relative)

    def same_content(self, left: Any, right: Any) -> bool:
        return _payload.same_content(left, right)


class StateAdapter:
    """状态与 version.txt。"""

    def plugin_runtime(self, game: Any) -> dict[str, Any]:
        return _state.plugin_runtime(game)

    def log_tail(self, game: Any, lines: int = 6) -> list[str]:
        return _state.log_tail(game, lines)

    def read_version(self, root: Any) -> str:
        return _state.read_version(root)

    def pack_version(self, tool_dir: Any) -> str:
        return _state.pack_version(tool_dir)

    def version_from_name(self, name: str) -> str:
        return _state.version_from_name(name)

    def read_json(self, path: Any) -> dict[str, Any]:
        return _state.read_json(path)

    def write_json(self, path: Any, payload: Any) -> None:
        return _state.write_json(path, payload)

    def write_version(self, tool: Any, version: str) -> None:
        return _state.write_version(tool, version)


class InjectAdapter:
    """进程与注入原语。"""

    def find_process_id(self, process_name: str) -> int:
        return _inject.find_process_id(process_name)

    def process_alive(self, pid: int) -> bool:
        return _inject.process_alive(pid)

    def loaded_modules(self, pid: int) -> list[str]:
        return _inject.loaded_modules(pid)

    def modules_readable(self, pid: int) -> bool:
        return bool(_inject.modules_status(pid)[1])

    def inject_dll(self, pid: int, dll_path: Any) -> None:
        return _inject.inject_dll(pid, dll_path)

    def wait_for_process(self, process_name: str, timeout: float,
                         interval: float = 0.5) -> int:
        return _inject.wait_for_process(process_name, timeout, interval)

    def wait_for_module(self, pid: int, module_name: str, timeout: float,
                        interval: float = 0.5) -> bool:
        return _inject.wait_for_module(pid, module_name, timeout, interval)

    def il2cpp_ready(self, pid: int) -> bool:
        return _inject.il2cpp_ready(pid)

    def wait_for_il2cpp(self, pid: int, timeout: float,
                        interval: float = 0.5) -> bool:
        return _inject.wait_for_il2cpp(pid, timeout, interval)

    def is_module_loaded(self, pid: int, module_name: str) -> bool:
        return _inject.is_module_loaded(pid, module_name)


class ArchivesAdapter:
    """压缩包。"""

    def extract(self, archive: Any, dest: Any) -> None:
        return _archives.extract(archive, dest)

    def descend_to_manager(self, root: Any, depth: int = 3) -> Any:
        return _archives.descend_to_manager(root, depth)


class ProcessesAdapter:
    """进程：拉起管理器 + 后台线程与睡眠。"""

    def spawn_detached(self, exe: Any) -> None:
        return _procs.spawn_detached(exe)

    def start_background(self, worker: Callable[[], None]) -> None:
        thread = threading.Thread(target=worker, name="sbm-injection", daemon=True)
        thread.start()

    def sleep(self, seconds: float) -> None:
        time.sleep(max(0.0, float(seconds)))


class OriginalsAdapter:
    """系统模块原版取回。"""

    def download_official(self, config: Any, name: str,
                          log: Callable[[str], None] = None) -> dict[str, Any]:
        return _originals.download_official(config, name, log)


class ObserveAdapter:
    """留痕：注入时间线（**失败绝不反噬**：注入链是"绝不拦启动"的）。"""

    def record_timeline(self, config: Any, phase: str, note: str = "") -> None:
        try:
            injecttrace.record(config, phase=phase, note=note)
        except Exception:  # noqa: BLE001 —— 留痕失败不该影响注入结论
            pass


# ── 门面用的组合根：把两个「打桩点」钉进端口 ────────────────────────────────
#
# 为什么需要它：`secondary_motion` 的两个既有打桩点（`_assets_root` / `_download_official`）
# 是测试按名替换的对象（`tests/reshade-dlss/test_sbm_plugin_sync.py`、
# `tests/diagnostics/test_diagnostics_capture.py`）。门面只把这两个可调用对象传进来，
# 这里负责拼出完整的一组端口 —— 门面因此能保持「只 re-export + 注入」的薄形态，
# 也不用为了打桩点再在包顶层散一个组合根文件。
class _DataRootLike:
    """把 `data_root` 包成 `_assets_root` 认识的小对象（`getattr(config, "base_dir")`）。"""

    __slots__ = ("base_dir",)

    def __init__(self, base_dir: Any) -> None:
        self.base_dir = base_dir


class _PayloadOnFacade:
    """载荷端口：assets 根经门面的打桩点，其余转调接口层。"""

    def __init__(self, assets_root: Callable[[Any], Any]) -> None:
        self._assets_root_hook = assets_root

    def assets_root_of(self, data_root: Any) -> Any:
        return self._assets_root_hook(_DataRootLike(data_root))

    def candidates(self, assets: Any, tool_dir: Any) -> list[Any]:
        return _payload.candidates(assets, tool_dir)

    def pick_first(self, candidates: list[Any], *relative: str) -> Any:
        return _payload.pick_first(candidates, *relative)

    def same_content(self, left: Any, right: Any) -> bool:
        return _payload.same_content(left, right)


class _OriginalsOnFacade:
    """原版取回端口：经门面的 `_download_official` 打桩点。"""

    def __init__(self, download_official: Callable[..., dict[str, Any]]) -> None:
        self._download_hook = download_official

    def download_official(self, config: Any, name: str,
                          log: Callable[[str], None] = None) -> dict[str, Any]:
        return self._download_hook(config, name, log)


def build_ports_with_hooks(*, assets_root: Callable[[Any], Any],
                           download_official: Callable[..., dict[str, Any]]) -> SbmPorts:
    """门面专用组合根：普通端口照旧，载荷与原版取回换成「经门面打桩点」。"""
    ports = build_ports()
    ports.payload = _PayloadOnFacade(assets_root)
    ports.originals = _OriginalsOnFacade(download_official)
    return ports


__all__ = ["SbmPorts", "build_ports", "build_ports_with_hooks"]
