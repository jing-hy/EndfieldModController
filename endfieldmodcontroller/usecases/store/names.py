# SPDX-License-Identifier: AGPL-3.0-only
"""香蕉网的英文角色名 → **中文显示名**，以及"认不出来就原样返回"的判据。

用户 2026-10-07：「角色列表我需要中文」。查的表**直接复用** `core.character_alias_pairs()` ——
那是下载入库时识别角色用的同一份表（`characters.json` 的 name/codename/aliases，别名里还带拼音）。
自己再解析一遍 `characters.json` 就等于养第二份真相，两边迟早对不上。

⚠️ 括号后缀要单独处理：香蕉网把男女管理员拆成两个分类（`Endministrator (F)` / `(M)`），
而我们的表里只有一个「管理员」—— 直接归一化会匹配不上（实测 32 个里正好差这两个）。
"""
from __future__ import annotations

import re
from typing import Any, Callable

#: 英文别名 → 中文官方名 的查表缓存（连同它的来源一起记，免得换了注入对象还吃旧表）。
_CHARACTER_CACHE: tuple[Any, dict[str, str]] | None = None


def _norm_name(value: Any) -> str:
    """归一化到"只有小写字母数字"，用来做跨来源的名字比对（空格/连字符/点都不算）。"""
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def _character_table(ports: Any) -> dict[str, str]:
    """建表（首个调用时；换了 `ports.aliases` 实现就重建 —— 测试注入假端口时才不会吃旧表）。"""
    global _CHARACTER_CACHE

    source = ports.aliases
    if _CHARACTER_CACHE is None or _CHARACTER_CACHE[0] is not source:
        table: dict[str, str] = {}
        for alias, canonical in source.character_pairs():
            key = _norm_name(alias)
            if key:
                table.setdefault(key, canonical)
        _CHARACTER_CACHE = (source, table)
    return _CHARACTER_CACHE[1]


def chinese_character(ports: Any, name: str) -> str:
    """香蕉网的英文角色名 → 中文显示名。

    **对不上就原样返回**：宁可显示英文，也不猜 —— 猜错会让人以为筛选器坏了。
    """
    text = str(name or "").strip()
    if not text:
        return ""
    suffix = ""
    match = re.search(r"\(([^)]*)\)", text)
    if match:
        suffix = match.group(1).strip().upper()
        text = f"{text[:match.start()]} {text[match.end():]}".strip()
    zh = _character_table(ports).get(_norm_name(text))
    if not zh:
        return str(name)
    if suffix in ("F", "M"):
        gender = "女" if suffix == "F" else "男"
        # 表里已经把管理员拆成「男管理员 / 女管理员」两个角色 ⇒ 按香蕉网的 (F)/(M) 定，
        # 不要再拼一遍性别。2026-11-29 现场：卡片显示「男管理员（女）」—— 裸
        # `endministrator` 当时在别名表里男女各一条，`_character_table()` 的 setdefault
        # 取到了男的那条（core 侧已修成唯一归属，这里再按后缀把它纠正回正确的性别）。
        zh = f"{gender}管理员" if zh in ("男管理员", "女管理员") else f"{zh}（{gender}）"
    return zh


def resolver(ports: Any) -> Callable[[str], str]:
    """给 `records.normalize()` 用的注入式角色名解析（一次请求内复用同一份表）。"""
    return lambda name: chinese_character(ports, name)
