# SPDX-License-Identifier: AGPL-3.0-only
"""激活与中转的端口实现：把 `usecases/activation/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要清、清哪些、复制谁、跳不跳，一律在
  `usecases/activation/`（本文件连一个 `if` 都没有，守护测试钉住这条）；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `activation.py` 的写法一一对应；
* **转发用模块属性**（`_files.copy_tree` / `_core.scan_library`），不用
  `from ... import scan_library` —— 测试按 `core.scan_library` 打桩时才能生效。
  `HOTKEY_LOCK_ENABLED` 同理：**每次现读** `_core.HOTKEY_LOCK_ENABLED`，不在这里留副本。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import core as _core
from .. import fsutil as _fsutil
from ..staging import files as _files
from ..staging import ini as _ini
from ..staging import probe as _probe


class ActivationPorts:
    """八个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "probe", "ini", "safety", "library", "controller", "uservars", "hotkeys")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.probe = ProbeAdapter()
        self.ini = IniAdapter()
        self.safety = SafetyAdapter()
        self.library = LibraryAdapter()
        self.controller = ControllerAdapter()
        self.uservars = UserVarsAdapter()
        self.hotkeys = HotkeysAdapter()


def build_ports() -> ActivationPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return ActivationPorts()


class FilesAdapter:
    """文件与目录。"""

    def exists(self, path: Any) -> bool:
        return _files.exists(Path(path))

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(Path(path))

    def is_file(self, path: Any) -> bool:
        return _files.is_file(Path(path))

    def iter_dir(self, path: Any) -> list[Path]:
        return _files.iter_dir(Path(path))

    def resolve(self, path: Any) -> Path:
        return _files.resolve(Path(path))

    def mkdirs(self, path: Any) -> None:
        return _files.mkdirs(Path(path))

    def unlink(self, path: Any) -> None:
        return _files.unlink(Path(path))

    def remove_tree(self, path: Any, *, ignore_errors: bool = False) -> None:
        return _files.remove_tree(Path(path), ignore_errors=ignore_errors)

    def copy_tree(self, src: Any, dest: Any, *, dirs_exist_ok: bool = False,
                  ignore_names: tuple[str, ...] = ()) -> None:
        return _files.copy_tree(Path(src), Path(dest), dirs_exist_ok=dirs_exist_ok,
                                ignore_names=ignore_names)

    def copy_file(self, src: Any, dest: Any) -> None:
        return _files.copy_file(Path(src), Path(dest))

    def write_text_atomic(self, path: Any, text: str, *, newline: str = chr(10)) -> None:
        return _files.write_text_atomic(Path(path), text, newline=newline)

    def read_json(self, path: Any) -> Any | None:
        return _files.read_json(Path(path))

    def write_json(self, path: Any, data: Any, *, indent: int = 1) -> None:
        return _files.write_json(Path(path), data, indent=indent)

    def sleep(self, seconds: float) -> None:
        return _files.sleep(seconds)

    def dir_fingerprint(self, root: Any) -> str:
        return _files.dir_fingerprint(Path(root))

    def installed_at(self, path: Any) -> int:
        return _files.installed_at(Path(path))


class ProbeAdapter:
    """加载探针。"""

    def write(self, staging_root: Any) -> None:
        return _probe.write(Path(staging_root))


class IniAdapter:
    """ini 原语。"""

    def sanitize_copies(self, root: Any) -> None:
        return _ini.sanitize_copies(Path(root))

    def read_namespaces(self, path: Any) -> set[str]:
        return _ini.read_namespaces(Path(path))

    def lock_hotkeys(self, mod_dir: Any, backup_root: Any, mod_id: str) -> list[Any]:
        return _ini.lock_hotkeys(Path(mod_dir), backup_root, mod_id)


class SafetyAdapter:
    """「不要动用户的 Mod 库」判据（fsutil）。"""

    def library_conflict(self, library_root: Any, target: Any) -> str:
        return _fsutil.library_conflict(library_root, target)

    def is_library_safe(self, library_root: Any, target: Any) -> bool:
        return _fsutil.is_library_safe(library_root, target)


class LibraryAdapter:
    """库域事实与扫描。"""

    def scan_library(self, library_root: Any, mods_root: Any) -> list[Any]:
        return _core.scan_library(library_root, mods_root)

    def dependency_key_of(self, name: str) -> str:
        return _core.dependency_key_of(name)

    def is_dependency_package(self, name: str, path: Any) -> bool:
        return _core.is_dependency_package(name, Path(path))

    def collect_required_dependency_names(self, mods: Any) -> list[str]:
        return _core.collect_required_dependency_names(mods)

    def check_dependencies(self, library_root: Any, mods: Any) -> dict[str, Any]:
        return _core.check_dependencies(library_root, mods)

    def load_sidecar(self, path: Any) -> dict[str, Any]:
        return _core.load_sidecar(Path(path))

    def make_mod_info(self, source_root: Any, mod_root: Any, group: str, kind: str,
                      meta: dict[str, Any], mods_root: Any,
                      char_detail: dict[str, Any] | None = None) -> Any:
        return _core._make_mod_info(source_root, mod_root, group, kind, meta, mods_root,
                                    char_detail)

    def looks_like_ui_mod(self, path: Any, rel_parts: list[str],
                          meta: dict[str, Any]) -> bool:
        return _core.looks_like_ui_mod(path, rel_parts, meta)


class ControllerAdapter:
    """控制器产物。"""

    def generate_controller_mod(self, mods: Any, controller_dir: Any, *,
                                user_ini_path: Any = None,
                                library_root: Any = None) -> dict[str, Any]:
        return _core.generate_controller_mod(
            mods, controller_dir, user_ini_path=user_ini_path, library_root=library_root)


class UserVarsAdapter:
    """`d3dx_user.ini` 的变量读写。"""

    def read_user_var(self, user_ini_path: Any, namespace: str, var_name: str) -> "str | None":
        return _core.read_user_var(user_ini_path, namespace, var_name)

    def set_user_var(self, user_ini_path: Any, namespace: str, var_name: str,
                     value: str) -> str:
        return _core.set_user_var(user_ini_path, namespace, var_name, value)

    def set_user_var_full(self, user_ini_path: Any, full_key: str, value: str) -> str:
        return _core.set_user_var_full(user_ini_path, full_key, value)


class HotkeysAdapter:
    """「锁 Mod 热键」的总开关与改写落盘。"""

    def lock_enabled(self) -> bool:
        return _core.HOTKEY_LOCK_ENABLED

    def patch(self, mod_dir: Any, backup_root: Any, mod_id: str) -> list[Any]:
        return _ini.lock_hotkeys(Path(mod_dir), backup_root, mod_id)
