# SPDX-License-Identifier: AGPL-3.0-only
"""激活与中转的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/activation/       （要不要清、清哪些、复制谁、跳不跳）
            ↓ 只依赖
    usecases/activation/ports.py   （本文件：Protocol）
            ↑ 实现
    adapters/activation_ports.py   （薄转发到 staging/* 与跨域门面，零判断）

⚠️ 本文件不 import `adapters/`、不 import `staging/*` 的实现：只描述形状。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致（调用方没给就静默忽略）。
Logger = Callable[[str], None]


def log_line(log: Logger | None, message: str) -> None:
    """可选的回调日志；调用方没给就静默忽略，回调自己抛异常也不许拦下整次启动。"""
    if log is None:
        return
    try:
        log(message)
    except Exception:  # noqa: BLE001
        pass


class Files(Protocol):
    """文件与目录：复制、删除、原子写、查看、廉价指纹、时间戳。"""

    def exists(self, path: Path) -> bool: ...

    def is_dir(self, path: Path) -> bool: ...

    def is_file(self, path: Path) -> bool: ...

    def iter_dir(self, path: Path) -> list[Path]: ...

    def resolve(self, path: Path) -> Path: ...

    def mkdirs(self, path: Path) -> None: ...

    def unlink(self, path: Path) -> None: ...

    def remove_tree(self, path: Path, *, ignore_errors: bool = False) -> None: ...

    def copy_tree(self, src: Path, dest: Path, *, dirs_exist_ok: bool = False,
                  ignore_names: tuple[str, ...] = ()) -> None: ...

    def copy_file(self, src: Path, dest: Path) -> None: ...

    def write_text_atomic(self, path: Path, text: str, *, newline: str = chr(10)) -> None: ...

    def read_json(self, path: Path) -> Any | None: ...

    def write_json(self, path: Path, data: Any, *, indent: int = 1) -> None: ...

    def sleep(self, seconds: float) -> None: ...

    def dir_fingerprint(self, root: Path) -> str: ...

    def installed_at(self, path: Path) -> int: ...


class Probe(Protocol):
    """加载探针：往 staging 根铺一份 `MC_Probe.ini`，确认我们生成的 ini 真被加载了。"""

    def write(self, staging_root: Path) -> None: ...


class Ini(Protocol):
    """ini 原语：清洗副本的控制流、读 namespace 特征、热键改写落盘。"""

    def sanitize_copies(self, root: Path) -> None: ...

    def read_namespaces(self, path: Path) -> set[str]: ...

    def lock_hotkeys(self, mod_dir: Path, backup_root: Path | None, mod_id: str) -> list[Any]: ...


class Safety(Protocol):
    """「不要动用户的 Mod 库」判据（fsutil）：重叠原因与安全判定。"""

    def library_conflict(self, library_root: Path | None, target: Path | None) -> str: ...

    def is_library_safe(self, library_root: Path | None, target: Path | None) -> bool: ...


class Library(Protocol):
    """库域事实与扫描：身份、依赖判据、侧车、控制器面板判据。"""

    def scan_library(self, library_root: Path, mods_root: Path) -> list[Any]: ...

    def dependency_key_of(self, name: str) -> str: ...

    def is_dependency_package(self, name: str, path: Path) -> bool: ...

    def collect_required_dependency_names(self, mods: Any) -> list[str]: ...

    def check_dependencies(self, library_root: Path, mods: Any) -> dict[str, Any]: ...

    def load_sidecar(self, path: Path) -> dict[str, Any]: ...

    def make_mod_info(self, source_root: Path, mod_root: Path, group: str, kind: str,
                      meta: dict[str, Any], mods_root: Path,
                      char_detail: dict[str, Any] | None = None) -> Any: ...

    def looks_like_ui_mod(self, path: Path | None, rel_parts: list[str],
                          meta: dict[str, Any]) -> bool: ...


class Controller(Protocol):
    """控制器产物：`controller.ini` + `actions.json`。"""

    def generate_controller_mod(self, mods: Any, controller_dir: Path, *,
                                user_ini_path: Path | None = None,
                                library_root: Path | None = None) -> dict[str, Any]: ...


class UserVars(Protocol):
    """`d3dx_user.ini` 的变量读写（默认档位种子要落到这里）。"""

    def read_user_var(self, user_ini_path: Path, namespace: str, var_name: str) -> "str | None": ...

    def set_user_var(self, user_ini_path: Path, namespace: str, var_name: str,
                     value: str) -> str: ...

    def set_user_var_full(self, user_ini_path: Path, full_key: str, value: str) -> str: ...


class Hotkeys(Protocol):
    """「锁 Mod 热键」的总开关与改写落盘。"""

    def lock_enabled(self) -> bool: ...

    def patch(self, mod_dir: Path, backup_root: Path | None, mod_id: str) -> list[Any]: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    probe: Probe
    ini: Ini
    safety: Safety
    library: Library
    controller: Controller
    uservars: UserVars
    hotkeys: Hotkeys
