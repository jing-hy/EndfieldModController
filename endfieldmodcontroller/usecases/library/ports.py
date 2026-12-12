# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 库的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/library/scan.py     （扫什么、怎么分组、生成什么）
              ↓ 只依赖
    usecases/library/ports.py    （本文件：Protocol）
              ↑ 实现
    adapters/library_ports.py    （薄转发到 mods/*，零判断）

界线（#65 收紧）：**文件系统的一律动作都走本文件声明的端口** —— `is_dir` / `is_file` /
`exists` / `iterdir` / `glob` 这类"看"与读写一样是"怎么动手"，以前在领域层直接调，
就会出现"同一段探测在用例层与接口层各写一遍、改一处漏一处"。现在领域只说"要看什么"，
接口层去动手（领域模块里既没有 `open()`，也没有 `Path.iterdir()`）。

⚠️ 本文件不 import `adapters/` 也不 import `mods/*` 的实现（只用 pure 的类型）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Iterator, Protocol

#: 路径守卫的写入许可（`PathGuard.assert_writable` 的返回值就是这个路径）。
Pathish = Path | str


class Files(Protocol):
    """文件与封面：只读探测（有没有、列一层）、侧车文件、封面、指纹、写盘、进程环境快照。

    "有没有这个文件/目录"（`is_dir` / `is_file` / `exists`）、"列一层"
    （`subdirs` / `children` / `glob_children`）与"相对路径怎么写"（`rel_path`）
    都算**动手**：领域只说要看什么，接口层去摸盘。
    """

    def is_dir(self, path: Path) -> bool: ...

    def is_file(self, path: Path) -> bool: ...

    def exists(self, path: Path) -> bool: ...

    def subdirs(self, path: Path) -> list[Path]: ...

    def children(self, path: Path) -> list[Path]: ...

    def glob_children(self, directory: Path, pattern: str) -> list[Path]: ...

    def rel_path(self, path: Path, root: Path) -> str: ...

    def load_sidecar(self, path: Path) -> dict[str, Any]: ...

    def find_cover(self, source_root: Path, mod_root: Path, meta: dict[str, Any]) -> Path | None: ...

    def mod_fingerprint(self, path: Path, *, max_files: int = 400) -> str: ...

    def has_mod_resources(self, path: Path) -> bool: ...

    def scan_resource_kinds(self, path: Path) -> "tuple[bool, bool] | None": ...

    def has_any_ini(self, path: Path) -> bool: ...

    def is_group_layout(self, entry: Path) -> bool: ...

    def is_within(self, root: Path, path: Path) -> bool: ...

    def library_conflict(self, library_root: Path, path: Path) -> bool: ...

    def environ_copy(self) -> dict[str, str]: ...

    def write_text(self, path: Path, text: str, *, newline: "str | None" = None) -> None: ...

    def write_bytes(self, path: Path, data: bytes) -> None: ...

    def write_bytes_if_absent(self, path: Path, data: bytes) -> None: ...

    def make_dirs(self, path: Path) -> None: ...

    def copy_tree(self, src: Path, dst: Path) -> None: ...

    def remove_tree(self, path: Path) -> None: ...


class Ini(Protocol):
    """ini 的读、体检与 d3dx_user.ini 的变量读写。"""

    def read_text(self, path: Path) -> str: ...

    def list_files(self, mod_dir: Path) -> Iterator[Path]: ...

    def read_texts(self, root: Path, *, limit: int, cap: int = 0,
                   strict: bool = False) -> "str | None": ...

    def sanitize_control_flow(self, path: Path) -> int: ...

    def asm_if_unbalanced(self, path: Path) -> "dict[str, int] | None": ...

    def find_unbalanced_asm(self, root: Path, *, limit: int = 40) -> list[dict[str, Any]]: ...

    def set_user_var(self, user_ini_path: Path, namespace: str, var_name: str, value: str,
                     *, dry_run: bool = False) -> str: ...

    def read_user_var(self, user_ini_path: Path, namespace: str, var_name: str) -> "str | None": ...


class Characters(Protocol):
    """角色数据（内置别名表 + 官网同步的 characters.json）。"""

    def aliases(self) -> list[tuple[str, tuple[str, ...]]]: ...

    def alias_pairs(self) -> list[tuple[str, str]]: ...

    def compact_pairs(self) -> list[tuple[str, str]]: ...


class Patches(Protocol):
    """热键补丁的**纯文本改写**原语（`[Key*]` 段里的 `key = …` 行）。"""

    def rewrite_key_lines(self, text: str, key_line_indexes: set[int],
                          assign: Callable[[str], str], *, newline: str = "\n") -> tuple[str, bool]: ...


class Observe(Protocol):
    """只做日志：领域说"发生了什么"，怎么写日志是接口层的事。"""

    def note(self, message: str) -> None: ...

    def warn(self, message: str) -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供，不反向依赖本层）。"""

    files: Files
    ini: Ini
    characters: Characters
    patches: Patches
    observe: Observe
