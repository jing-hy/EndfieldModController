# SPDX-License-Identifier: AGPL-3.0-only
"""配置与路径的端口实现：把 `usecases/config/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：

* **零判断**：这里只做转发与形状适配。要不要做、先做哪个、失败怎么算，一律在
  `usecases/config/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前的 `config.py` 一一对应；
* **转发用模块属性**（`_files.read_text`），不用 `from ..config_files import read_text` ——
  测试按 `config_files.read_text` 打桩时才能生效。

⚠️ `LayoutAdapter.builtin_xxmi_launcher` / `DetectAdapter.*` 允许由组合根**换掉**：门面是唯一
解析「内置 XXMI 装没装、要不要扫盘」的地方，测试按 `endfieldmodcontroller.config.builtin_xxmi_launcher`
打桩时，注入的必须也是那一份 —— 否则打桩不生效，测试会读到本仓库真实装好的内置 XXMI
（2026-11-28 实际发生过：真实 `XXMI Launcher Config.json` 的 game_folder 被改成临时目录）。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable

from .. import config_detect, config_files, config_paths, config_roots, deviceinfo, edition, fsutil


class ConfigPorts:
    """四个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "layout", "detect", "environment")

    def __init__(self, *, builtin_xxmi_launcher: Callable[[Any], Any] | None = None,
                 auto_detect_xxmi: Callable[..., str] | None = None,
                 auto_detect_migoto_loader: Callable[..., str] | None = None,
                 auto_detect_official_launcher: Callable[..., str] | None = None,
                 auto_detect_secondary_motion: Callable[..., str] | None = None,
                 project_root: Callable[[], Path] | None = None) -> None:
        self.files = FilesAdapter()
        self.layout = LayoutAdapter(builtin_xxmi_launcher=builtin_xxmi_launcher,
                                   project_root=project_root)
        self.detect = DetectAdapter(auto_detect_xxmi=auto_detect_xxmi,
                                    auto_detect_migoto_loader=auto_detect_migoto_loader,
                                    auto_detect_official_launcher=auto_detect_official_launcher,
                                    auto_detect_secondary_motion=auto_detect_secondary_motion)
        self.environment = EnvironmentAdapter()


def build_ports(*, builtin_xxmi_launcher: Callable[[Any], Any] | None = None,
                auto_detect_xxmi: Callable[..., str] | None = None,
                auto_detect_migoto_loader: Callable[..., str] | None = None,
                auto_detect_official_launcher: Callable[..., str] | None = None,
                auto_detect_secondary_motion: Callable[..., str] | None = None,
                project_root: Callable[[], Path] | None = None) -> ConfigPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return ConfigPorts(builtin_xxmi_launcher=builtin_xxmi_launcher,
                       auto_detect_xxmi=auto_detect_xxmi,
                       auto_detect_migoto_loader=auto_detect_migoto_loader,
                       auto_detect_official_launcher=auto_detect_official_launcher,
                       auto_detect_secondary_motion=auto_detect_secondary_motion,
                       project_root=project_root)


class FilesAdapter:
    """磁盘：容错读 / 原子写 / 损坏隔离 / 空壳扫描 / 库重叠判据。"""

    def read_text(self, path: Any) -> str:
        return config_files.read_text(path)

    def write_text_atomic(self, path: Any, text: str) -> None:
        return config_files.write_text_atomic(path, text)

    def is_file(self, path: Any) -> bool:
        return Path(path).is_file()

    def is_dir(self, path: Any) -> bool:
        return Path(path).is_dir()

    def exists(self, path: Any) -> bool:
        return Path(path).exists()

    def mkdir(self, path: Any) -> None:
        Path(path).mkdir(parents=True, exist_ok=True)

    def quarantine(self, path: Any) -> None:
        return config_files.quarantine(path)

    def entries(self, path: Any) -> list[tuple[Path, bool, bool]] | None:
        return config_files.entries(path)

    def library_conflict(self, library: Any, target: Any) -> str:
        return fsutil.library_conflict(library, target)

    def resolve(self, path: Any) -> Path:
        return Path(path).resolve()

    def store_path(self, base_dir: Any, value: Any) -> str:
        return config_paths.store_relative(base_dir, value)


class LayoutAdapter:
    """我们的包与第三方布局。"""

    def __init__(self, *, builtin_xxmi_launcher: Callable[[Any], Any] | None = None,
                 project_root: Callable[[], Path] | None = None) -> None:
        self._builtin_xxmi_launcher = builtin_xxmi_launcher
        self._project_root = project_root

    def builtin_xxmi_launcher(self, builtin_runtime_root: Any) -> Path | None:
        if self._builtin_xxmi_launcher is not None:
            return self._builtin_xxmi_launcher(builtin_runtime_root)
        return config_roots.builtin_xxmi_launcher(builtin_runtime_root)

    def project_root(self) -> Path:
        if self._project_root is not None:
            return self._project_root()
        return config_roots.PROJECT_ROOT

    def importer_folder(self, config: Any) -> dict[str, Any]:
        # 薄转发：判据在 launch/efmi_layout（那里同时有"配置读不懂"与"字段为空"的兜底），
        # 这里只负责把结果交出去（零判断 —— 见本文件顶部设计约束）。
        from ..launch import efmi_layout as _efmi_layout

        return _efmi_layout.xxmi_importer_folder(config)


class DetectAdapter:
    """全盘探测与它的进程内缓存。"""

    def __init__(self, *, auto_detect_xxmi: Callable[..., str] | None = None,
                 auto_detect_migoto_loader: Callable[..., str] | None = None,
                 auto_detect_official_launcher: Callable[..., str] | None = None,
                 auto_detect_secondary_motion: Callable[..., str] | None = None) -> None:
        self._xxmi = auto_detect_xxmi
        self._migoto = auto_detect_migoto_loader
        self._official = auto_detect_official_launcher
        self._secondary_motion = auto_detect_secondary_motion

    def xxmi_launcher(self, *, refresh: bool = False) -> str:
        if self._xxmi is not None:
            return self._xxmi(refresh=refresh)
        return config_detect.auto_detect_xxmi(refresh=refresh)

    def migoto_loader(self, *, refresh: bool = False) -> str:
        if self._migoto is not None:
            return self._migoto(refresh=refresh)
        return config_detect.auto_detect_migoto_loader(refresh=refresh)

    def official_launcher(self, *, refresh: bool = False) -> str:
        if self._official is not None:
            return self._official(refresh=refresh)
        return config_detect.auto_detect_official_launcher(refresh=refresh)

    def game_dir(self, *, refresh: bool = False) -> str:
        return config_detect.auto_detect_game_dir(refresh=refresh)

    def secondary_motion_install(self) -> str:
        if self._secondary_motion is not None:
            return self._secondary_motion()
        return config_detect.auto_detect_secondary_motion()

    def cached(self, key: str) -> str:
        return config_detect.cached_detect(key)


class EnvironmentAdapter:
    """这台机器与这个版本形态的既成事实。"""

    def is_lite(self) -> bool:
        return edition.is_lite()

    def dlss5_gpu_scope(self) -> tuple[bool, int | None]:
        """显卡支持范围：返回 (探测是否成功, 最高 SM)。

        判据只有一处（`deviceinfo.rtx_cards`）：**从 adapters 自己算**，不去读 `collect()`
        里的派生字段，打桩测试与真实运行才会得出同一个结论。探测失败返回 (False, None) ——
        调用方据此「一个字都不改」。
        """
        try:
            info = deviceinfo.collect()
            adapters = info.get("adapters")
            if adapters is None:
                return False, None
            cards = deviceinfo.rtx_cards(adapters)
            return True, (cards[-1][1] if cards else None)
        except Exception:  # noqa: BLE001 - 探测失败不改配置（见调用方 docstring）
            return False, None

    def normcase(self, value: str) -> str:
        return os.path.normcase(value)

