# SPDX-License-Identifier: AGPL-3.0-only
"""从**官网**同步《终末地》角色名表（一手来源，唯一可信）。

为什么要有它（用户 2026-09-30 要求：「**管理器要带最新角色名，可以固化拉最新角色名称
的脚本，每次启动后非阻塞检查**」）：角色名表决定新导入的 Mod 能不能自动归类到角色，
而**同角色互斥**是防崩的第一道闸。官方上新干员后，随包那份 `characters.json` 就旧了，
以前只能手工抓 —— 现在固化成脚本 + 启动后台自检。

**只认官网**（用户准则原话「不是，你直接去官网拉」）：第三方聚合站的译名有硬错误
（秋栗写成 karin、弧光写成 ikut、狼卫写成 wolfguard…），官网 `endfield.hypergryph.com/operator`
全对。页面是 Next.js 服务端渲染，每个角色是：

    <img src=".../typhoea.87cfb4cd.png">
    <div class="OperatorItem_nameText...">提弗洛斯</div>
    <div class="OperatorItem_codename...">// Typhoeus</div>
    <div class="OperatorItem_index...">01<!-- --> / <!-- -->33</div>

设计要点（都对应踩过的坑）：
* **非阻塞**：只在后台预热线程（`api._warm_up`）里跑；失败**静默**，不影响启动；
* **有缓存**：默认 24 小时内不重复请求（`runtime\\_state\\characters_check.json`）；
* **不丢手工数据**：合并时**保留本地 aliases**（社区简称是我们手工补的，官网没有）；
* **写到数据根**：`runtime\\_state\\characters.json` —— exe 是 onefile，包内路径在临时
  目录里、写不进去也不持久；`core.set_characters_override()` 让 core 优先读它。
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

SOURCE_URL = "https://endfield.hypergryph.com/operator"
CACHE_TTL = 24 * 3600
STATE_NAME = Path("_state") / "characters_check.json"
LATEST_NAME = Path("_state") / "characters.json"
USER_AGENT = "EndfieldModController/0.1 (+https://github.com/jing-hy/EndfieldModController)"

# 用 CSS module 的**语义前缀**匹配（哈希后缀会随构建变，前缀不会）
_NAME_RE = re.compile(r'OperatorItem_nameText[^"]*"[^>]*>([^<]+)<')
_CODE_RE = re.compile(r'OperatorItem_codename[^"]*">\s*//\s*([^<]+)<')
_INDEX_RE = re.compile(r'OperatorItem_index[^"]*">\s*(\d+)[^0-9]{0,24}?(\d+)')
_IMG_RE = re.compile(r"(https://[^\"'\s]*/([a-z0-9_]+)\.[0-9a-f]{6,}\.(?:png|jpg|jpeg|webp))", re.I)
# 一个角色块内部 name → codename 的距离上限（防止"某个角色缺代号"时错配到下一个）
_MAX_GAP = 2000


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        try:
            log(message)
        except Exception:  # noqa: BLE001
            pass


def latest_path(config: Any) -> Path:
    """运行时更新版角色表的位置（数据根下，能持久保存）。"""
    return Path(config.runtime_path) / LATEST_NAME


def cache_path(config: Any) -> Path:
    """最近一次检查的记录（用于 24 小时节流）。"""
    return Path(config.runtime_path) / STATE_NAME


# ---------------------------------------------------------------- 解析
def parse_official(html: str) -> dict[str, Any]:
    """把官网干员页解析成 ``{"total": 33, "characters": [...]}``。

    做法：先收集四类锚点（名字 / 代号 / index / 图标 URL）**带位置**，再以每个名字为
    锚点，取它后面最近的代号与 index、前面最近的图标（页面里就是这个顺序）。

    **图标这一项同时留两样**（2026-10-07 为"角色墙"布局加的）：
      * `key` = 文件名主体（如 `chen`）—— 一直以来的用法，不动它；
      * `avatar` = **完整直链**（如 `https://web.hycdn.cn/endfield/official-v4/.../chen.b0afd1ba.png`）
        —— 下载头像要用它。⚠️ 直链里带构建 hash、**会随官网改版变**，所以只能现抓、不能写死。
      头像**不随包分发**（官方美术），下载后只放本机 `runtime\\cache\\characters\\` 供界面显示。
    """
    names = [(m.start(), m.group(1).strip()) for m in _NAME_RE.finditer(html)]
    codes = [(m.start(), m.group(1).strip()) for m in _CODE_RE.finditer(html)]
    indexes = [(m.start(), int(m.group(1)), int(m.group(2))) for m in _INDEX_RE.finditer(html)]
    images = [(m.start(), m.group(2).lower(), m.group(1)) for m in _IMG_RE.finditer(html)]

    characters: list[dict[str, Any]] = []
    total = 0
    for pos, name in names:
        codename = ""
        for code_pos, code_value in codes:
            if pos < code_pos <= pos + _MAX_GAP:
                codename = code_value
                break
        index, page_total = 0, 0
        for idx_pos, idx_value, idx_total in indexes:
            if pos < idx_pos <= pos + _MAX_GAP:
                index, page_total = idx_value, idx_total
                break
        key = ""
        avatar = ""
        for img_pos, img_name, img_url in reversed(images):
            if img_pos < pos:
                key, avatar = img_name, img_url
                break
        total = max(total, page_total)
        aliases = [alias for alias in (name, codename, key) if alias]
        characters.append({
            "index": index, "name": name, "codename": codename, "key": key,
            "avatar": avatar,
            "aliases": aliases,
        })
    return {"total": total or len(characters), "characters": characters,
            "source": SOURCE_URL, "fetched_at": time.strftime("%Y-%m-%d")}


def fetch_official(*, timeout: int = 25) -> dict[str, Any]:
    request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        html = response.read().decode("utf-8", errors="replace")
    parsed = parse_official(html)
    if len(parsed["characters"]) < 10:
        # 页面结构变了就得说清楚，别悄悄把表清空
        raise RuntimeError(f"官网页面结构可能变了：只解析到 {len(parsed['characters'])} 位角色")
    return parsed


# ---------------------------------------------------------------- 合并
# 官网把管理员列成两条（都叫「管理员」，key=endministrator2 男 / endministrator1 女）：
# 2026-11-28 起**拆成两个 canonical 角色**（各有头像；用户：「管理员那里似乎只会识别男管理员」）。
ADMIN_KEYS = {"endministrator1": "女管理员", "endministrator2": "男管理员",
              # 旧本地表/老配置里管理员只有一个 key（无性别后缀）⇒ 按默认外观归女管理员
              "endministrator": "女管理员"}
ADMIN_FORBIDDEN_ALIASES = {
    "女管理员": {"男管理员", "男管理", "endministrator2"},
    "男管理员": {"管理员", "女管理员", "女管理", "endministrator", "endministrator1", "endmin", "guanliyuan"},
}


def _filter_admin_aliases(name: str, aliases: list[str]) -> list[str]:
    blocked = ADMIN_FORBIDDEN_ALIASES.get(name)
    if not blocked:
        return aliases
    return [a for a in aliases if a.lower() not in blocked]


def canonical_name(name: str, key: str = "") -> str:
    """把官网条目名归到我们的 canonical 名（管理员按 key 拆成男/女）。"""
    text = str(name or "").strip()
    if text == "管理员":
        return ADMIN_KEYS.get(str(key or "").strip().lower(), text)
    return text


def merge_payload(local: dict[str, Any], official: dict[str, Any]) -> dict[str, Any]:
    """把官网结果合并进本地表。

    三条规矩（都对应对过的坑）：
      * **本地 aliases 一律保留** —— 社区简称（「小羊」「塞希」）官网没有，丢了就认不出
        用户的 Mod；
      * **官网同名条目先聚合** —— 官网把男女管理员列成两条（都叫「管理员」，key 分别是
        `endministrator` / `endministrator1`），不聚合会在表里造出重复角色；
      * **官网没列、本地有的要保留**（下架 / 改名），别让已有 Mod 突然识别不出来。
    """
    local_items: dict[str, dict[str, Any]] = {}
    for item in (local.get("characters") or []):
        if isinstance(item, dict) and str(item.get("name") or "").strip():
            local_items[str(item["name"]).strip()] = dict(item)
    by_code = {str(item.get("codename") or "").strip().lower(): name
               for name, item in local_items.items() if item.get("codename")}
    # 管理员两条 codename 相同（Endministrator）⇒ 必须按 **key** 找本地对应条目，
    # 否则两条都会匹配到同一张本地记录（或者互相覆盖）。
    by_key = {str(item.get("key") or "").strip().lower(): name
              for name, item in local_items.items() if item.get("key")}

    # 官网可能把同一角色列多条 → 先按 canonical 名聚合（保持官网顺序）
    grouped: dict[str, list[dict[str, Any]]] = {}
    order: list[str] = []
    for item in (official.get("characters") or []):
        if not isinstance(item, dict):
            continue
        name = canonical_name(str(item.get("name") or ""), str(item.get("key") or ""))
        if not name:
            continue
        if name not in grouped:
            order.append(name)
        grouped.setdefault(name, []).append(item)

    merged: list[dict[str, Any]] = []
    added: list[str] = []
    updated = 0
    for name in order:
        items = grouped[name]
        codename = next((str(i.get("codename") or "").strip() for i in items
                         if str(i.get("codename") or "").strip()), "")
        key = next((str(i.get("key") or "").strip() for i in items
                    if str(i.get("key") or "").strip()), "")
        # ⚠️ **头像直链要一起带下来**（2026-10-07 加"角色墙"时踩到）：这个函数是**重建**条目、
        #    只列它认识的字段 ⇒ 新加的字段不在这里露面就会被**静默丢掉**，
        #    表现为"解析明明拿到了直链、写进表里却是空的"。加字段时必须同时改这里。
        avatar = next((str(i.get("avatar") or "").strip() for i in items
                       if str(i.get("avatar") or "").strip()), "")
        official_aliases = [str(a).strip() for i in items
                            for a in (i.get("aliases") or []) if str(a).strip()]
        official_aliases = _filter_admin_aliases(name, official_aliases)
        prior = local_items.get(name)
        if prior is None:
            prior = local_items.get(by_key.get(str(key).lower(), ""))
        if prior is None and codename:
            fallback_name = by_code.get(codename.lower(), "")
            # 管理员拆成男女后共用 codename=Endministrator：只允许对齐旧的合并条目「管理员」，
            # 绝不让「男管理员」和「女管理员」通过 codename 互相串门。
            if fallback_name and not (
                name in ADMIN_FORBIDDEN_ALIASES
                and fallback_name in ADMIN_FORBIDDEN_ALIASES
                and fallback_name != name
            ):
                prior = local_items.get(fallback_name)
        if prior is None:
            added.append(name)
            merged.append({
                "name": name, "codename": codename, "key": key,
                "avatar": avatar,
                "aliases": _filter_admin_aliases(name, list(dict.fromkeys([name] + official_aliases))),
            })
            continue
        aliases = _filter_admin_aliases(name, list(dict.fromkeys(
            [str(a).strip() for a in (prior.get("aliases") or []) if str(a).strip()]
            + [name] + official_aliases
        )))
        new_code = codename or str(prior.get("codename") or "")
        new_key = key or str(prior.get("key") or "")
        if new_code != str(prior.get("codename") or "") or new_key != str(prior.get("key") or ""):
            updated += 1
        # ⚠️ 管理员按 key 拆开后 canonical 名（男/女管理员）才是唯一正确的名字 ——
        # 沿用 prior 的旧名（「管理员」）会把两条又变回同名，等于没拆。
        entry_name = name if name in ("男管理员", "女管理员") else (prior.get("name") or name)
        merged.append({"name": entry_name, "codename": new_code,
                       "key": new_key,
                       # 官网这次没给就用上次那份（别把已有的直链擦掉）
                       "avatar": avatar or str(prior.get("avatar") or ""),
                       "aliases": aliases})

    # 官网没列、但本地有的（下架 / 改名）→ **保留**，别让用户已有的 Mod 突然识别不出来
    seen = {item["name"] for item in merged}
    absorbed_admin = "女管理员" in seen
    for name, item in local_items.items():
        if name in seen:
            continue
        if name == "管理员" and absorbed_admin:
            continue          # 旧合并条目已吸收进女管理员（别名并过了），不再单列
        merged.append(item)

    payload = dict(local)
    payload.update({
        "schema_version": int(local.get("schema_version") or 2),
        "source": SOURCE_URL,
        "fetched_at": str(official.get("fetched_at") or time.strftime("%Y-%m-%d")),
        "official_count": int(official.get("total") or len(official.get("characters") or [])),
        "characters": merged,
    })
    return {"payload": payload, "added": added, "updated": updated}


# ---------------------------------------------------------------- 状态文件
# ⚠️ 实现已收敛到 `fsutil.read_json` / `fsutil.write_json`（2026-10-04）——
# 与 alerts.py / sbm_data_sync.py 原先那三份逐字节相同的实现合并成一份。
def _read_json(path: Path) -> dict[str, Any]:
    from . import fsutil

    return fsutil.read_json(path)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    from . import fsutil

    try:
        fsutil.write_json(path, payload)
    except OSError:
        pass


def _aliases_of(item: dict[str, Any]) -> list[str]:
    return [str(a).strip() for a in (item.get("aliases") or []) if str(a).strip()]


def combine_tables(primary: dict[str, Any], secondary: dict[str, Any]) -> dict[str, Any]:
    """把两张角色表按角色合并，**aliases 取并集**（primary 的字段优先）。

    为什么要合并（2026-10-01 用户要求「中文拼音也要自动识别」）：拼音别名是
    `scripts/gen_character_pinyin.py` 固化进**随包表**的，而运行时优先读的是
    `<数据根>\\runtime\\_state\\characters.json`（启动时从官网同步来的那份）。
    老用户升级前就已经有运行时表了 —— 直接以它为准会把随包表里的拼音别名**整份丢掉**，
    于是"拼音识别"在他们的机器上等于没做。两边合并后：官网的 codename 与随包的拼音都在。
    """
    if not primary.get("characters"):
        return secondary
    if not secondary.get("characters"):
        return primary

    by_name = {str(i.get("name") or "").strip(): i for i in secondary["characters"]}
    by_code = {str(i.get("codename") or "").strip().lower(): i
               for i in secondary["characters"] if str(i.get("codename") or "").strip()}

    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in primary["characters"]:
        entry = dict(item)
        name = str(entry.get("name") or "").strip()
        seen.add(name)
        other = by_name.get(name)
        if other is None:
            code = str(entry.get("codename") or "").strip().lower()
            other = by_code.get(code) if code else None
            if other is not None and name in ("女管理员", "男管理员"):
                # 男女管理员 codename 相同（Endministrator）⇒ 不能按 codename 把旧「管理员」
                # 条目并进来（那会把「男管理员」别名混进女管理员）；旧条目在下面单独吸收。
                other = None
        if other is not None:
            entry["aliases"] = list(dict.fromkeys(_aliases_of(entry) + _aliases_of(other)))
            # ⚠️ **头像只在官网那份里**（随包表根本没这个字段）⇒ 必须从 secondary 带过来。
            #    2026-10-07 实测踩到：漏了这一步，"角色墙"里 34 个角色**全是无直链**，
            #    而表本身看着完全正常 —— 属于"字段只在一侧存在、合并时静默丢掉"那一类坑。
            if not entry.get("avatar") and other.get("avatar"):
                entry["avatar"] = other["avatar"]
        merged.append(entry)

    by_name_merged = {str(entry.get("name") or "").strip(): entry for entry in merged}
    for item in secondary["characters"]:
        name = str(item.get("name") or "").strip()
        if name == "管理员" and "女管理员" in by_name_merged:
            # 旧运行时表（升级前）把男女管理员合成一条 ⇒ 别名并进「女管理员」，不再单列；
            # 裸「管理员」本来就归女管理员（默认外观），男管理员的别名不进这里。
            entry = by_name_merged["女管理员"]
            entry["aliases"] = list(dict.fromkeys(
                _aliases_of(entry) + [a for a in _aliases_of(item)
                                       if a not in ("男管理员", "男管理")]))
            continue
        if name and name not in seen:
            merged.append(dict(item))
            seen.add(name)

    payload = dict(secondary)
    payload.update({"characters": merged})
    # primary（随包表）里的元信息若有更新，保留其来源标注
    for key in ("source",):
        if primary.get(key):
            payload[key] = primary[key]
    return payload


def _load_local(config: Any) -> dict[str, Any]:
    """本地表：**随包表与运行时表合并**（别名取并集）。

    只取运行时那份会让随包表里的拼音别名失效；只取随包那份又会丢掉官网同步来的
    新角色 —— 所以两张表都要。
    """
    from . import core

    bundled = _read_json(core.CHARACTERS_JSON)
    updated = _read_json(latest_path(config))
    if not updated.get("characters"):
        return bundled
    return combine_tables(bundled, updated)


# ---------------------------------------------------------------- 对外小工具（脚本用）
def load_local(config: Any) -> dict[str, Any]:
    """读当前生效的本地表（公开包装，供 `scripts\\fetch_characters.py` 用）。"""
    return _load_local(config)


def avatar_map(config: Any) -> dict[str, str]:
    """`{中文名: 官网头像直链}`。

    从**合并后**的表里取（不是只读运行时那份）：`combine_tables` 会把官网侧的 `avatar`
    并进以随包表为准的那一份，两条来源任何一条缺失都不影响这里。
    没有同步过就是空表 —— 界面据此退化成占位块，不是错误。
    """
    out: dict[str, str] = {}
    for item in (_load_local(config).get("characters") or []):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        url = str(item.get("avatar") or "").strip()
        if name and url:
            out[name] = url
    return out


def write_latest(config: Any, payload: dict[str, Any]) -> Path:
    """把合并后的表写到数据根，并让 core 立刻优先读它。"""
    path = latest_path(config)
    _write_json(path, payload)
    try:
        from . import core

        core.set_characters_override(path)
    except Exception:  # noqa: BLE001
        pass
    return path


def write_bundled(payload: dict[str, Any]) -> Path | None:
    """把合并后的表写回**随包那份**（发版前更新用；先备份成 `.bak-<时间戳>`）。"""
    import shutil

    from . import core

    target = core.CHARACTERS_JSON
    try:
        if target.is_file():
            shutil.copy2(target, target.with_name(target.name + time.strftime(".bak-%Y%m%d-%H%M%S")))
        _write_json(target, payload)
    except OSError:
        return None
    return target


# ---------------------------------------------------------------- 入口
def sync(config: Any, *, force: bool = False, write: bool = True,
         log: Callable[[str], None] | None = None, timeout: int = 25) -> dict[str, Any]:
    """检查官网角色表并按需更新（默认 24 小时内不重复请求、失败静默）。

    返回 ``{"ok", "skipped", "total", "added", "updated", "changed", "message"}``：
    调用方（后台预热 / CLI 脚本）据此决定要不要写日志或提示，**任何失败都不该影响启动**。
    """
    now = time.time()
    cache = _read_json(cache_path(config))
    if not force and cache.get("at") and (now - float(cache["at"] or 0)) < CACHE_TTL:
        return {"ok": True, "skipped": True, "total": int(cache.get("total") or 0),
                "added": [], "updated": 0, "changed": False,
                "message": f"{int(CACHE_TTL / 3600)} 小时内已检查过"}

    try:
        official = fetch_official(timeout=timeout)
    except (urllib.error.URLError, OSError, RuntimeError, ValueError) as exc:
        _write_json(cache_path(config), {"at": int(now), "ok": False, "error": str(exc)[:200]})
        _log(log, f"角色表检查失败（不影响使用）: {exc}")
        return {"ok": False, "skipped": False, "total": 0, "added": [], "updated": 0,
                "changed": False, "message": str(exc)}

    local = _load_local(config)
    merged = merge_payload(local, official)
    changed = bool(merged["added"]) or int(merged["updated"]) > 0
    if write and changed:
        _write_json(latest_path(config), merged["payload"])
        try:
            from . import core

            core.set_characters_override(latest_path(config))
        except Exception:  # noqa: BLE001
            pass
        _log(log, f"角色表已更新：新增 {len(merged['added'])} 位"
                  f"（{', '.join(merged['added'][:6]) or '无'}），共 {len(merged['payload']['characters'])} 位")
    total = int(official.get("total") or len(official.get("characters") or []))
    _write_json(cache_path(config), {"at": int(now), "ok": True, "total": total,
                                     "added": merged["added"], "changed": changed})
    return {
        "ok": True, "skipped": False, "total": total,
        "official_count": total, "local_count": len(merged["payload"]["characters"]),
        "added": merged["added"], "updated": int(merged["updated"]), "changed": changed,
        "message": ("已更新" if changed else "已是最新"),
    }
