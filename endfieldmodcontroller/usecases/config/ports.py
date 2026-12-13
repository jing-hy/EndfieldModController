# SPDX-License-Identifier: AGPL-3.0-only
"""配置与路径的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/config/{load, migrate, relocate, autofill, validate, paths}.py   （要不要做、按什么顺序）
            ↓ 只依赖
    usecases/config/ports.py     （本文件：Protocol）
            ↑ 实现
    adapters/config_ports.py     （薄转发到 config_files / config_detect / config_roots / fsutil / deviceinfo）

四个端口 = 四种「配置自己做不到、只能问外部」的事实：

* Files       —— 磁盘上有什么、能不能写进去（容错读 / 原子写 / 损坏隔离 / 空壳扫描 / 库重叠判据）；
* Layout      —— 我们的包与第三方把东西放在哪（内置 XXMI、乳摇注入源）；
* Detect      —— 全盘探测的结果（游戏 / XXMI / migoto / 官方启动器 / 乳摇安装）与它们的缓存；
* Environment —— 这台机器与这个版本形态的既成事实（Lite、显卡支持范围、大小写折叠）。

⚠️ 本文件不 import adapters/、也不 import 任何实现：只描述形状。用例层拿到的是**结构化**满足，
连容器类都不认识（config.py 的组合根负责注入）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol


class Files(Protocol):
    """磁盘：读、写、隔离、列条目、以及「这个目标能不能碰」的库重叠判据。"""

    def read_text(self, path: Any) -> str: ...

    def write_text_atomic(self, path: Any, text: str) -> None: ...

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def exists(self, path: Any) -> bool: ...

    def mkdir(self, path: Any) -> None: ...

    def quarantine(self, path: Any) -> None: ...

    def entries(self, path: Any) -> list[tuple[Path, bool, bool]] | None: ...

    def library_conflict(self, library: Any, target: Any) -> str: ...

    def resolve(self, path: Any) -> Path: ...

    def store_path(self, base_dir: Any, value: Any) -> str:
        """把路径按配置该有的存法归一（数据根内的存相对、数据根外原样）。"""
        ...


class Layout(Protocol):
    """我们的包与第三方布局：内置 XXMI 在哪、XXMI 配置里的 importer 指向哪。"""

    def builtin_xxmi_launcher(self, builtin_runtime_root: Any) -> Path | None: ...

    def project_root(self) -> Path: ...

    def importer_folder(self, config: Any) -> dict[str, Any]:
        r"""XXMI 配置里"当前生效那个 importer 的运行目录"（原值 + 解析后的绝对路径）。

        中转目录必须跟着它走（`usecases/config/staging.py`）：XXMI 就是在这个目录里
        读写 `d3dx.ini`、并把 `Mods` 当作 Mod 根 —— 只要两者不是同一个目录，
        控制器铺进去的 Mod 就不可能进游戏（2026-12-13 现场）。
        """
        ...


class Detect(Protocol):
    """全盘探测：会扫盘，因此结果带进程内缓存；refresh=True 才重新扫。"""

    def xxmi_launcher(self, *, refresh: bool = False) -> str: ...

    def migoto_loader(self, *, refresh: bool = False) -> str: ...

    def official_launcher(self, *, refresh: bool = False) -> str: ...

    def game_dir(self, *, refresh: bool = False) -> str: ...

    def secondary_motion_install(self) -> str: ...

    def cached(self, key: str) -> str: ...


class Environment(Protocol):
    """这台机器与这个版本形态的既成事实。"""

    def is_lite(self) -> bool: ...

    def dlss5_gpu_scope(self) -> tuple[bool, int | None]: ...

    def normcase(self, value: str) -> str: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    layout: Layout
    detect: Detect
    environment: Environment
