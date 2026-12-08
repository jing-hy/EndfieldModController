# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录净化的端口实现：把 `usecases/gameclean/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：

* **零判断**：这里只做转发与形状适配。什么算第三方、先备份还是先移走、什么时候跳过，
  一律在 `usecases/gameclean/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `game_clean.py` 一一对应；
* **转发用模块属性**（`reshade_integration.detect_game_dir` / `game_original.read_manifest`），
  不用 `from ... import detect_game_dir` —— 测试按模块属性打桩时才能生效
  （`test_game_clean_auto` / `test_game_clean_user_config` 就是打在那里）。

`game_running` 允许由组合根**换掉**：门面保留着拆包前的 `_game_running()` 打桩点，
注入的必须也是那一份 —— 否则测试打了桩、净化却去问真进程，用例会假绿。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

from .. import diagnostics, edition
from .. import game_original, reshade_integration
from ..gameclean import files as _files


class GameCleanPorts:
    """五个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "layout", "baseline", "processes", "environment")

    def __init__(self, *, game_running: Callable[[], bool] | None = None) -> None:
        self.files = FilesAdapter()
        self.layout = LayoutAdapter()
        self.baseline = BaselineAdapter()
        self.processes = ProcessesAdapter(game_running=game_running)
        self.environment = EnvironmentAdapter()


def build_ports(*, game_running: Callable[[], bool] | None = None) -> GameCleanPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return GameCleanPorts(game_running=game_running)


class FilesAdapter:
    """文件与清单。"""

    def sha256(self, path: Any) -> str:
        return _files.sha256(path)

    def is_file(self, path: Any) -> bool:
        return _files.is_file(path)

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(path)

    def exists(self, path: Any) -> bool:
        return _files.exists(path)

    def stat_size(self, path: Any) -> int:
        return _files.stat_size(path)

    def dir_size(self, path: Any) -> int:
        return _files.dir_size(path)

    def list_dir(self, path: Any) -> list[Path]:
        return _files.list_dir(path)

    def glob(self, directory: Any, pattern: str) -> list[Path]:
        return _files.glob(directory, pattern)

    def has_entries(self, path: Any) -> bool:
        return _files.has_entries(path)

    def copy_tree(self, src: Any, dest: Any) -> None:
        return _files.copy_tree(src, dest)

    def remove_tree(self, path: Any) -> None:
        return _files.remove_tree(path)

    def unlink(self, path: Any) -> None:
        return _files.unlink(path)

    def mkdir(self, path: Any) -> None:
        return _files.mkdir(path)

    def resolve(self, path: Any) -> Path:
        return _files.resolve(path)

    def unique_sibling(self, path: Any) -> Path:
        return _files.unique_sibling(path)

    def read_text(self, path: Any, *, encoding: str = "utf-8") -> str:
        return _files.read_text(path, encoding=encoding)

    def read_json(self, path: Any) -> dict[str, Any]:
        return _files.read_json(path)

    def write_json(self, path: Any, payload: dict[str, Any]) -> None:
        return _files.write_json(path, payload)

    def write_text(self, path: Any, text: str, *, encoding: str = "utf-8",
                   newline: str | None = None) -> None:
        return _files.write_text(path, text, encoding=encoding, newline=newline)


class LayoutAdapter:
    """游戏目录在哪、注入物长什么样（这套判定归 ReShade 卡，这里只取结论）。"""

    def game_dir(self, config: Any, *, prefer_actual: bool = False) -> Path | None:
        return reshade_integration.detect_game_dir(config, prefer_actual=prefer_actual)

    def scan_roots(self, game_dir: Path) -> list[Path]:
        return reshade_integration.injection_scan_roots(game_dir)

    def loader_proxy_modules(self) -> tuple[str, ...]:
        return tuple(reshade_integration.LOADER_PROXY_MODULES)

    def injector_data_names(self) -> tuple[str, ...]:
        return tuple(getattr(reshade_integration, "INJECTOR_DATA_NAMES", ()))

    def injection_artifacts(self) -> tuple[str, ...]:
        return tuple(getattr(reshade_integration, "GAME_INJECTION_ARTIFACTS", ()))

    def plugin_dir_name(self) -> str:
        return str(reshade_integration.PLUGIN_DIR_NAME)

    def plugin_disabled_suffix(self) -> str:
        return str(reshade_integration.PLUGIN_DISABLED_SUFFIX)

    def proxy_origin(self, path: Any) -> str:
        return str(reshade_integration.is_third_party_proxy(path) or "")

    def looks_like_loader_proxy(self, path: Any) -> bool:
        checker = getattr(reshade_integration, "looks_like_loader_proxy", None)
        return bool(checker(path)) if callable(checker) else False

    def looks_like_reshade_dll(self, path: Any) -> bool:
        checker = getattr(reshade_integration, "_looks_like_reshade_dll", None)
        return bool(checker(path)) if callable(checker) else False

    def optiscaler_present(self, game_dir: Path) -> dict[str, Any]:
        return reshade_integration.optiscaler_present(game_dir)


class BaselineAdapter:
    """原版基线：随包官方候选快照、本地基线清单、按基线把模块补回。"""

    def candidate_snapshot_entry(self, relative: str) -> dict[str, Any] | None:
        return game_original.candidate_snapshot_entry(relative)

    def manifest(self, config: Any) -> dict[str, Any] | None:
        return game_original.read_manifest(config)

    def restore_module(self, config: Any, relative: str, *, log: Any = None) -> dict[str, Any]:
        return game_original.restore_module(config, relative, log=log)


class ProcessesAdapter:
    """进程侧的事实。`game_running` 可由组合根换成门面那一份（打桩点必须一致）。"""

    def __init__(self, *, game_running: Callable[[], bool] | None = None) -> None:
        self._game_running = game_running

    def game_running(self) -> bool:
        if self._game_running is not None:
            return bool(self._game_running())
        try:
            return bool(diagnostics._find_process_ids("Endfield.exe"))
        except Exception:  # noqa: BLE001 —— 查不到就当没在跑（与拆包前一致）
            return False


class EnvironmentAdapter:
    """这台机器与这个版本形态的既成事实。"""

    def now_stamp(self) -> str:
        return time.strftime("%Y%m%d-%H%M%S")

    def reshade_disabled(self, config: Any) -> bool:
        return edition.effective_reshade_disabled(config)
