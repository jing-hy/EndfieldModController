# SPDX-License-Identifier: AGPL-3.0-only
"""热键字符串 ⇄ (mods, vk)：**纯解析，零 IO**。

`MOD_*` 的数值是 Win32 的位掩码（RegisterHotKey 用），`VK_NAMES` 只覆盖功能键 ——
字母/数字按 `ord()` 处理，其余（媒体键之类）解析不了就返回 None，让调用方走备用组合。
"""
from __future__ import annotations

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

_VK_NAMES = {"F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73, "F5": 0x74, "F6": 0x75,
             "F7": 0x76, "F8": 0x77, "F9": 0x78, "F10": 0x79, "F11": 0x7A, "F12": 0x7B,
             "F13": 0x7C, "F14": 0x7D, "F15": 0x7E, "F16": 0x7F, "F17": 0x80, "F18": 0x81,
             "F19": 0x82, "F20": 0x83, "F21": 0x84, "F22": 0x85, "F23": 0x86, "F24": 0x87,
             "INSERT": 0x2D, "DELETE": 0x2E, "HOME": 0x24, "END": 0x23,
             "PAGEUP": 0x21, "PAGEDOWN": 0x22}

_VK_ALIASES = {"INS": "INSERT", "DEL": "DELETE", "PGUP": "PAGEUP", "PGDN": "PAGEDOWN"}

DEFAULT_HOTKEY = "Ctrl+Alt+F9"
FALLBACK_HOTKEY = "Ctrl+Alt+F8"


def parse_hotkey(text: str) -> tuple[int, int] | None:
    """`"Ctrl+Alt+F9"` → `(mods, vk)`；解析不了返回 None（调用方走备用组合，不静默）。"""
    if not text:
        return None
    parts = [part.strip() for part in str(text).split("+") if part.strip()]
    if not parts:
        return None
    mods = 0
    vk = None
    for part in parts:
        upper = _VK_ALIASES.get(part.upper(), part.upper())
        if upper in {"CTRL", "CONTROL"}:
            mods |= MOD_CONTROL
        elif upper == "ALT":
            mods |= MOD_ALT
        elif upper == "SHIFT":
            mods |= MOD_SHIFT
        elif upper in {"WIN", "SUPER", "META"}:
            mods |= MOD_WIN
        elif upper in _VK_NAMES:
            if vk is not None:
                return None
            vk = _VK_NAMES[upper]
        elif len(upper) == 1 and (upper.isalpha() or upper.isdigit()):
            if vk is not None:
                return None
            vk = ord(upper)
        else:
            return None
    if vk is None:
        return None
    return mods, vk


def format_hotkey(mods: int, vk: int) -> str:
    """把 (mods, vk) 还原成人读文本，用于日志与界面回显。"""
    names: list[str] = []
    if mods & MOD_CONTROL:
        names.append("Ctrl")
    if mods & MOD_ALT:
        names.append("Alt")
    if mods & MOD_SHIFT:
        names.append("Shift")
    if mods & MOD_WIN:
        names.append("Win")
    for name, code in _VK_NAMES.items():
        if code == vk:
            names.append(name)
            return "+".join(names)
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        names.append(chr(vk))
        return "+".join(names)
    names.append(f"VK{vk:02X}")
    return "+".join(names)


def canonical_hotkey(text: str) -> str:
    """规范化热键用于显示与冲突比对；非法值返回空串。"""
    parsed = parse_hotkey(text)
    if parsed is None:
        return ""
    return format_hotkey(*parsed)


def candidates(text: str) -> list[tuple[str, tuple[int, int]]]:
    """要依次尝试的热键组合：用户配置 → 默认 → 备用（同名去重、解析不了的丢掉）。

    返回 `[(原文, (mods, vk)), ...]`；空列表 = 配置写坏了，一个都试不了。
    """
    out: list[tuple[str, tuple[int, int]]] = []
    seen: set[str] = set()
    for item in (text, DEFAULT_HOTKEY, FALLBACK_HOTKEY):
        if not item or item in seen:
            continue
        seen.add(item)
        parsed = parse_hotkey(item)
        if parsed is not None:
            out.append((item, parsed))
    return out
