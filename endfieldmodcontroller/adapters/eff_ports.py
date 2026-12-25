# SPDX-License-Identifier: AGPL-3.0-only
"""EFF 端口适配器：只做接口层转发，零业务判断。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..effpack import files as _files
from ..effpack import layout as _layout
from ..effpack import observe as _observe


class FilesAdapter:
    def is_file(self, path: Any) -> bool:
        return _files.is_file(path)

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(path)

    def mkdir(self, path: Any) -> None:
        return _files.mkdir(path)

    def copy(self, src: Any, dst: Any) -> None:
        return _files.copy(src, dst)

    def replace(self, src: Any, dst: Any) -> None:
        return _files.replace(src, dst)

    def copytree(self, src: Any, dst: Any, *, dirs_exist_ok: bool = False) -> None:
        return _files.copytree(src, dst, dirs_exist_ok=dirs_exist_ok)

    def unique_sibling(self, path: Any) -> Path:
        return _files.unique_sibling(path)

    def same_content(self, left: Any, right: Any) -> bool:
        return _files.same_content(left, right)

    def read_json(self, path: Any) -> dict[str, Any]:
        return _files.read_json(path)

    def read_text(self, path: Any) -> str:
        return _files.read_text(path)

    def write_text(self, path: Any, content: str) -> None:
        Path(path).write_text(str(content), encoding="utf-8")

    def list_dir(self, path: Any) -> list[Path]:
        return _files.list_dir(path)

    def has_any_entry(self, path: Any) -> bool:
        return _files.has_any_entry(path)

    def timestamp(self) -> str:
        return _files.timestamp()

    def list_zip_names(self, archive: Any) -> list[str]:
        return _files.list_zip_names(archive)

    def extract_archive(self, archive: Any, target: Any) -> None:
        return _files.extract_archive(archive, target)


class LayoutAdapter:
    def game_dir(self, config: Any) -> Path | None:
        return _layout.game_dir(config)

    def pack_root(self, config: Any) -> Path | None:
        return _layout.pack_root(config)


class PackSourceAdapter:
    def ensure_builtin(self, config: Any, *, force: bool = False) -> dict[str, Any]:
        from .. import runtime_deps

        res = runtime_deps.ensure_eff(config, force=force)
        return {
            "status": str(getattr(res, "status", "") or ""),
            "version": str(getattr(res, "version", "") or ""),
            "path": str(getattr(res, "path", "") or ""),
            "message": str(getattr(res, "message", "") or ""),
        }


class ObserveAdapter:
    def log(self, callback: Any, message: str) -> None:
        return _observe.log(callback, message)


class EffPorts:
    __slots__ = ("files", "layout", "pack", "observe")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.layout = LayoutAdapter()
        self.pack = PackSourceAdapter()
        self.observe = ObserveAdapter()


def build_ports() -> EffPorts:
    return EffPorts()
