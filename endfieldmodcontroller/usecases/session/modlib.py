# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 条目编辑的**语义**（改什么、写哪些键、什么时候失效缓存、给用户看哪句话）。

     api/mixins/mods.py        （清洗参数、读写 mod.meta.json、调 core 门面 —— "怎么动手"）
                ↓ 只依赖
     usecases/session/modlib.py（本文件：只判断、只拼载荷与文案，不碰 IO）

为什么要单独一个文件：state.py 管"界面读到的会话状态"（首屏、缓存代际、选择裁剪），
这里管"一个 Mod 条目被怎么改" —— 两块职责不同，混在一个文件里会让两边都变模糊。

⚠️ 本文件不 import 任何门面，也不 import os / shutil / pathlib（红线测试钉住）。
"""
from __future__ import annotations

from typing import Any, Iterable, Sequence

from . import ports as session_ports




def mod_not_found(mod_id: str = "") -> dict[str, Any]:
    """找不到这个 Mod：列表可能还没刷新（刚删/刚改名），顺带告诉用户下一步。"""
    if mod_id:
        return {"ok": False, "message": f"找不到 Mod：{mod_id}（刷新列表后再试）"}
    return {"ok": False, "message": "找不到这个 Mod（库里可能已删除或改名，刷新列表再看）"}


# ─────────── 拨开关 → 立刻重铺 staging ───────────


def apply_selection_busy() -> dict[str, Any]:
    """上一次同步还没结束：明确回「忙」，不排队也不假装成功。"""
    return {"ok": True, "busy": True, "message": "上一次同步还没结束，稍等一秒再拨开关"}


def apply_selection_payload(result: dict[str, Any], *, running: bool) -> dict[str, Any]:
    """把 prepare() 的结果翻成界面那句话；顺序固定：失败原因 → 生效数 → 跳过 → 保留 → 热重载。"""
    failed = result.get("ok") is False
    staged = list(result.get("staged") or [])
    kept = list(result.get("kept_manual") or [])
    skipped = list(result.get("skipped_manual_conflict") or [])
    parts: list[str] = []
    if failed:
        parts.append(str(result.get("message")
                         or "同步 EFMI 的 Mods 失败（看日志里那次 prepare 的报错）"))
    else:
        parts.append(f"已同步到 EFMI 的 Mods：本次生效 {len(staged)} 个 Mod")
    if skipped:
        parts.append("这些 Mod 在 Mods 里已有一份手动放的同名/同 namespace 目录，没有重复放置："
                     + "、".join(skipped))
    if kept:
        parts.append(f"Mods 里另有 {len(kept)} 个手动放的目录，本程序不接管、也不动它们")
    if running and not failed:
        parts.append("游戏正在运行：点「热重载」让它生效")
    return {"ok": not failed, "busy": False, "staged": staged, "kept_manual": kept,
            "skipped_manual_conflict": skipped, "game_running": bool(running),
            "message": "；".join(parts)}


# ─────────── 彻底删除 / 改名 / 换预览图 ───────────


def purge_confirmed(confirm: Any) -> bool:
    """手输 ok 才算确认（大小写与首尾空格宽容 —— 这道闸是防手滑，不是考拼写）。"""
    return str(confirm or "").strip().lower() == "ok"


def purge_gate(*, confirmed: bool, mod_found: bool, top: str, top_name: str, top_parent: str,
               library: str, is_dir: bool) -> dict[str, Any] | None:
    """彻底删除的护栏**顺序**：没确认 → 找不到 → 不在库 → 库根 → 非顶层 → 依赖目录 → 已不在。"""
    if not confirmed:
        return {"ok": False, "message": "没有确认：这个动作要在弹窗里输入 ok"}
    if not mod_found:
        return mod_not_found()
    if not top:
        return {"ok": False, "message": "这个 Mod 不在 Mod 库里，拒绝删除"}
    if top == library:
        return {"ok": False, "message": "拒绝删除：目标是 Mod 库根目录"}
    if top_parent != library:
        return {"ok": False, "message": f"拒绝删除：{top} 不是库里的顶层目录"}
    if top_name.startswith("_"):
        return {"ok": False, "message": f"拒绝删除：「{top_name}」是依赖/内部目录，不是普通 Mod"}
    if not is_dir:
        return {"ok": False, "message": f"这个目录已经不在了：{top}"}
    return None


def purge_message(mod_name: str) -> str:
    return f"已彻底删除「{mod_name}」"


def purge_log(mod_name: str, removed: str) -> str:
    return f"彻底删除 Mod: {mod_name} → {removed}"


def purge_failed(exc: Any) -> dict[str, Any]:
    return {"ok": False, "message": f"删除失败：{exc}（可能被占用，关掉游戏与资源管理器再试）"}


#: 名字里不能出现的字符（路径分隔符会把人引到别的目录，控制符会破坏 sidecar）。
RENAME_BAD_CHARS: tuple[str, ...] = ("\\", "/", ":", "*", "?", '"', "<", ">", "|", "\r", "\n", "\t")
RENAME_MAX_LEN = 80


def rename_gate(*, mod_found: bool, top_ok: bool, name: str,
                target_exists: bool) -> dict[str, Any] | None:
    """改名的护栏**顺序**：找不到 → 不在顶层 → 空 → 太长 → . / .. → 非法字符 → 重名。"""
    if not mod_found:
        return mod_not_found()
    if not top_ok:
        return {"ok": False, "message": "这个 Mod 不在 Mod 库的顶层，拒绝改名"}
    if not name:
        return {"ok": False, "message": "名字不能为空"}
    if len(name) > RENAME_MAX_LEN:
        return {"ok": False, "message": f"名字太长了（最多 {RENAME_MAX_LEN} 个字）"}
    if name in {".", ".."}:
        return {"ok": False, "message": "这个名字不能用"}
    bad = [ch for ch in RENAME_BAD_CHARS if ch in name]
    if bad:
        return {"ok": False, "message": "名字里不能有这些字符：" + " ".join(bad)}
    if target_exists:
        return {"ok": False, "message": f"库里已经有一个叫「{name}」的了，换个名字吧"}
    return None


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
    return f"重命名 Mod: {old_name} → {new_name}"


def rename_unchanged(mod_id: str, name: str, path: str) -> dict[str, Any]:
    return {"ok": True, "id": mod_id, "name": name, "path": path,
            "unchanged": True, "message": "名字没变"}


def rename_failed(exc: Any) -> dict[str, Any]:
    return {"ok": False, "message": f"改名失败（已还原）：{exc}"}


#: 换预览图认这几个后缀（与 core.find_cover 的 COVER_HINTS 同一族）。
COVER_SUFFIXES: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")


def cover_pick_gate(picked: dict[str, Any]) -> dict[str, Any] | None:
    """选图框的结果：取消不算失败（前端不弹错误框），打不开要如实说。"""
    if picked.get("ok"):
        return None
    if picked.get("cancelled"):
        return {"ok": False, "cancelled": True, "message": "已取消"}
    return {"ok": False,
            "message": str(picked.get("message") or "没能打开选择框（把图片放进 Mod 目录也可以）")}


def cover_source_gate(*, is_file: bool, suffix: str, src: str, dest_dir: str,
                      dest_ready: bool) -> dict[str, Any] | None:
    """选中的这张图能不能用：是文件 → 后缀认得 → Mod 目录还在。"""
    if not is_file:
        return {"ok": False, "message": f"选的不是文件：{src}"}
    if suffix not in COVER_SUFFIXES:
        return {"ok": False, "message": "这个格式不支持，请选 png / jpg / webp / bmp / gif"}
    if not dest_ready:
        return {"ok": False, "message": f"Mod 目录不存在：{dest_dir}（重新扫描后再试）"}
    return None


def cover_meta(existing: dict[str, Any], cover_name: str, *, mod_id: str,
               mod_name: str) -> dict[str, Any]:
    """sidecar 里写**显式** cover（优先级最高，换完立刻生效）+ 钉住 id / name。"""
    payload = dict(existing)
    payload["cover"] = cover_name
    payload.setdefault("id", mod_id)
    payload.setdefault("name", mod_name)
    return payload


def cover_log(mod_name: str, cover_name: str) -> str:
    return f"换了预览图: {mod_name} → {cover_name}"


# ─────────── 类型 / 辅助分组 / 角色归属 ───────────

#: 类型只认这两个值（assist = 辅助 Mod，character = 皮肤 Mod）。
MOD_KINDS: tuple[str, ...] = ("assist", "character")
KIND_LABELS: dict[str, str] = {"assist": "辅助 Mod", "character": "角色 Mod"}


def kind_gate(kind: str) -> dict[str, Any] | None:
    if kind in MOD_KINDS:
        return None
    return {"ok": False,
            "message": "只能移到「辅助 Mod」或「皮肤 Mod」（kind 只能是 assist 或 character）"}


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
    return f"已标记为{KIND_LABELS.get(kind, kind)}: {mod_name}"


def group_choice(group: Any, *, allowed: Iterable[str],
                 fallback: str) -> tuple[str, dict[str, Any] | None]:
    """辅助分组：留空 = 其它辅助；不在白名单里就明确拒绝（并把可选值报出来）。"""
    values = [str(item) for item in allowed]
    text = str(group or "").strip() or fallback
    if text not in values:
        return "", {"ok": False,
                    "message": f"「{text}」不是有效的辅助分组（可选：{' / '.join(values)}）"}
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
    return f"辅助分组已设定: {mod_name} -> {group}"


def character_gate(character: str, *, reserved: Iterable[str]) -> dict[str, Any] | None:
    """**分组名不许当角色写**（2026-10-03 实测：角色表里凭空多出一个叫「加载页与壁纸」的
    角色）—— 分组名走 set_mod_group，这里只收角色名。"""
    if character in [str(item) for item in reserved]:
        return {"ok": False,
                "message": (f"「{character}」是**分组名**，不是角色名 —— 请用「分类」来改它，"
                            "不要用「更改归属」")}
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
    return f"角色归属已确认: {mod_name} -> {character}"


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


def pending_characters(rows: Iterable[tuple[dict[str, Any], bool]],
                       low: tuple[str, ...] = PENDING_CONFIDENCES) -> list[dict[str, Any]]:
    """挑出**归属不确定**的 Mod：依赖 Mod 跳过，只有 low / none 才交给用户定夺。"""
    return [entry for entry, is_dependency in rows
            if not is_dependency and str(entry.get("confidence")) in low]


