# SPDX-License-Identifier: AGPL-3.0-only
"""旧数据根自愈：程序目录被改名/搬走后，配置里那些「旧根的绝对路径」怎么改回相对路径。

用户在群里报的两种症状（2026-10-02）：「我把主路径改了文件名，然后他没识别出来」、
「又重新给我新建了一个空白文件」—— 前者是配置里留着旧根的绝对路径（设置页一直显示旧目录、
灰的又改不了），后者是 `ensure_dirs()` 顺着那些残留把一整条空目录树重建回旧位置。

判据必须**保守**：把「用户自定义、只是还没建出来」的目录当成残留改掉，会把配置改坏
（单测 `test_backup_dir_inside_library_is_refused` 正是这么抓到的）。三条判据从可靠到保守见
`relocate_stale_paths` 的说明。

2026-12-08 v2 重构 · 卡「配置与路径」：从 config.py 原样搬出，判断不变，IO 走端口。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...config_defaults import DATA_ROOT_RELATIVE_FIELDS
from ...config_paths import data_root_of, data_root_split


def _is_empty_shell(ports: Any, prefix: Path, limit: int = 200) -> bool:
    """`prefix` 是不是「一棵只有空目录、一个文件都没有」的壳。

    用途：判断某个疑似旧数据根是不是**被历史版本重建出来的空目录树** ——
    那种壳里不可能有用户数据，认定成残留是安全的。里面有任何一个文件就返回 False。
    """
    stack = [Path(prefix)]
    seen = 0
    while stack:
        current = stack.pop()
        found = ports.files.entries(current)
        if found is None:
            return False
        for entry, is_file, is_dir in found:
            seen += 1
            if seen > limit:
                return False        # 条目太多 = 像真目录，别当空壳
            if is_file:
                return False
            if is_dir:
                stack.append(entry)
    return True


def relocate_stale_paths(ports: Any, config: Any, config_path: Path) -> list[str]:
    """把配置里「旧数据根的绝对路径」改写回相对路径，返回改动说明（空 = 没改）。

    三条判据，从可靠到保守：
    ① **有旧数据根记录**（`cfg.data_root`，上次运行的路径）且与当前不同 → 落在旧根之下
       的绝对路径一律跟着走。这条与「旧目录是否还在」无关：哪怕用户只是把目录复制了一份，
       也不会继续用旧那份。
    ② **没有记录**（老配置第一次升级上来）→ 只对一个**已经不存在的**（或已被历史版本
       重建成空壳的）、**长得像数据根布局**（含 `runtime` / `library` / `mod-backup` /
       `assets` 段）、**且那截疑似数据根本身也已经不在用了的**绝对路径动手。
       在用的目录一律不碰 —— 那可能是用户故意指定的外部 XXMI / 外部 Mod 目录，
       或者只是「用户配了、还没建出来」的路径。
    ③ 同上，但「疑似数据根本身」是个**只有空目录的空壳**（被历史版本重建出来的）也算残留。
       ⚠️ 判据必须保守：把「用户自定义、只是还没建出来」的目录（例如刚填的 Mod 库路径）
       当成残留改掉，会把配置改坏 —— 单测 `test_backup_dir_inside_library_is_refused`
       正是这么抓到的。
    """
    base = Path(config_path).resolve().parent
    base_key = ports.environment.normcase(str(base))
    recorded = str(getattr(config, "data_root", "") or "").strip()
    old_root: Path | None = None
    if recorded:
        try:
            old_root = Path(recorded).expanduser()
        except (OSError, ValueError):
            old_root = None
    if old_root is not None and ports.environment.normcase(str(old_root)) == base_key:
        old_root = None                      # 数据根没变，不需要迁移

    changed: list[str] = []
    for name in DATA_ROOT_RELATIVE_FIELDS:
        raw = str(getattr(config, name, "") or "").strip()
        if not raw:
            continue
        value = Path(raw).expanduser()
        if not value.is_absolute():
            continue                     # 已经是相对路径 = 天然跟随数据根，不动
        relocated = ""
        if old_root is not None:
            try:
                relocated = value.resolve().relative_to(old_root.resolve()).as_posix()
            except (OSError, ValueError):
                relocated = ""
        if not relocated:
            try:
                exists = ports.files.exists(value)
            except OSError:
                continue
            tail, prefix = data_root_split(value)
            if not tail or prefix is None:
                continue
            try:
                if ports.files.exists(prefix) and not _is_empty_shell(ports, prefix):
                    continue         # 疑似数据根还在、而且里面还有东西 → 不是残留，别动
            except OSError:
                continue
            if exists and tail.split("/", 1)[0] not in ("runtime", "assets"):
                continue             # 已经存在的路径、又不是程序自己管的区域 → 保守不动
            relocated = tail
        if not relocated:
            continue
        setattr(config, name, relocated)
        changed.append(f"{name}: {raw} -> {relocated}")
    if changed:
        config.data_root = data_root_of(config_path)
    return changed

