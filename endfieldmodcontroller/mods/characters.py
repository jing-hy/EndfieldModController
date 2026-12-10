# SPDX-License-Identifier: AGPL-3.0-only
"""角色数据：内置别名表 + `characters.json`（官网同步版）的读取与整形。

**数据与缓存都在这一个模块里**：`set_characters_override()` 换表时清的就是这里的
缓存 —— 拆开就会重演"换了表、缓存还是旧的"这类 bug。匹配判断在
`usecases/library/characters.py`（纯函数，本模块只喂数据）。
"""
from __future__ import annotations

import json
from pathlib import Path

from .constants import CHARACTER_ALIASES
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
        # ① **明确写给这个角色的**别名先收：名字、key（`endministrator1/2`）、表里的 aliases。
        claimed: set[str] = set()
        staged: list[tuple[str, list[str], str]] = []
        for item in payload.get("characters", []):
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
        # ② codename 后补，**不抢已被占用的写法**：官网把男女管理员都写成
        #    `Endministrator`，这条对两者没有区分力。原先两条都收 ⇒ 名字里一出现
        #    `endministrator` 就同时命中男女管理员、置信度永远是 low
        #    （商城下载的 `Skins / Operators / Endministrator (F)` 明明带着角色，却认不出来）。
        #    裸 `endministrator` 已经在女管理员的表内别名里 ⇒ 男管理员这条自动让出。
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
    官网同步版 `characters.json` 里男女管理员**共享别名**（男也带 `Endministrator` /
    `endministrator2`，女也带），折叠后完全一样。只按折叠值去重就是"先到先得"——
    男管理员排在前面，于是 `endministrator` 被折叠匹配判成`男管理员`（high 置信），
    真歧义被吞掉、性别判反。保留两份 ⇒ `_match_in` 看到同一位置两个角色 ⇒ 判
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

