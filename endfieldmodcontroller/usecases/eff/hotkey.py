# SPDX-License-Identifier: AGPL-3.0-only
"""EFF `plugin/eff.ini` 热键读写（纯文本变换，零 IO）。

上游 EFF（ssice-a/EFF）的全局设置位于 `<游戏目录>/plugin/eff.ini`，
其中 `[Hotkeys]` 段的 `gui=` 控制 EFF 菜单呼出键（默认 `INSERT`），
支持 `F1-F24`、字母、数字、`INSERT` 等以及 `Ctrl+F10` 这类组合键。
"""
from __future__ import annotations

import re

DEFAULT_EFF_HOTKEY = "INSERT"

_SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")
_GUI_KEY_RE = re.compile(r"^(\s*gui\s*=\s*)(.*)$", re.I)


def read_gui_hotkey(text: str) -> str:
    """从 `eff.ini` 文本里读取 `[Hotkeys] gui=` 的值；缺失返回空串。"""
    in_hotkeys = False
    for line in str(text or "").splitlines():
        sec = _SECTION_RE.match(line)
        if sec:
            in_hotkeys = sec.group(1).strip().lower() == "hotkeys"
            continue
        if not in_hotkeys:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith((";", "#")):
            continue
        match = _GUI_KEY_RE.match(line)
        if match:
            return match.group(2).strip()
    return ""


def apply_gui_hotkey(text: str, hotkey: str) -> str:
    """原地更新 `[Hotkeys] gui=`，保留原有注释、空行和其它配置项。"""
    value = str(hotkey or "").strip()
    raw = str(text or "")
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.splitlines()

    in_hotkeys = False
    found_section = False
    insert_at = -1
    updated = False

    out: list[str] = []
    for line in lines:
        sec = _SECTION_RE.match(line)
        if sec:
            if in_hotkeys and not updated:
                insert_at = len(out)
                updated = True
            in_hotkeys = sec.group(1).strip().lower() == "hotkeys"
            if in_hotkeys:
                found_section = True
            out.append(line)
            continue
        if in_hotkeys and not updated:
            stripped = line.strip()
            if stripped and not stripped.startswith((";", "#")):
                match = _GUI_KEY_RE.match(line)
                if match:
                    out.append(f"{match.group(1)}{value}")
                    updated = True
                    continue
        out.append(line)

    if found_section and insert_at >= 0:
        # 段内原本没有 gui=，插在下一节之前（空行前）
        pos = insert_at
        while pos > 0 and not out[pos - 1].strip():
            pos -= 1
        out.insert(pos, f"gui={value}")
    elif found_section and not updated:
        out.append(f"gui={value}")
    elif not found_section:
        if out and out[-1].strip():
            out.append("")
        out.append("[Hotkeys]")
        out.append(f"gui={value}")

    trailing = newline if raw.endswith(("\n", "\r")) or not raw else ""
    return newline.join(out) + trailing


__all__ = ["DEFAULT_EFF_HOTKEY", "apply_gui_hotkey", "read_gui_hotkey"]
