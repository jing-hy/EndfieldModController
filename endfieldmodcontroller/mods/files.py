# SPDX-License-Identifier: AGPL-3.0-only
"""文件与封面的原语：目录遍历、图片识别、封面挑选、Mod 指纹、路径守卫、侧车文件。

一条界线：**"看"可以在用例层直接做**（`Path.is_dir()` / `iterdir()` 这类只读查询），
**"读写文件内容"一律在本模块**（`read_text` / `write_bytes` / 遍历整棵树算指纹）。
这样领域层里既没有 `open()`，也没有 `import os`。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from .constants import (
    ASSIST_RESOURCE_DIRS,
    ASSIST_RESOURCE_EXTS,
    COVER_DIRS,
    COVER_HINTS,
    IMAGE_EXTENSIONS,
    MESH_EXTS,
    TEXTURE_EXTS,
)
from .errors import PathGuardError
from .text import read_text


@dataclass
class PathGuard:
    """Restrict writes to known-safe roots and never touch the game directory."""

    allowed_roots: list[Path] = field(default_factory=list)
    forbidden_roots: list[Path] = field(default_factory=list)

    def _resolved(self, path: Path) -> Path:
        return path.expanduser().resolve()

    def _is_under(self, path: Path, root: Path) -> bool:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            return False

    def add_allowed(self, path: Path | str) -> None:
        self.allowed_roots.append(Path(path))

    def add_forbidden(self, path: Path | str) -> None:
        self.forbidden_roots.append(Path(path))

    def assert_writable(self, path: Path | str) -> Path:
        target = self._resolved(Path(path))
        for forbidden in self.forbidden_roots:
            if self._is_under(target, self._resolved(forbidden)):
                raise PathGuardError(f"Refusing to write inside game directory: {target}")
        if self.allowed_roots:
            if not any(self._is_under(target, self._resolved(root)) for root in self.allowed_roots):
                raise PathGuardError(f"Refusing to write outside allowed roots: {target}")
        return target


def _is_image(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_EXTENSIONS


def _direct_images(path: Path) -> list[Path]:
    if not path.is_dir():
        return []
    return sorted(p for p in path.iterdir() if p.is_file() and _is_image(p))


def has_any_ini(path: Path) -> bool:
    stack = [str(path)]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False) and entry.name.lower().endswith(".ini"):
                            return True
                    except OSError:
                        continue
        except OSError:
            continue
    return False


def direct_ini(path: Path) -> bool:
    return any(path.glob("*.ini"))


def _pick_cover_from_dir(directory: Path, owner_name: str = "") -> Path | None:
    images = _direct_images(directory)
    if not images:
        return None
    owner = owner_name.lower()
    for image in images:
        stem = image.stem.lower()
        if owner and stem == owner:
            return image
        if any(hint in stem for hint in COVER_HINTS):
            return image
    return images[0]


def find_cover(source_root: Path, mod_root: Path, meta: dict[str, Any]) -> Path | None:
    explicit = str(meta.get("cover") or meta.get("image") or "").strip()
    if explicit:
        for base in (source_root, mod_root):
            candidate = (base / explicit).resolve()
            if candidate.is_file() and _is_image(candidate):
                return candidate
    for directory in (source_root, mod_root):
        picked = _pick_cover_from_dir(directory, source_root.name)
        if picked:
            return picked
        for sub_name in COVER_DIRS:
            sub = directory / sub_name
            if sub.is_dir():
                picked = _pick_cover_from_dir(sub, source_root.name)
                if picked:
                    return picked
    return None


def _is_group_layout(entry: Path) -> bool:
    if direct_ini(entry) or _direct_images(entry):
        return False
    children_with_ini = [child for child in entry.iterdir() if child.is_dir() and direct_ini(child)]
    return bool(children_with_ini)


_SMALL_SHA1_CACHE: dict[tuple[str, int, int], bytes] = {}
_SMALL_SHA1_EXTS = {".ini", ".json", ".txt", ".cfg"}


def mod_fingerprint(path: Path, *, max_files: int = 400) -> str:
    """Mod 的「内容指纹」：文件相对路径 + 大小，小文本文件（ini/json/txt/cfg ≤1 MB）再算内容 hash。

    改用 `os.scandir` 递归收集（复用 `DirEntry.stat()`），并对小文本文件按 `(路径, mtime_ns, size)`
    缓存 SHA-1 摘要，避免冷扫/重扫时反复读盘。
    """
    import os

    root_str = str(path)
    collected: list[tuple[str, str, int, int]] = []
    try:
        stack: list[tuple[str, str]] = [(root_str, "")]
        while stack:
            current, rel_prefix = stack.pop()
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        name = entry.name
                        rel = f"{rel_prefix}/{name}" if rel_prefix else name
                        if entry.is_dir(follow_symlinks=False):
                            stack.append((entry.path, rel))
                        elif entry.is_file(follow_symlinks=False):
                            st = entry.stat(follow_symlinks=False)
                            collected.append((rel.lower(), entry.path, st.st_size, st.st_mtime_ns))
                    except OSError:
                        continue
    except OSError:
        return ""
    collected.sort(key=lambda item: item[0])
    if len(collected) > max_files:
        collected = collected[:max_files]
    digest = hashlib.sha1()
    for rel, full_path, size, mtime_ns in collected:
        digest.update(rel.encode("utf-8", "replace"))
        digest.update(str(size).encode("ascii"))
        if size <= 1_048_576:
            dot = rel.rfind(".")
            ext = rel[dot:] if dot >= 0 else ""
            if ext in _SMALL_SHA1_EXTS:
                cache_key = (full_path, mtime_ns, size)
                h = _SMALL_SHA1_CACHE.get(cache_key)
                if h is None:
                    try:
                        h = hashlib.sha1(Path(full_path).read_bytes()).digest()
                    except OSError:
                        continue
                    if len(_SMALL_SHA1_CACHE) > 4096:
                        _SMALL_SHA1_CACHE.clear()
                    _SMALL_SHA1_CACHE[cache_key] = h
                digest.update(h)
    return digest.hexdigest()


def has_mod_resources(path: Path) -> bool:
    """这个 Mod 目录里有没有"换装资源"（模型/贴图）—— 用来区分皮肤 Mod 与辅助 Mod。"""
    if not path.is_dir():
        return False
    try:
        if any((path / name).is_dir() for name in ASSIST_RESOURCE_DIRS):
            return True
        stack = [str(path)]
        while stack:
            current = stack.pop()
            try:
                with os.scandir(current) as entries:
                    for entry in entries:
                        try:
                            if entry.is_dir(follow_symlinks=False):
                                stack.append(entry.path)
                            elif entry.is_file(follow_symlinks=False):
                                dot = entry.name.rfind(".")
                                if dot >= 0 and entry.name[dot:].lower() in ASSIST_RESOURCE_EXTS:
                                    return True
                        except OSError:
                            continue
            except OSError:
                continue
    except OSError:
        return False
    return False


def iter_ini_files(mod_dir: Path) -> Iterator[Path]:
    found: list[tuple[str, str]] = []
    root_str = str(mod_dir)
    stack: list[tuple[str, str]] = [(root_str, "")]
    while stack:
        current, rel_prefix = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        name = entry.name
                        if name.startswith("."):
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            rel = f"{rel_prefix}/{name}" if rel_prefix else name
                            stack.append((entry.path, rel))
                        elif entry.is_file(follow_symlinks=False):
                            low = name.lower()
                            if low.endswith(".ini") and low not in {"d3dx.ini", "d3dx_user.ini"}:
                                rel = f"{rel_prefix}/{name}" if rel_prefix else name
                                found.append((rel, entry.path))
                    except OSError:
                        continue
        except OSError:
            continue
    found.sort(key=lambda item: item[0])
    for _rel, full_path in found:
        yield Path(full_path)


def load_sidecar(path: Path) -> dict[str, Any]:
    for name in ("mod.meta.json", "mod_info.json", "mod.yaml", "mod.yml"):
        candidate = path / name
        if candidate.is_file():
            text = read_text(candidate)
            if candidate.suffix == ".json":
                try:
                    data = json.loads(text)
                    return data if isinstance(data, dict) else {}
                except json.JSONDecodeError:
                    return {}
            data: dict[str, Any] = {}
            for line in text.splitlines():
                if ":" not in line or line.strip().startswith("#"):
                    continue
                k, v = line.split(":", 1)
                key = k.strip()
                val = v.strip().strip('"').strip("'")
                if not key:
                    continue
                if key in {"requires", "tags", "aliases"}:
                    data[key] = [x.strip() for x in val.strip("[]").split(",") if x.strip()]
                else:
                    data[key] = val
            return data
    return {}


# ── 只读探测（"有没有、列一层"也在接口层做：用例层只说要看什么）──────────────


def is_dir(path: Path) -> bool:
    """是不是目录（不存在 / 无权限 ⇒ False）。"""
    return Path(path).is_dir()


def is_file(path: Path) -> bool:
    """是不是文件（不存在 / 无权限 ⇒ False）。"""
    return Path(path).is_file()


def exists(path: Path) -> bool:
    """这个路径存不存在（文件或目录都算）。"""
    return Path(path).exists()


def subdirs(path: Path) -> list[Path]:
    """列**一层**子目录（名字排序；列不出来时照旧抛 OSError，由用例层决定）。"""
    return sorted(p for p in Path(path).iterdir() if p.is_dir())


def children(path: Path) -> list[Path]:
    """列**一层**全部子项（文件 + 目录，名字排序）。"""
    return sorted(Path(path).iterdir())


def glob_children(directory: Path, pattern: str) -> list[Path]:
    """按通配符列**一层**（例如 `*/EndfieldJiggle.ini`）；不递归。"""
    return sorted(Path(directory).glob(pattern))


def rel_path(path: Path, root: Path) -> str:
    """相对路径的**正斜杠**写法（补丁记录 / 动作清单里用同一套分隔符）。"""
    return Path(path).relative_to(Path(root)).as_posix()


# ── 用例层要的"整棵树"事实（一次遍历，避免领域层自己 rglob 到磁盘）────────────


def read_ini_texts(root: Path, *, limit: int, cap: int = 0, strict: bool = False) -> "str | None":
    """读前 *limit* 个 ini 的正文（按路径排序）拼成一段文本，供关键词判据使用。

    *cap* > 0 时累计超过它就停（大 Mod 不必全读）。单个文件读不到就跳过；
    整棵树列不出来时返回空串 —— 调用方的判据会因此判否，与拆包前"OSError ⇒ 否"一致。

    *strict* = 任何一次读取失败就返回 `None`（调用方按"判不出来"处理）：
    有的判据（`looks_like_assist`）拆包前是"一读不到就判否"，不能悄悄跳过那个文件。
    """
    try:
        files = sorted(Path(root).rglob("*.ini"))[:limit]
    except OSError:
        return ""
    texts: list[str] = []
    total = 0
    for ini in files:
        try:
            piece = ini.read_text(encoding="utf-8", errors="replace")
        except OSError:
            if strict:
                return None
            continue
        texts.append(piece)
        total += len(piece)
        if cap and total > cap:
            break
    return "".join(texts)


def scan_resource_kinds(root: Path) -> "tuple[bool, bool] | None":
    """整棵树里有没有**网格**与**贴图**资源：`(has_mesh, has_texture)`。

    发现网格就停（那是"在换模型"，已经能定案）；遍历失败返回 `None`，
    调用方据此判否（与拆包前"OSError ⇒ 不算贴图替换类"一致）。
    """
    has_mesh = False
    has_texture = False
    try:
        stack = [str(root)]
        while stack:
            current = stack.pop()
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            dot = entry.name.rfind(".")
                            if dot >= 0:
                                suffix = entry.name[dot:].lower()
                                if suffix in MESH_EXTS:
                                    return True, has_texture
                                if suffix in TEXTURE_EXTS:
                                    has_texture = True
                    except OSError:
                        continue
    except OSError:
        return None
    return has_mesh, has_texture


def is_within(root: Path, path: Path) -> bool:
    """这个路径是不是就在 `root` 里面（含相等）—— 判"是不是库内 Mod"用。"""
    from .. import fsutil

    return bool(fsutil.is_within(Path(root), Path(path)))


def library_conflict(library_root: Path, path: Path) -> bool:
    """这个路径是不是落在**用户的 Mod 库**里（库只读是硬红线）。"""
    from .. import fsutil

    return bool(fsutil.library_conflict(Path(library_root), Path(path)))


def environ_copy() -> dict[str, str]:
    """进程环境快照（领域不自己 `import os`，启动参数由领域拼）。"""
    return dict(os.environ)


# ── 写原语（用例层只经端口调用，不自己 open）─────────────────────────────────


def write_text(path: Path, text: str, *, newline: "str | None" = None) -> None:
    """整份写文本（父目录先建好）。*newline* 传 `""` 表示**不做换行转换**。"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if newline is None:
        target.write_text(text, encoding="utf-8")
    else:
        target.write_text(text, encoding="utf-8", newline=newline)


def write_bytes(path: Path, data: bytes) -> None:
    """整份写字节（父目录先建好）。"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def write_bytes_if_absent(path: Path, data: bytes) -> None:
    """**只在文件不存在时**写（热键补丁的备份靠它：第二次跑不能把原件冲掉）。"""
    target = Path(path)
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def make_dirs(path: Path) -> None:
    """建目录（含父级，已存在不报错）。"""
    Path(path).mkdir(parents=True, exist_ok=True)


def copy_tree(src: Path, dst: Path) -> None:
    """整棵目录复制（含元数据）。目标已存在时报错 —— 调用方要先自己判重。"""
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(Path(src), Path(dst))


def remove_tree(path: Path) -> None:
    """整棵目录删除。**调用方必须先过 `fsutil.library_conflict`**（库只读硬红线）。"""
    shutil.rmtree(Path(path))
