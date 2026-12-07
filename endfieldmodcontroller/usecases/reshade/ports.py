# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade 部署与探测的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/reshade/deploy.py    （装什么、按什么顺序、失败怎么算）
            ↓ 只依赖
    usecases/reshade/ports.py     （本文件：Protocol）
            ↑ 实现
    adapters/reshade_ports.py     （薄转发到 reshade/*，零判断）

四个端口 = 四种"我们自己做不到、只能问外部"的事实：

* `Files`   —— 磁盘上有什么、能不能写进去（含四份清单的读写语义）；
* `Layout`  —— 我们的包与第三方（XXMI / ReShade 全局目录）把东西放在哪；
* `Environment` —— 这台机器与这个版本形态的既成事实（Lite、System32、字体、时钟）；
* `Observe` —— 需要留痕的事（探测到的游戏目录与配置不一致等）。

⚠️ 本文件不 import `adapters/`、不 import `reshade/*` 的实现：只描述形状。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]


class Files(Protocol):
    """文件与清单：读、写、复制、改名、删、列目录、算指纹。"""

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def exists(self, path: Any) -> bool: ...

    def read_text(self, path: Any, *, encoding: str = "utf-8",
                  errors: str = "strict") -> str: ...

    def read_bytes(self, path: Any) -> bytes: ...

    def read_head(self, path: Any, limit: int) -> bytes: ...

    def read_tail(self, path: Any, limit: int) -> bytes: ...

    def write_text(self, path: Any, text: str, *, encoding: str = "utf-8",
                   newline: str | None = None) -> None: ...

    def copy(self, src: Any, dst: Any) -> None: ...

    def rename(self, src: Any, dst: Any) -> None: ...

    def unlink(self, path: Any) -> None: ...

    def mkdir(self, path: Any) -> None: ...

    def list_dir(self, path: Any) -> list[Path]: ...

    def glob(self, directory: Any, pattern: str) -> list[Path]: ...

    def stat_size(self, path: Any) -> int: ...

    def sha256(self, path: Any) -> str: ...

    def unique_sibling(self, path: Any) -> Path: ...

    def read_json(self, path: Any) -> dict[str, Any]: ...

    def write_json(self, path: Any, payload: dict[str, Any]) -> None: ...

    def resolve(self, path: Any) -> Path: ...


class Layout(Protocol):
    """我们的包与第三方布局：随包 addon 在哪、XXMI 的配置与日志在哪、扫盘怎么扫。"""

    def built_addon_path(self) -> Path | None: ...

    def xxmi_config_path(self, launcher: Path) -> Path | None: ...

    def xxmi_log_candidates(self, launcher: Path, config_path: Path | None) -> list[Path]: ...

    def find_endfield_dir_below(self, root: Path, *, max_depth: int,
                                budget: int) -> Path | None: ...

    def global_reshade_apps_path(self) -> Path: ...


class Environment(Protocol):
    """这台机器与这个版本形态的既成事实。"""

    def is_lite(self) -> bool: ...

    def hotkey_lock_enabled(self) -> bool: ...

    def system_module_path(self, name: str) -> Path | None: ...

    def system_font_dir(self) -> Path: ...

    def font_names(self) -> tuple[str, ...]: ...

    def local_low_dirs(self) -> list[Path]: ...

    def auto_detect_game_dir(self) -> str | None: ...

    def now_stamp(self) -> str: ...

    def norm_case(self, value: str) -> str: ...


class Observe(Protocol):
    """留痕：只记事实，不返回结论。"""

    def warn(self, config: Any, message: str, **fields: Any) -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    layout: Layout
    environment: Environment
    observe: Observe
