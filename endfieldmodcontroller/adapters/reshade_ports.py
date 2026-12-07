# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade 部署与探测的端口实现：把 `usecases/reshade/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：

* **零判断**：这里只做转发与形状适配。能不能用、装哪个、按什么顺序、失败怎么算，
  一律在 `usecases/reshade/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `reshade_integration.py` 一一对应；
* **转发用模块属性**（`_files.read_text`），不用 `from reshade.files import read_text` ——
  测试按 `reshade.files.read_text` 打桩时才能生效。

`LayoutAdapter` 的 `built_addon_path` 允许由组合根**换掉**：门面是唯一解析"随包 addon
在哪"的地方，测试按 `reshade_integration.built_addon_path` 打桩时，注入的必须也是那一份
—— 否则打桩不生效，测试会以为面板装好了。
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Callable

from .. import core, diagnostics, edition
from ..reshade import files as _files
from ..reshade import layout as _layout


class ReShadePorts:
    """四个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "layout", "environment", "observe")

    def __init__(self, *, built_addon_path: Callable[[], Any] | None = None) -> None:
        self.files = FilesAdapter()
        self.layout = LayoutAdapter(built_addon_path=built_addon_path)
        self.environment = EnvironmentAdapter()
        self.observe = ObserveAdapter()


def build_ports(*, built_addon_path: Callable[[], Any] | None = None) -> ReShadePorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return ReShadePorts(built_addon_path=built_addon_path)


class FilesAdapter:
    """文件与清单。"""

    def is_file(self, path: Any) -> bool:
        return _files.is_file(path)

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(path)

    def exists(self, path: Any) -> bool:
        return _files.exists(path)

    def read_text(self, path: Any, *, encoding: str = "utf-8", errors: str = "strict") -> str:
        return _files.read_text(path, encoding=encoding, errors=errors)

    def read_bytes(self, path: Any) -> bytes:
        return _files.read_bytes(path)

    def read_head(self, path: Any, limit: int) -> bytes:
        return _files.read_head(path, limit)

    def read_tail(self, path: Any, limit: int) -> bytes:
        return _files.read_tail(path, limit)

    def write_text(self, path: Any, text: str, *, encoding: str = "utf-8",
                   newline: str | None = None) -> None:
        return _files.write_text(path, text, encoding=encoding, newline=newline)

    def copy(self, src: Any, dst: Any) -> None:
        return _files.copy(src, dst)

    def rename(self, src: Any, dst: Any) -> None:
        return _files.rename(src, dst)

    def unlink(self, path: Any) -> None:
        return _files.unlink(path)

    def mkdir(self, path: Any) -> None:
        return _files.mkdir(path)

    def list_dir(self, path: Any) -> list[Path]:
        return _files.list_dir(path)

    def glob(self, directory: Any, pattern: str) -> list[Path]:
        return _files.glob(directory, pattern)

    def stat_size(self, path: Any) -> int:
        return _files.stat_size(path)

    def sha256(self, path: Any) -> str:
        return _files.sha256(path)

    def unique_sibling(self, path: Any) -> Path:
        return _files.unique_sibling(path)

    def read_json(self, path: Any) -> dict[str, Any]:
        return _files.read_json(path)

    def write_json(self, path: Any, payload: dict[str, Any]) -> None:
        return _files.write_json(path, payload)

    def resolve(self, path: Any) -> Path:
        return _files.resolve(path)


class LayoutAdapter:
    """我们的包与第三方布局。"""

    def __init__(self, *, built_addon_path: Callable[[], Any] | None = None) -> None:
        self._built_addon_path = built_addon_path

    def built_addon_path(self) -> Path | None:
        if self._built_addon_path is not None:
            return self._built_addon_path()
        return _layout.built_addon_path()

    def xxmi_config_path(self, launcher: Path) -> Path | None:
        return _layout.xxmi_config_path(launcher)

    def xxmi_log_candidates(self, launcher: Path, config_path: Path | None) -> list[Path]:
        return _layout.xxmi_log_candidates(launcher, config_path)

    def find_endfield_dir_below(self, root: Path, *, max_depth: int,
                                budget: int) -> Path | None:
        return _layout.find_endfield_dir_below(root, max_depth=max_depth, budget=budget)

    def global_reshade_apps_path(self) -> Path:
        return _layout.global_reshade_apps_path()


class EnvironmentAdapter:
    """这台机器与这个版本形态的既成事实。"""

    def is_lite(self) -> bool:
        return edition.is_lite()

    def hotkey_lock_enabled(self) -> bool:
        return bool(core.HOTKEY_LOCK_ENABLED)

    def system_module_path(self, name: str) -> Path | None:
        return _layout.system_module_path(name)

    def system_font_dir(self) -> Path:
        return _layout.system_font_dir()

    def font_names(self) -> tuple[str, ...]:
        return _layout.FONT_NAMES

    def local_low_dirs(self) -> list[Path]:
        return _layout.endfield_local_low_dirs()

    def auto_detect_game_dir(self) -> str | None:
        return _layout.auto_detect_game_dir()

    def now_stamp(self) -> str:
        return time.strftime("%Y-%m-%d %H:%M:%S")

    def norm_case(self, value: str) -> str:
        return os.path.normcase(value)


class ObserveAdapter:
    """留痕：探测到的游戏目录与配置不一致这类事只记不看。"""

    def warn(self, config: Any, message: str, **fields: Any) -> None:
        diagnostics.log_event(config, message, **fields)
