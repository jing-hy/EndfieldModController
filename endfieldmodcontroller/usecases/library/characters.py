# SPDX-License-Identifier: AGPL-3.0-only
"""角色识别：目录名/元数据 → 官方中文名 + **置信度**。

两条产品语义（用户原话）在这里落地：
* 「**如果不确定就弹窗让用户选择**」⇒ `match_character_detail` 返回
  `high / low / none` 与候选列表，界面据此决定弹不弹；
* 「**对没法完全确定归属的 Mod 进行预识别**」⇒ `guess`：按"相关字数最多"猜一个，
  **只用于预选/预填，不抬高置信度**（卡片上的黄字照旧显示）。

纯函数：别名表由端口 `characters` 提供（`mods/characters.py` 负责读表与清缓存），
本模块只做匹配与排序。
"""
from __future__ import annotations

from typing import Any, Sequence

from ...mods.constants import CHARACTER_CONFLICT_MERGE, LEADING_NAME_LIMIT, _GENDER_SUFFIX_RE
from ...mods.text import compact_text
from .ports import Ports

def match_character(ports: Ports, haystack: str) -> str:
    """从目录名/元数据里判断属于哪个角色，返回官方中文名（无匹配返回空串）。

    规则：**出现位置靠前的优先；同一位置再比别名长度**（长的更具体）。

    2026-09-27 修正：原先只按别名长度降序取第一个命中的，结果
    「萤石去紧身衣+z键尾巴萤石去除紧身衣去尾巴（会和黎风、伊冯等角色有贴图错误）」
    被判成了「伊冯」—— 因为「萤石」和「伊冯」都是 2 字，而括号里的**说明文字**
    里出现的其它角色名被当成了主体。角色名几乎总在名称开头，所以位置优先更贴合实际。

    需要置信度（用于"不确定就弹窗让用户选"）请用 :func:`match_character_detail`。
    """
    return match_character_detail(ports, haystack)["character"]


def match_character_detail(ports: Ports, haystack: str) -> dict[str, Any]:
    """角色匹配 + **置信度**，供「不确定就弹窗让用户选择」使用。

    用户需求（原话）：「如果不确定就弹窗让用户选择」。

    返回::

        {
          "character": "埃特拉",           # 高置信时的判定；不确定时为空串
          "confidence": "high" | "low" | "none",
          "candidates": ["萤石", "伊冯"],   # 不确定时给用户挑的候选，按可能性排序
        }

    判定规则：

    * 没有任何角色名出现 → ``none``；
    * 只出现一个角色名且位于名称靠前处（``<= LEADING_NAME_LIMIT``）→ ``high``；
    * 只出现一个角色名但位置很靠后 → ``low``（很可能是括号/说明文字里的路人名）；
    * 出现多个角色名：第一个明显早于第二个（间隔 > 名字长度 + 余量）→ ``high``；
      否则视为分不清主次 → ``low`` 并把候选全部列出，交用户决定。

    2026-10-01（用户要求「**中文拼音也要自动识别**」）：先按**原样**匹配一遍（保持既有
    判定不变），没得到高置信时再用 :func:`compact_text` 折叠后的串匹配一遍 ——
    这样 `ZhuangFangyi`、`zhuang_fang_yi`、`zhuang-fangyi` 这类拼音写法都能认出来。

    返回里另有 ``guess``：**预识别**角色（见 :func:`guess_character`）—— 说不清归属时
    给用户一个预选，但 ``confidence`` 不变（界面上仍显示黄字"无法确认归属"）。
    """
    text = str(haystack or "")
    pairs = ports.characters.alias_pairs()
    compact_pairs = ports.characters.compact_pairs()
    if "男管理" in text:
        # 「男管理员」里含有「管理员」，而「管理员」是女管理员的别名 ⇒ 直接匹配会变成
        # "两个角色都出现"（low）。明确写了男管理员时，先把女性向的裸名去掉再匹配。
        pairs = [(alias, canonical) for alias, canonical in pairs
                 if not (canonical == "女管理员" and alias == "管理员")]
        compact_pairs = [(alias, canonical) for alias, canonical in compact_pairs
                         if not (canonical == "女管理员" and alias == "管理员")]
    plain = _match_in(text.lower(), pairs)
    if plain["confidence"] == "high":
        return _apply_gender_suffix({**plain, "guess": plain["character"]}, text)

    compact = _match_in(compact_text(text), compact_pairs)
    if compact["confidence"] == "high":
        return _apply_gender_suffix({**compact, "guess": compact["character"]}, text)

    guess = guess_character(ports, text)
    if plain["confidence"] == "low" or compact["confidence"] == "low":
        merged = list(dict.fromkeys(list(plain["candidates"]) + list(compact["candidates"])))
        return _apply_gender_suffix(
            {"character": "", "confidence": "low", "candidates": merged, "guess": guess}, text)
    return _apply_gender_suffix(
        {"character": "", "confidence": "none", "candidates": [], "guess": guess}, text)


def _apply_gender_suffix(result: dict[str, Any], haystack: str) -> dict[str, Any]:
    """按名字里的 `(F)` / `(M)` 换到对应的男女外观。

    2026-11-29 现场：香蕉网把分类写成 `Endministrator (M)`，而别名表里裸
    `endministrator` 归女管理员 ⇒ **男管理员的包会被认成女管理员**。这里只对
    `CHARACTER_CONFLICT_MERGE` 登记过的"同一角色、不同外观"生效（目前只有管理员），
    其它角色完全不受影响 —— 它们的括号后缀是投稿备注，不代表性别。
    """
    match = _GENDER_SUFFIX_RE.search(str(haystack or ""))
    if not match:
        return result
    wanted = "女" if match.group(1).upper() == "F" else "男"

    def switch(name: str) -> str:
        group = CHARACTER_CONFLICT_MERGE.get(name)
        if not group:
            return name
        for candidate, merged in CHARACTER_CONFLICT_MERGE.items():
            if merged == group and wanted in candidate:
                return candidate
        return name

    candidates = [switch(name) for name in (result.get("candidates") or [])]
    return {
        **result,
        "character": switch(str(result.get("character") or "")),
        "candidates": list(dict.fromkeys(candidates)),
        "guess": switch(str(result.get("guess") or "")),
    }


def _match_in(text: str, pairs: Sequence[tuple[str, str]]) -> dict[str, Any]:
    """在 ``text`` 上跑一遍"位置靠前优先"的匹配（``pairs`` 已按长度降序）。

    2026-11-29 补一条：**同一起点上，更长的别名压过短的**。
    `Endministrator2`（男管理员）里必然含 `endministrator`（女管理员），
    不剔除就会同时命中男女两条 ⇒ 置信度永远 low、猜出来还可能是另一个性别。
    长别名是更具体的写法，同一起点就说明它才是这个名字的主体。
    """
    hits: dict[str, tuple[int, int]] = {}      # canonical -> (最早位置, 该处的别名长度)
    for alias, canonical in pairs:
        pos = text.find(alias)
        if pos < 0:
            continue
        before = hits.get(canonical)
        if before is None or pos < before[0] or (pos == before[0] and len(alias) > before[1]):
            hits[canonical] = (pos, len(alias))
    if not hits:
        return {"character": "", "confidence": "none", "candidates": []}

    kept = {
        canonical: pos
        for canonical, (pos, length) in hits.items()
        if not any(other != canonical and other_pos == pos and other_len > length
                   for other, (other_pos, other_len) in hits.items())
    }
    if not kept:                              # 全是前缀关系时别把结果清空，退回原口径
        kept = {canonical: pos for canonical, (pos, _length) in hits.items()}

    ordered = sorted(kept.items(), key=lambda kv: (kv[1], -len(kv[0])))
    candidates = [name for name, _ in ordered]
    first_pos = ordered[0][1]

    if len(ordered) == 1:
        if first_pos <= LEADING_NAME_LIMIT:
            return {"character": candidates[0], "confidence": "high", "candidates": candidates}
        return {"character": "", "confidence": "low", "candidates": candidates}

    second_pos = ordered[1][1]
    if first_pos <= LEADING_NAME_LIMIT and second_pos - first_pos > len(candidates[0]) + 6:
        return {"character": candidates[0], "confidence": "high", "candidates": candidates}
    return {"character": "", "confidence": "low", "candidates": candidates}


def guess_character(ports: Ports, haystack: str) -> str:
    """**预识别**：说不清归属时，按"哪个角色相关字数最多"猜一个（仅供下拉预选，不代表确认）。

    用户需求（原话，2026-10-01）：「还要对一些没法完全确定归属的 Mod 进行预识别，
    就是匹配与哪个角色相关**字数最多**，比如杰哥属于洁尔佩塔，但预识别过的**还是要显示
    那个黄字无法确认归属**」。

    做法：在**紧凑串**（折叠空格/下划线/连字符，见 :func:`compact_text`）上，对每个角色
    把「命中次数 × 别名长度」累加作为"相关字数"，取最大者；并列时先看最长别名（更具体），
    再看首次出现位置（更靠前）。线索太弱（最高分 < 2，例如只命中一个单字别名）时不猜。

    返回值用途严格限定为"预选/预填"：`char_confidence` 不会被它抬高，界面上的黄色
    「角色待确认」标记照旧显示 —— 猜错会让同角色互斥失效，所以最终仍要用户点一下。
    """
    text = compact_text(haystack)
    if not text:
        return ""
    scores: dict[str, int] = {}
    longest: dict[str, int] = {}
    first_pos: dict[str, int] = {}
    for alias, canonical in ports.characters.compact_pairs():
        if not alias:
            continue
        count = text.count(alias)
        if not count:
            continue
        scores[canonical] = scores.get(canonical, 0) + count * len(alias)
        if len(alias) > longest.get(canonical, 0):
            longest[canonical] = len(alias)
        pos = text.find(alias)
        if canonical not in first_pos or pos < first_pos[canonical]:
            first_pos[canonical] = pos
    if not scores:
        return ""
    ranked = sorted(scores.items(),
                    key=lambda kv: (-kv[1], -longest.get(kv[0], 0), first_pos.get(kv[0], 0)))
    best, best_score = ranked[0]
    return best if best_score >= 2 else ""


def site_category_character(ports: Ports, meta: dict[str, Any]) -> str:
    """从下载记录的站点分类字段里提取高置信度角色名。

    香蕉网分类常带多级路径（如 ``Skins / Operators / Mimino``），整串匹配时角色名会
    落在 ``LEADING_NAME_LIMIT`` 之后而被判成 low —— 因此含 ``/`` 时优先从最后一段逐级匹配。
    """
    cat = meta.get("site_category")
    candidates: list[str] = []
    if isinstance(cat, dict):
        for k in ("name", "path"):
            val = str(cat.get(k) or "").strip()
            if val:
                candidates.append(val)
    elif isinstance(cat, str):
        val = cat.strip()
        if val:
            candidates.append(val)
    else:
        return ""
    if not candidates:
        return ""
    segments: list[str] = []
    for text in candidates:
        if "/" in text:
            parts = [p.strip() for p in text.split("/") if p.strip()]
            segments.extend(reversed(parts))
        segments.append(text)
    for seg in segments:
        detail = match_character_detail(ports, seg.lower())
        if detail.get("confidence") == "high" and detail.get("character"):
            return str(detail["character"])
    return ""


def infer_character_detail(
    ports: Ports,
    rel_parts: Sequence[str],
    meta: dict[str, Any],
    kind: str = "",
) -> dict[str, Any]:
    """角色归属 + 置信度，供界面在「不确定」时弹窗让用户选择。

    * ``meta`` 里显式写了 ``group`` / ``character``（用户此前确认过，或 Mod 自带）→ ``high``；
    * **辅助 mod（``kind == "assist"``）直接算 ``high``**：它本来就不属于任何角色，
      不必（也不该）弹"请确认角色归属"—— 用户 2026-10-01 反馈这类小 Mod 被当成
      未识别角色 mod，卡片挂着黄字、导入还被拦一下，体验完全不对；
    * 否则按目录名匹配，返回 ``match_character_detail`` 的结果。
    """
    explicit = str(meta.get("group") or meta.get("character") or "").strip()
    if explicit:
        return {"character": explicit, "confidence": "high", "candidates": [explicit],
                "guess": explicit}
    if kind == "assist":
        return {"character": "", "confidence": "high", "candidates": [], "guess": ""}
    site_char = site_category_character(ports, meta)
    if site_char:
        return {"character": site_char, "confidence": "high", "candidates": [site_char], "guess": site_char}
    return match_character_detail(ports, " ".join(rel_parts).lower())

