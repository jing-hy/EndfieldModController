# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 条目编辑的**语义**（改什么、写哪些键、什么时候失效缓存、给用户看哪句话）。

     api/mixins/mods.py        （清洗参数、读写 mod.meta.json、调 core 门面 —— "怎么动手"）
                ↓ 只依赖
     usecases/session/modlib.py（本文件：只判断、只拼载荷与文案，不碰 IO）

为什么要单独一个文件：state.py 管"界面读到的会话状态"（首屏、缓存代际、选择裁剪），
这里管"一个 Mod 条目被怎么改" —— 两块职责不同，混在一个文件里会让两边都变模糊。

每个公开函数都**只有接口层这一个调用方**（`api/mixins/mods.py`），两个"库顶层目录判决"
除外 —— 那一条给两道门禁共用（purge_gate / rename_gate），判断写一遍，别在 mixin 里再写一份。

⚠️ 本文件不 import 任何门面，也不 import os / shutil / pathlib（红线测试钉住）。
"""
from __future__ import annotations

from typing import Any, Iterable

from ...messages import msg
from . import ports as session_ports  # noqa: F401  —— 领域只认端口（形状约定，见该文件说明）


def mod_not_found(mod_id: str = "") -> dict[str, Any]:
    """找不到这个 Mod：列表可能还没刷新（刚删/刚改名），顺带告诉用户下一步。"""
    if mod_id:
        return {"ok": False, "message": msg("mod.not_found_with_id", mod_id=mod_id)}
    return {"ok": False, "message": msg("mod.not_found")}


def meta_failed(exc: Any, *, lead: str = "写入失败") -> dict[str, Any]:
    """写 sidecar（`mod.meta.json`）失败：`lead` 说明"这之前已经做成了什么"。

    失败几乎都是文件被占用（游戏 / 杀软在读），所以给下一步，而不是把英文异常甩给前端。
    """
    return {"ok": False,
            "message": msg("mod.meta_write_failed", lead=lead, error=exc)}


# ─────────── 拨开关 → 立刻重铺 staging ───────────


def apply_selection_busy() -> dict[str, Any]:
    """上一次同步还没结束：记下排队标记，结束后自动追平最新开关，不回滚状态。"""
    return {"ok": True, "busy": True, "queued": True, "message": ""}


def apply_selection_payload(result: dict[str, Any], *, running: bool) -> dict[str, Any]:
    """把 prepare() 的结果翻成界面那句话；顺序固定：失败原因 → 生效数 → 复制失败 → 跳过 → 保留 → 热重载。"""
    stage_failed = list(result.get("stage_failed") or [])
    failed = result.get("ok") is False
    staged = list(result.get("staged") or [])
    eff_staged = list(result.get("eff_staged_targets") or [])
    total_staged = len(staged) + len(eff_staged)
    kept = list(result.get("kept_manual") or [])
    skipped = list(result.get("skipped_manual_conflict") or [])
    parts: list[str] = []
    if failed:
        parts.append(str(result.get("message")
                         or "同步 EFMI 的 Mods 失败（看日志里那次 prepare 的报错）"))
    else:
        parts.append(f"已同步到 EFMI 的 Mods：本次生效 {total_staged} 个 Mod")
    if stage_failed:
        names = "、".join(str(item.get("name") or "?") for item in stage_failed[:5])
        parts.append(f"有 {len(stage_failed)} 个 Mod 复制失败（{names}）")
    if skipped:
        parts.append("这些 Mod 在 Mods 里已有一份手动放的同名/同 namespace 目录，没有重复放置："
                     + "、".join(skipped))
    if kept:
        parts.append(f"Mods 里另有 {len(kept)} 个手动放的目录，本程序不接管、也不动它们")
    if running and not failed:
        parts.append("游戏正在运行：点「热重载」让它生效")
    return {"ok": (not failed) and (not stage_failed), "busy": False, "staged": staged,
            "stage_failed": stage_failed, "eff_staged_targets": eff_staged, "kept_manual": kept,
            "skipped_manual_conflict": skipped, "game_running": bool(running),
            "message": "；".join(parts)}


# ─────────── 库顶层目录：删除 / 改名的前置判决 ───────────
#
# 「要不要动」与「动哪儿」是同一件事：这两个动作只许落在**库的直接子目录**上。
# 判决写法只有一份，两道门禁共用（purge_gate / rename_gate）。

#: top_dir_code 的四个结果档位（只有 TOP_OK 能放行）。
TOP_OK = "ok"
TOP_OUTSIDE = "outside"        # 取不出顶层：不在库里 / 符号链接 / 配置指错
TOP_LIBRARY_ROOT = "root"      # 命中的是库根本身 —— 删下去整个库都没了
TOP_NESTED = "nested"          # 命中的不是库的**直接**子目录
TOP_DEPENDENCY = "dependency"  # _ 开头 = 依赖 / 内部目录，不是普通 Mod


def top_dir_code(*, top: str, top_name: str, top_parent: str, library: str) -> str:
    """这个目录能不能当"库里的一个 Mod"来删 / 改名（顺序：不在库 → 库根 → 非顶层 → 依赖）。

    参数都是**已解析**的绝对路径（接口层用 Path.resolve() 算好），这里只比字符串 ——
    顺带把"库根"与"非顶层"分开：它们给用户的话不一样（前者最致命，后者是包套了一层）。
    """
    if not top:
        return TOP_OUTSIDE
    if top == library:
        return TOP_LIBRARY_ROOT
    if top_parent != library:
        return TOP_NESTED
    if top_name.startswith("_"):
        return TOP_DEPENDENCY
    return TOP_OK


#: 彻底删除的拒绝文案（按档位取；{top} / {top_name} 由调用处填）。
_TOP_REFUSALS: dict[str, str] = {
    TOP_OUTSIDE: "这个 Mod 不在 Mod 库里，拒绝删除",
    TOP_LIBRARY_ROOT: "拒绝删除：目标是 Mod 库根目录",
    TOP_NESTED: "拒绝删除：{top} 不是库里的顶层目录",
    TOP_DEPENDENCY: "拒绝删除：「{top_name}」是依赖/内部目录，不是普通 Mod",
}


# ─────────── 移出库 / 彻底删除 ───────────

#: 用户主动清掉触摸 Mod 时记下的理由（自动补齐按它判断"别装回来"）。
DELETE_REASON = "用户移出 Mod 库"
PURGE_REASON = "用户彻底删除"


def delete_log(mod_name: str) -> str:
    return msg("mod.delete_log", name=mod_name)


def delete_follow_up(result: dict[str, Any]) -> str:
    """移出库**成功**才值得记「别自动装回来」；失败 ⇒ 空串（什么都不记）。"""
    return DELETE_REASON if result.get("ok") else ""


def selection_without(selected: Iterable[str], mod_id: str) -> list[str] | None:
    """从勾选里去掉一个 id（否则下次一键启动会去找一个已经不存在的 Mod）。

    它本来就不在勾选里 ⇒ None：调用方据此分得清"不用写盘"与"必须写盘"。
    """
    values = [str(item) for item in selected]
    if mod_id not in values:
        return None
    return [item for item in values if item != mod_id]


def purge_confirmed(confirm: Any) -> bool:
    """手输 ok 才算确认（大小写与首尾空格宽容 —— 这道闸是防手滑，不是考拼写）。"""
    return str(confirm or "").strip().lower() == "ok"


def purge_gate(*, confirmed: bool, mod_found: bool, top: str, top_name: str, top_parent: str,
               library: str, is_dir: bool) -> dict[str, Any] | None:
    """彻底删除的护栏**顺序**：没确认 → 找不到 → 不在库 → 库根 → 非顶层 → 依赖目录 → 已不在。"""
    if not confirmed:
        return {"ok": False, "message": msg("mod.purge_needs_confirm")}
    if not mod_found:
        return mod_not_found()
    code = top_dir_code(top=top, top_name=top_name, top_parent=top_parent, library=library)
    if code != TOP_OK:
        return {"ok": False, "message": _TOP_REFUSALS[code].format(top=top, top_name=top_name)}
    if not is_dir:
        return {"ok": False, "message": msg("mod.dir_gone", path=top)}
    return None


def purge_unselect_failed(exc: Any) -> dict[str, Any]:
    """先把 id 从勾选里去掉这一步失败 ⇒ **一个文件都不删**，别留半截状态。"""
    return {"ok": False,
            "message": msg("mod.purge_unselect_failed", error=exc)}


def purge_message(mod_name: str) -> str:
    return msg("mod.purged", name=mod_name)


def purge_log(mod_name: str, removed: str) -> str:
    return msg("mod.purge_log", name=mod_name, path=removed)


def purge_failed(exc: Any) -> dict[str, Any]:
    return {"ok": False, "message": msg("mod.delete_failed", error=exc)}


# ─────────── 改名 ───────────

#: 名字里不能出现的字符（路径分隔符会把人引到别的目录，控制符会破坏 sidecar）。
RENAME_BAD_CHARS: tuple[str, ...] = ("\\", "/", ":", "*", "?", '"', "<", ">", "|", "\r", "\n", "\t")
RENAME_MAX_LEN = 80


def rename_gate(*, mod_found: bool, top: str, top_name: str, top_parent: str, library: str,
                name: str, target_exists: bool) -> dict[str, Any] | None:
    """改名的护栏**顺序**：找不到 → 不在顶层 → 空 → 太长 → . / .. → 非法字符 → 重名。"""
    if not mod_found:
        return mod_not_found()
    if top_dir_code(top=top, top_name=top_name, top_parent=top_parent, library=library) != TOP_OK:
        return {"ok": False, "message": msg("mod.rename_not_top_level")}
    if not name:
        return {"ok": False, "message": msg("mod.rename_empty")}
    if len(name) > RENAME_MAX_LEN:
        return {"ok": False, "message": msg("mod.rename_too_long", max_len=RENAME_MAX_LEN)}
    if name in {".", ".."}:
        return {"ok": False, "message": msg("mod.rename_invalid")}
    bad = [ch for ch in RENAME_BAD_CHARS if ch in name]
    if bad:
        return {"ok": False, "message": msg("mod.rename_bad_chars", chars=" ".join(bad))}
    if target_exists:
        return {"ok": False, "message": msg("mod.rename_duplicate", name=name)}
    return None


def rename_unchanged_name(name: str, top_name: str) -> bool:
    """新名字与现在的一模一样 ⇒ 不用动盘（Windows 上大小写不同不算改名）。"""
    return bool(name) and name.lower() == top_name.lower()


def rename_sidecar(existing: dict[str, Any], new_name: str, mod_id: str) -> dict[str, Any]:
    """改名的 sidecar：name 改成新名字，**id 钉住**。

    id 由「路径 + 名字」算出，名字一变 id 就变 —— 而勾选存的是 id，一变就等于把用户
    已经选好的 Mod 丢进未分类。
    """
    payload = dict(existing)
    payload["name"] = new_name
    payload.setdefault("id", mod_id)
    return payload


def rename_log(old_name: str, new_name: str) -> str:
    return msg("mod.rename_log", old=old_name, new=new_name)


def rename_unchanged(mod_id: str, name: str, path: str) -> dict[str, Any]:
    return {"ok": True, "id": mod_id, "name": name, "path": path,
            "unchanged": True, "message": msg("mod.rename_unchanged")}


def rename_failed(exc: Any) -> dict[str, Any]:
    return {"ok": False, "message": msg("mod.rename_failed", error=exc)}


# ─────────── 换预览图 ───────────

#: 换预览图认这几个后缀（与 core.find_cover 的 COVER_HINTS 同一族）。
COVER_SUFFIXES: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")


def is_cover_file(suffix: str, *, is_file: bool) -> bool:
    """这是我们自己以前铺的 cover.* 吗（换新图前要先清掉，免得越换越多）。"""
    return bool(is_file and suffix.lower() in COVER_SUFFIXES)


def cover_pick_gate(picked: dict[str, Any]) -> dict[str, Any] | None:
    """选图框的结果：取消不算失败（前端不弹错误框），打不开要如实说。"""
    if picked.get("ok"):
        return None
    if picked.get("cancelled"):
        return {"ok": False, "cancelled": True, "message": msg("common.cancelled")}
    return {"ok": False,
            "message": str(picked.get("message") or msg("mod.cover_dialog_failed"))}


def cover_source_gate(*, is_file: bool, suffix: str, src: str, dest_dir: str,
                      dest_ready: bool) -> dict[str, Any] | None:
    """选中的这张图能不能用：是文件 → 后缀认得 → Mod 目录还在。"""
    if not is_file:
        return {"ok": False, "message": msg("mod.cover_not_a_file", src=src)}
    if suffix not in COVER_SUFFIXES:
        return {"ok": False, "message": msg("mod.cover_unsupported_format")}
    if not dest_ready:
        return {"ok": False, "message": msg("mod.cover_dir_missing", path=dest_dir)}
    return None


def cover_copy_failed(exc: Any) -> dict[str, Any]:
    return {"ok": False, "message": msg("mod.cover_copy_failed", error=exc)}


def cover_meta(existing: dict[str, Any], cover_name: str, *, mod_id: str,
               mod_name: str) -> dict[str, Any]:
    """sidecar 里写**显式** cover（优先级最高，换完立刻生效）+ 钉住 id / name。"""
    payload = dict(existing)
    payload["cover"] = cover_name
    payload.setdefault("id", mod_id)
    payload.setdefault("name", mod_name)
    return payload


def cover_log(mod_name: str, cover_name: str) -> str:
    return msg("mod.cover_log", name=mod_name, cover=cover_name)


# ─────────── 类型 / 辅助分组 / 角色归属 ───────────

#: 类型只认这两个值（assist = 辅助 Mod，character = 皮肤 Mod）。
MOD_KINDS: tuple[str, ...] = ("assist", "character")
KIND_LABELS: dict[str, str] = {"assist": "辅助 Mod", "character": "角色 Mod"}


def kind_gate(kind: str) -> dict[str, Any] | None:
    if kind in MOD_KINDS:
        return None
    return {"ok": False,
            "message": msg("mod.kind_unsupported")}


def kind_meta(existing: dict[str, Any], kind: str, *, mod_id: str,
              mod_name: str) -> dict[str, Any]:
    """类型写进 sidecar：kind 一写，扫描时**显式 meta 优先于自动识别**。

    移成辅助 Mod 时顺手清掉角色归属（辅助不参与同角色互斥）；移回皮肤 Mod 时**不动**
    group —— 让用户自己再选一次归属，别替他猜。
    """
    payload = dict(existing)
    payload["kind"] = kind
    if kind == "assist":
        payload.pop("character", None)
    payload.setdefault("id", mod_id)
    payload.setdefault("name", mod_name)
    return payload


def kind_log(kind: str, mod_name: str) -> str:
    return msg("mod.kind_log", label=KIND_LABELS.get(kind, kind), name=mod_name)


def group_choice(group: Any, *, allowed: Iterable[str],
                 fallback: str) -> tuple[str, dict[str, Any] | None]:
    """辅助分组：留空 = 其它辅助；不在白名单里就明确拒绝（并把可选值报出来）。"""
    values = [str(item) for item in allowed]
    text = str(group or "").strip() or fallback
    if text not in values:
        return "", {"ok": False,
                    "message": msg("mod.group_invalid", text=text, values=" / ".join(values))}
    return text, None


def group_meta(existing: dict[str, Any], group: str, *, mod_id: str,
               mod_name: str) -> dict[str, Any]:
    """辅助分组要写三件事：类型=辅助、分组=选中的那个、**角色清空**。

    character 必须清：老 bug 曾把分组名当角色名写进去（角色表里凭空多出一个「加载页与
    壁纸」），而辅助 Mod 本来就不属于任何角色。
    """
    payload = dict(existing)
    payload["kind"] = "assist"
    payload["group"] = group
    payload["character"] = ""
    payload.setdefault("id", mod_id)
    payload.setdefault("name", mod_name)
    return payload


def group_log(mod_name: str, group: str) -> str:
    return msg("mod.group_log", name=mod_name, group=group)


def character_gate(character: str, *, reserved: Iterable[str]) -> dict[str, Any] | None:
    """**分组名不许当角色写**（2026-10-03 实测：角色表里凭空多出一个叫「加载页与壁纸」的
    角色）—— 分组名走 set_mod_group，这里只收角色名。"""
    if character in [str(item) for item in reserved]:
        return {"ok": False,
                "message": msg("mod.character_is_group_name", character=character)}
    return None


def character_meta(existing: dict[str, Any], character: str, *, mod_id: str,
                   mod_name: str) -> dict[str, Any]:
    """角色归属：group 与 character 一起写（空串 = 未分类，壁纸类 Mod 本就不属于任何角色）。"""
    payload = dict(existing)
    payload["group"] = character
    payload["character"] = character
    payload.setdefault("id", mod_id)
    payload.setdefault("name", mod_name)
    return payload


def character_log(mod_name: str, character: str) -> str:
    return msg("mod.character_log", name=mod_name, character=character)


# ─────────── 角色名单 / 待确认清单 ───────────

#: 扫描给「认不出角色」的 Mod 的占位名；它不该混进角色名单，否则下拉里多一个假角色。
UNCATEGORIZED = "未分类"


def known_characters(base: Iterable[str], candidates: Iterable[tuple[Any, bool]]) -> list[str]:
    """可选角色名单 = 角色表 ∪ 库里出现过的分组名。

    候选是 (分组名, 是否依赖 Mod)：依赖 Mod 的分组名不进名单。
    """
    names = [str(item) for item in base]
    for group, is_dependency in candidates:
        name = str(group or "").strip()
        if name and name not in names and name != UNCATEGORIZED and not is_dependency:
            names.append(name)
    return names


#: 归属置信度落在这两档就要用户拍板（猜错的代价：同角色互斥失效，两个 Mod 同时生效崩游戏）。
PENDING_CONFIDENCES: tuple[str, ...] = ("low", "none")


def pending_row(mod: Any) -> dict[str, Any]:
    """一条「角色待确认」条目：界面下拉要 id / 名字 / 候选，还要**预识别**的默认选中项。"""
    return {
        "id": mod.id,
        "name": mod.name,
        "path": str(mod.path),
        "group": mod.group,
        "confidence": mod.char_confidence,
        "candidates": list(mod.char_candidates),
        # **预识别**（用户 2026-10-01 要求「对没法完全确定归属的 Mod 进行预识别，
        # 匹配与哪个角色相关字数最多」）：前端拿它做下拉的默认选中项 ——
        # 但黄字"角色待确认"照旧显示，必须用户点一下才算数。
        "guess": mod.char_guess,
    }


def pending_characters(rows: Iterable[tuple[dict[str, Any], bool]],
                       low: tuple[str, ...] = PENDING_CONFIDENCES) -> list[dict[str, Any]]:
    """挑出**归属不确定**的 Mod：依赖 Mod 跳过，只有 low / none 才交给用户定夺。"""
    return [entry for entry, is_dependency in rows
            if not is_dependency and str(entry.get("confidence")) in low]
