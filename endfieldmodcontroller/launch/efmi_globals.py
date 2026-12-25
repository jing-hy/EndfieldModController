# SPDX-License-Identifier: AGPL-3.0-only
"""EFMI d3dx.ini 的全局变量与早加载纠正。"""
from __future__ import annotations
import os
import re
from pathlib import Path
from typing import Iterable

from . import fs as _fs

def extract_global_keys(texts: Iterable[str]) -> set[str]:
    """纯函数：从若干份 ini 文本里抽出 `global $xxx` 声明的键（统一小写）。

    没有任何磁盘访问 —— 目录遍历与读文件在下面的壳里。
    """
    keys: set[str] = set()
    for text in texts:
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.lower().startswith("global "):
                match = re.search(r"\$[^=\s]+", stripped)
                keys.add(match.group(0).lower() if match else stripped.lower())
    return keys


def _efmi_core_global_keys(core_dir: Path | None) -> set[str]:
    """壳：遍历 core 目录的 ini 读成文本，判定交给 `extract_global_keys`。"""
    if core_dir is None or not core_dir.is_dir():
        return set()
    files: list[Path] = []
    stack = [str(core_dir)]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False) and entry.name.lower().endswith(".ini"):
                            files.append(Path(entry.path))
                    except OSError:
                        continue
        except OSError:
            continue
    texts: list[str] = []
    for candidate in files:
        try:
            texts.append(candidate.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
    return extract_global_keys(texts)

def ensure_efmi_library_globals(d3dx_ini: Path, library_root: Path, core_dir: Path | None = None) -> bool:
    """Copy global variable definitions from library-level d3dx.ini files.

    Some Endfield mod packs ship a base d3dx.ini that defines globals such as
    ``$costume_mods``.  Their mod ini files assume those globals exist, but
    EndfieldModController deliberately does not copy per-mod d3dx.ini files into Mods.
    Pull the declarations into the active d3dx.ini [Constants] section so the
    dependency works without replacing the whole EFMI config.

    Globals already owned by EFMI core (for example its own ``$version``) are
    deliberately skipped to avoid breaking EFMI's compatibility checks.
    """
    if not d3dx_ini.is_file() or not library_root.is_dir():
        return False
    declarations: dict[str, str] = {}
    candidates: list[Path] = []
    stack = [str(library_root)]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False) and entry.name.lower() == "d3dx.ini":
                            candidates.append(Path(entry.path))
                    except OSError:
                        continue
        except OSError:
            continue
    for candidate in candidates:
        try:
            lines = candidate.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            stripped = line.strip()
            if not stripped.lower().startswith("global "):
                continue
            match = re.search(r"\$[^=\s]+", stripped)
            key = match.group(0).lower() if match else stripped.lower()
            declarations.setdefault(key, stripped)
    reserved = _efmi_core_global_keys(core_dir)
    declarations = {key: value for key, value in declarations.items() if key not in reserved}
    if not declarations:
        # Still remove an old generated block if it exists.
        pass

    lines = d3dx_ini.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[str] = []
    skipping = False
    for line in lines:
        marker = line.strip().lower()
        if marker == "; endfieldmodcontroller library globals begin":
            skipping = True
            continue
        if marker == "; endfieldmodcontroller library globals end":
            skipping = False
            continue
        if not skipping:
            out.append(line)

    try:
        index = next(i for i, line in enumerate(out) if line.strip().lower() == "[constants]")
    except StopIteration:
        return False

    existing = set()
    for line in out:
        stripped = line.strip()
        if stripped.lower().startswith("global "):
            match = re.search(r"\$[^=\s]+", stripped)
            existing.add(match.group(0).lower() if match else stripped.lower())
    missing = [value for key, value in declarations.items() if key not in existing]
    if not missing:
        _fs._write_ini_atomic(d3dx_ini, chr(10).join(out) + chr(10))
        return bool(not skipping or out)
    block = ["; EndfieldModController library globals begin", *missing, "; EndfieldModController library globals end"]
    out[index + 1:index + 1] = block
    _fs._write_ini_atomic(d3dx_ini, chr(10).join(out) + chr(10))
    return True


def ensure_efmi_early_includes(d3dx_ini: Path) -> bool:
    """Load [Include]/Mods during EFMI init instead of waiting for the first frame.

    EFMI 1.3.x defaults to ``skip_early_includes_load=1`` with a zero-second
    delayed reload.  In Endfield that delayed reload may not fire before the
    player checks the character, so mods appear "not loaded" even though EFMI
    initialized.  Force the original 3DMigoto behavior instead.
    """
    if not d3dx_ini.is_file():
        return False
    lines = d3dx_ini.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[str] = []
    in_system = False
    found_skip = False
    found_delay = False
    changed = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_system = stripped.lower() == "[system]"
        if in_system and stripped.lower().startswith("skip_early_includes_load") and "=" in stripped:
            if stripped != "skip_early_includes_load = 0":
                out.append("skip_early_includes_load = 0")
                changed = True
            else:
                out.append(line)
            found_skip = True
            continue
        if in_system and stripped.lower().startswith("config_initialization_delay") and "=" in stripped:
            if stripped != "config_initialization_delay = -1":
                out.append("config_initialization_delay = -1")
                changed = True
            else:
                out.append(line)
            found_delay = True
            continue
        out.append(line)
    if not found_skip or not found_delay:
        try:
            index = next(i for i, line in enumerate(out) if line.strip().lower() == "[system]")
        except StopIteration:
            return changed
        insert_at = index + 1
        if not found_delay:
            out.insert(insert_at, "config_initialization_delay = -1")
            changed = True
        if not found_skip:
            out.insert(insert_at, "skip_early_includes_load = 0")
            changed = True
    # ★ 2026-10-01【按键全无反应的真正根源，读源码定案】：
    #   `[Key*]` 段**必须走显式 include** 才会被注册。
    #   源码 `IniHandler.cpp` 的初始化顺序是：
    #       ParseConstantsSection();        // [Constants]（命令列表）
    #       RegisterPresetKeyBindings();    // ← [Key*] **只在这一刻**从当前 ini_sections 里注册
    #       ParseCommandList(L"Present");   // [Present]（命令列表）
    #   而 `[Constants]` / `[Present]` 是**命令列表** —— 晚一点进也照样生效；
    #   `[Key*]` 却只被取一次 —— 所以**通过 `include_recursive = Mods` 递归进来的段赶不上那一刻**
    #   （EFMI 的 `skip_early_includes_load` 会把递归 include 推后），
    #   于是表现为"**Mod 外观能生效、面板按键一个都不触发**"，且 ini 文本完全正常。
    #   对照：EFMI 自带的 `KeyBindings.ini` 能正常工作，正是因为它走的是**显式 `include =`**。
    #   这里在 `[Include]` 段里补一条显式 include（放在 `include_recursive` 之前）。
    include_marker = "mods\\mc_controller\\controller.ini"
    already = any(include_marker in line.lower() and line.strip().lower().startswith("include")
                  for line in out)
    if not already and any(line.strip().lower().startswith("include_recursive")
                           for line in out):
        insert_at = next(i for i, line in enumerate(out)
                         if line.strip().lower().startswith("include_recursive"))
        out.insert(insert_at, "; MC: [Key*] 段必须显式 include 才会被注册（见 launcher.ensure_efmi_early_includes）")
        out.insert(insert_at + 1, "include = Mods\\MC_Controller\\controller.ini")
        changed = True

    if changed:
        _fs._write_ini_atomic(d3dx_ini, chr(10).join(out) + chr(10))
    return changed


def enable_efmi_debug_logging(d3dx_ini: Path) -> bool:
    """Set a light EFMI/3DMigoto log profile: calls on, per-frame debug off.

    ``debug=1`` logs every API call and is frequently unbuffered, which can
    drop Endfield to single-digit FPS.  Keep only calls/input logging so the
    log stays useful without throttling the game.
    """
    if not d3dx_ini.is_file():
        return False
    lines = d3dx_ini.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[str] = []
    in_logging = False
    changed = False
    wanted = {"calls": "1", "input": "1", "debug": "0", "unbuffered": "0"}
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_logging = stripped.lower() == "[logging]"
            out.append(line)
            continue
        if in_logging and "=" in stripped:
            key = stripped.split("=", 1)[0].strip().lower()
            if key in wanted:
                out.append(f"{key} = {wanted[key]}")
                changed = True
                continue
        out.append(line)
    if changed:
        # Drop the run of empty continuation lines that some older packaging
        # steps inserted; the parser ignores them, but they make d3dx.ini huge.
        cleaned = [line for line in out if line.strip()]
        _fs._write_ini_atomic(d3dx_ini, chr(10).join(cleaned) + chr(10))
    return changed
