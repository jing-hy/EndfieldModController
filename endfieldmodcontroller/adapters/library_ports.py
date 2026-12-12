# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 库的端口实现：把 `usecases/library/ports.py` 的每个方法**薄转发**到 `mods/*`。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发。要不要扫、算不算辅助 Mod、生成什么顺序，一律在
  `usecases/library/`；方法体里不许出现 `if` / `for` / `while` / `and` / `or`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `core.py` 一一对应；
* **转发用模块属性**（`_files.write_text`），不用 `from ... import write_text` ——
  测试按 `mods.files.write_text` 打桩时才能生效，也让"实现住在哪个文件"一直可查。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ..mods import characters as _characters
from ..mods import files as _files
from ..mods import hotkeys as _hotkeys
from ..mods import ini_health as _ini_health
from ..mods import ini_write as _ini_write
from ..mods import log as _log
from ..mods import text as _text


class LibraryPorts:
    """五个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "ini", "characters", "patches", "observe")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.ini = IniAdapter()
        self.characters = CharactersAdapter()
        self.patches = PatchesAdapter()
        self.observe = ObserveAdapter()


def build_ports() -> LibraryPorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return LibraryPorts()


class FilesAdapter:
    """文件与封面。"""

    def load_sidecar(self, path: Path) -> dict[str, Any]:
        return _files.load_sidecar(path)

    def find_cover(self, source_root: Path, mod_root: Path, meta: dict[str, Any]) -> Path | None:
        return _files.find_cover(source_root, mod_root, meta)

    def mod_fingerprint(self, path: Path, *, max_files: int = 400) -> str:
        return _files.mod_fingerprint(path, max_files=max_files)

    def has_mod_resources(self, path: Path) -> bool:
        return _files.has_mod_resources(path)

    def scan_resource_kinds(self, path: Path) -> "tuple[bool, bool] | None":
        return _files.scan_resource_kinds(path)

    def has_any_ini(self, path: Path) -> bool:
        return _files.has_any_ini(path)

    def is_dir(self, path: Path) -> bool:
        return _files.is_dir(path)

    def is_file(self, path: Path) -> bool:
        return _files.is_file(path)

    def exists(self, path: Path) -> bool:
        return _files.exists(path)

    def subdirs(self, path: Path) -> list[Path]:
        return _files.subdirs(path)

    def children(self, path: Path) -> list[Path]:
        return _files.children(path)

    def glob_children(self, directory: Path, pattern: str) -> list[Path]:
        return _files.glob_children(directory, pattern)

    def rel_path(self, path: Path, root: Path) -> str:
        return _files.rel_path(path, root)

    def is_group_layout(self, entry: Path) -> bool:
        return _files._is_group_layout(entry)

    def is_within(self, root: Path, path: Path) -> bool:
        return _files.is_within(root, path)

    def library_conflict(self, library_root: Path, path: Path) -> bool:
        return _files.library_conflict(library_root, path)

    def environ_copy(self) -> dict[str, str]:
        return _files.environ_copy()

    def write_text(self, path: Path, text: str, *, newline: "str | None" = None) -> None:
        return _files.write_text(path, text, newline=newline)

    def write_bytes(self, path: Path, data: bytes) -> None:
        return _files.write_bytes(path, data)

    def write_bytes_if_absent(self, path: Path, data: bytes) -> None:
        return _files.write_bytes_if_absent(path, data)

    def make_dirs(self, path: Path) -> None:
        return _files.make_dirs(path)

    def copy_tree(self, src: Path, dst: Path) -> None:
        return _files.copy_tree(src, dst)

    def remove_tree(self, path: Path) -> None:
        return _files.remove_tree(path)


class IniAdapter:
    """ini 的读、体检与 d3dx_user.ini 变量读写。"""

    def read_text(self, path: Path) -> str:
        return _text.read_text(path)

    def list_files(self, mod_dir: Path) -> Any:
        return _files.iter_ini_files(mod_dir)

    def read_texts(self, root: Path, *, limit: int, cap: int = 0,
                   strict: bool = False) -> "str | None":
        return _files.read_ini_texts(root, limit=limit, cap=cap, strict=strict)

    def sanitize_control_flow(self, path: Path) -> int:
        return _ini_health.sanitize_ini_control_flow(path)

    def asm_if_unbalanced(self, path: Path) -> "dict[str, int] | None":
        return _ini_health.ini_asm_if_unbalanced(path)

    def find_unbalanced_asm(self, root: Path, *, limit: int = 40) -> list[dict[str, Any]]:
        return _ini_health.find_unbalanced_asm_inis(root, limit=limit)

    def set_user_var(self, user_ini_path: Path, namespace: str, var_name: str, value: str,
                     *, dry_run: bool = False) -> str:
        return _ini_write.set_user_var(
            user_ini_path, namespace, var_name, value, dry_run=dry_run)

    def read_user_var(self, user_ini_path: Path, namespace: str, var_name: str) -> "str | None":
        return _ini_write.read_user_var(user_ini_path, namespace, var_name)


class CharactersAdapter:
    """角色数据。"""

    def aliases(self) -> list[tuple[str, tuple[str, ...]]]:
        return _characters.load_character_aliases()

    def alias_pairs(self) -> list[tuple[str, str]]:
        return _characters.character_alias_pairs()

    def compact_pairs(self) -> list[tuple[str, str]]:
        return _characters.compact_alias_pairs()


class PatchesAdapter:
    """热键补丁的纯文本改写。"""

    def rewrite_key_lines(self, text: str, key_line_indexes: set[int],
                          assign: Callable[[str], str], *, newline: str = "\n") -> tuple[str, bool]:
        return _hotkeys.rewrite_key_lines(
            text, key_line_indexes, assign, newline=newline)


class ObserveAdapter:
    """只做日志。"""

    def note(self, message: str) -> None:
        return _log.note(message)

    def warn(self, message: str) -> None:
        return _log.warn(message)
