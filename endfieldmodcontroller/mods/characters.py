# SPDX-License-Identifier: AGPL-3.0-only
"""角色数据：内置别名表 + `characters.json`（官网同步版）的读取与整形。

**数据与缓存都在这一个模块里**：`set_characters_override()` 换表时清的就是这里的
缓存 —— 拆开就会重演"换了表、缓存还是旧的"这类 bug。匹配判断在
`usecases/library/characters.py`（纯函数，本模块只喂数据）。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .constants import CHARACTER_ALIASES, LEGACY_CHARACTER_NAMES
from .text import compact_text

CHARACTERS_JSON = Path(__file__).parents[1] / "characters.json"


# 运行时更新的角色表（`<数据根>\runtime\_state\characters.json`，由 character_sync 从官网
# 同步）。存在就优先用它 —— exe 是 onefile，包内那份解压在临时目录里，写不进去也不持久。
CHARACTERS_OVERRIDE: Path | None = None


_CHARACTER_ALIAS_CACHE: list[tuple[str, tuple[str, ...]]] | None = None
#: 上面这份缓存是**按哪张表**算出来的（`CHARACTERS_OVERRIDE` 或随包 `characters.json`）。
#: 缓存可能被外部赋值（测试打桩、门面转发）成另一张表算出来的列表 —— 只要这里对不上，
#: 下一次调用就重算，别让一张表的别名表一直顶着另一张表用。
_CHARACTER_ALIAS_SOURCE: Path | None = None


def fold_legacy_names(items: list[Any]) -> list[Any]:
    """把角色表里的**旧名条目合成一条现名**（男管理员 / 女管理员 → 管理员）。

    随包表、运行时表、官网同步结果里都可能还带着拆开的两条：别名取并集、头像取女管理员那张
    （没有就取别的）、位置留在第一条出现的地方。没有旧名条目时原样返回（不动顺序）。
    """
    legacy_targets = set(LEGACY_CHARACTER_NAMES.values())

    def _target(item: Any) -> str:
        name = str(item.get("name") or "").strip() if isinstance(item, dict) else ""
        return LEGACY_CHARACTER_NAMES.get(name, name if name in legacy_targets else "")

    def _has_legacy(item: Any) -> bool:
        name = str(item.get("name") or "").strip() if isinstance(item, dict) else ""
        return name in LEGACY_CHARACTER_NAMES

    if not any(_has_legacy(item) for item in items):
        return list(items)

    out: list[Any] = []
    groups: dict[str, list[dict[str, Any]]] = {}
    slots: dict[str, int] = {}
    for item in items:
        target = _target(item)
        if not target:
            out.append(item)
            continue
        if target not in groups:
            groups[target] = []
            slots[target] = len(out)
            out.append(None)
        groups[target].append(item)
    for target, members in groups.items():
        # 女管理员（默认外观）排前面：头像 / key 优先用它的。
        members = sorted(members, key=lambda m: 0 if "女" in str(m.get("name") or "") else 1)
        aliases: list[str] = [target]
        for member in members:
            aliases.append(str(member.get("name") or "").strip())
            aliases.extend(str(a).strip() for a in (member.get("aliases") or []))
        seen: set[str] = set()
        unique = [a for a in aliases if a and not (a.lower() in seen or seen.add(a.lower()))]
        merged = {k: v for k, v in members[0].items() if k not in ("name", "aliases")}
        for field in ("codename", "key", "avatar"):
            merged[field] = next(
                (str(m.get(field) or "").strip() for m in members if str(m.get(field) or "").strip()), "")
        out[slots[target]] = {"name": target, **merged, "aliases": unique}
    return out


def set_characters_override(path: Path | None) -> None:
    """切换"更新版角色表"的位置并清缓存（character_sync 与 api 启动时各调一次）。"""
    global CHARACTERS_OVERRIDE, _CHARACTER_ALIAS_CACHE, _COMPACT_ALIAS_CACHE
    global _CHARACTER_ALIAS_SOURCE, _COMPACT_ALIAS_SOURCE
    CHARACTERS_OVERRIDE = Path(path) if path else None
    _CHARACTER_ALIAS_CACHE = None
    _COMPACT_ALIAS_CACHE = None
    _CHARACTER_ALIAS_SOURCE = None
    _COMPACT_ALIAS_SOURCE = None


def current_table() -> Path:
    """当前该读哪张表：有可用的 override 用它，否则用随包 `characters.json`。"""
    override = CHARACTERS_OVERRIDE
    if override and override.is_file():
        return Path(override)
    return CHARACTERS_JSON


def load_character_aliases() -> list[tuple[str, tuple[str, ...]]]:
    """载入角色别名表，返回 ``[(canonical, (alias, ...)), ...]``。

    用户需求（原话）：「你找一下现在终末地全角色名，新加的 mod 要能自动匹配角色名」。
    完整数据放在同目录的 ``characters.json``（抓自官网干员情报页，33 位干员，含官网
    英文代号 codename 与美术 key）。Mod 作者通常用 codename 命名（如 ``estella``、
    ``laevatain``），所以 codename 必须进别名表。
    """
    global _CHARACTER_ALIAS_CACHE, _CHARACTER_ALIAS_SOURCE
    source = current_table()
    if _CHARACTER_ALIAS_CACHE is not None and _CHARACTER_ALIAS_SOURCE == source:
        return _CHARACTER_ALIAS_CACHE

    entries: list[tuple[str, tuple[str, ...]]] = []
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
        # ⓪ 旧表里拆开的男/女管理员先合成一条「管理员」（同一个角色，只认一个名字）。
        items = fold_legacy_names(list(payload.get("characters", [])))
        # ① **明确写给这个角色的**别名先收：名字、key、表里的 aliases。
        claimed: set[str] = set()
        staged: list[tuple[str, list[str], str]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            if not name:
                continue
            aliases: list[str] = [name]
            key = str(item.get("key") or "").strip()
            if key:
                aliases.append(key)
            aliases.extend(str(a).strip() for a in item.get("aliases", []) if str(a).strip())
            aliases = list(dict.fromkeys(aliases))
            claimed.update(alias.lower() for alias in aliases)
            staged.append((name, aliases, str(item.get("codename") or "").strip()))
        # ② codename 后补，**不抢已被占用的写法**（两个角色共用同一个 codename 时，
        #    后到的那个自动让出，免得一个名字同时命中两个角色）。
        for name, aliases, codename in staged:
            if codename and codename.lower() not in claimed:
                aliases.append(codename)
                claimed.add(codename.lower())
            # 去重但保持顺序（长别名优先在匹配时另行排序）
            entries.append((name, tuple(dict.fromkeys(aliases))))
    except (OSError, json.JSONDecodeError, AttributeError, TypeError):
        entries = []

    _CHARACTER_ALIAS_CACHE = entries or CHARACTER_ALIASES
    _CHARACTER_ALIAS_SOURCE = source
    return _CHARACTER_ALIAS_CACHE


def character_alias_pairs() -> list[tuple[str, str]]:
    """返回 ``[(alias_lower, canonical), ...]``，按别名长度**降序**。"""
    pairs = [
        (alias.lower(), canonical)
        for canonical, aliases in load_character_aliases()
        for alias in aliases
        if alias
    ]
    return sorted(pairs, key=lambda item: -len(item[0]))


_COMPACT_ALIAS_CACHE: list[tuple[str, str]] | None = None
#: 紧凑版缓存对应的来源表（同上，用来在换表 / 被外部污染时自愈）。
_COMPACT_ALIAS_SOURCE: Path | None = None


def compact_alias_pairs() -> list[tuple[str, str]]:
    """``character_alias_pairs()`` 的紧凑版：别名同样折叠，按长度降序。

    ⚠️ **去重键是 `(折叠别名, 角色)`，不是"折叠别名"**（2026-12-10 修，真实回归）：
    两个角色若共享别名，只按折叠值去重就是"先到先得"，真歧义被吞掉。
    保留两份 ⇒ `_match_in` 看到同一位置两个角色 ⇒ 判
    `low`、把候选交给用户选（产品语义：「如果不确定就弹窗让用户选择」）。
    """
    global _COMPACT_ALIAS_CACHE, _COMPACT_ALIAS_SOURCE
    source = current_table()
    if _COMPACT_ALIAS_CACHE is not None and _COMPACT_ALIAS_SOURCE == source:
        return _COMPACT_ALIAS_CACHE
    seen: set[tuple[str, str]] = set()
    pairs: list[tuple[str, str]] = []
    for alias, canonical in character_alias_pairs():
        folded = compact_text(alias)
        key = (folded, canonical)
        if not folded or key in seen:
            continue
        seen.add(key)
        pairs.append((folded, canonical))
    _COMPACT_ALIAS_CACHE = sorted(pairs, key=lambda item: -len(item[0]))
    _COMPACT_ALIAS_SOURCE = source
    return _COMPACT_ALIAS_CACHE

