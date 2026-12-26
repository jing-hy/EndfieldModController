# SPDX-License-Identifier: AGPL-3.0-only
"""热键分配与还原：把 Mod 自带的 `[Key*]` 统一改绑到一个**没人按的键**。

产品语义（用户原话）：「**你只要绑同一个没人按的就行**」——
* 解锁入口是面板（F13..F24 内部通道），与 Mod 的 `[Key*]` 段无关 ⇒ 锁键不影响面板；
* 锁键正好治"多个 Mod 抢同一个真实键"（莱万汀 6 个部件都绑 `→`、佩丽卡绑 `←`）。

⚠️ 那个键**必须是面板协议里永远不发的键**：F24 是提交键、F13..F22 是数字位，
所以只能是 `LOCKED_MOD_HOTKEY = VK_F23`。改面板协议时**必须同步复核这里**。

判断（改哪些文件、绑哪个键、备份写不写）在本模块；按行改写的纯文本原语与写盘走端口。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Sequence

from ...mods.constants import LOCKED_MOD_HOTKEY
from ...mods.ini_parse import _KEY_RE, split_ini
from ...mods.text import stable_id
from .models import PatchRecord
from .ports import Ports

_MOUSE_BUTTON_TOKENS = frozenset({
    "lbutton", "rbutton", "mbutton", "xbutton1", "xbutton2",
    "vk_lbutton", "vk_rbutton", "vk_mbutton", "vk_xbutton1", "vk_xbutton2",
    "mouse1", "mouse2", "mouse3", "mouse4", "mouse5",
})


def _is_mouse_button_key_line(line: str) -> bool:
    """`key = ...` 右侧是否包含鼠标按键（如左键/右键/中键/侧键）。"""
    if "=" not in line:
        return False
    value = line.split("=", 1)[1].split(";", 1)[0].strip().lower()
    if not value:
        return False
    tokens = re.split(r"[\s+]+", value)
    return any(tok in _MOUSE_BUTTON_TOKENS for tok in tokens)


def hotkey_for_mod(mod_id: str) -> str:
    """Mod 被锁后统一绑定的键（所有 Mod 相同：它是"没人按的键"）。"""
    return LOCKED_MOD_HOTKEY


def patch_mod_hotkeys(
    ports: Ports,
    mod_dir: Path,
    backup_root: Path | None = None,
    mod_id: str | None = None,
    key_allocator: "Callable[[str], str] | None" = None,
) -> list[PatchRecord]:
    """Rebind original mod hotkeys to a harmless unused key.

    Keeping the [Key...] sections valid avoids the 3DMigoto Missing Key=
    warnings, while binding them to VK_F24 prevents the original mod hotkeys
    from firing.  The controller writes the state variables directly.
    """
    mod_dir = mod_dir.resolve()
    mod_id = mod_id or stable_id(str(mod_dir), mod_dir.name)
    records: list[PatchRecord] = []
    # ⚠️ **统一绑 `LOCKED_MOD_HOTKEY`（F23）**：目的是"锁住 Mod 自带热键"，
    # 所有 Mod 绑**同一个**没人按的键即可（用户 2026-10-03 明确：
    # 「你只要绑同一个没人按的就行」）。
    # 原来的 bug 是那个键误选成 F24 = 面板协议的**提交键** ⇒ 一提交所有 Mod 齐动。
    # 键由调用方**按动作段顺序分配**（保证全局唯一，见 `assign_hotkeys`）；
    # 没传就退回按 mod_id 派生（单 Mod 单独打补丁的场景）。
    _assigned = key_allocator or (lambda _n: hotkey_for_mod(mod_id))
    for ini_path in ports.ini.list_files(mod_dir):
        original = ports.ini.read_text(ini_path)
        lines = original.splitlines()
        _, sections = split_ini(original)
        key_line_indexes: set[int] = set()
        for sec in sections:
            for idx in range(sec.start_line, sec.end_line):
                line = lines[idx]
                if _KEY_RE.match(line) and not _is_mouse_button_key_line(line):
                    key_line_indexes.add(idx)
        patched, changed = ports.patches.rewrite_key_lines(
            original, key_line_indexes, _assigned)
        if not changed:
            continue
        records.append(PatchRecord(
            mod_id=mod_id,
            original_text=original,
            patched_text=patched,
            rel_path=ports.files.rel_path(ini_path, mod_dir),
        ))
        ports.files.write_bytes(ini_path, patched.encode("utf-8"))
        if backup_root is not None:
            backup_file = backup_root / mod_id / ports.files.rel_path(ini_path, mod_dir)
            # **只在第一次写备份**：第二次运行时 original 已经是上一次 patch 过的
            # 内容，无条件覆盖会把"真正的原始热键配置"冲掉，之后再也回不去
            # （2026-10-01 修）。
            ports.files.write_bytes_if_absent(backup_file, original.encode("utf-8"))
    return records


def restore_mod_hotkeys(ports: Ports, mod_dir: Path, records: Sequence[PatchRecord]) -> None:
    mod_dir = mod_dir.resolve()
    for record in records:
        target = mod_dir / Path(record.rel_path)
        ports.files.write_bytes(target, record.original_text.encode("utf-8"))

