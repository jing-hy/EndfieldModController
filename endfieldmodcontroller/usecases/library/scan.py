# SPDX-License-Identifier: AGPL-3.0-only
"""库扫描：扫出一个 Mod 的**全部事实**（元数据、封面、sidecar、指纹、动作）。

支持三种布局::

    library/<Mod>/
    library/<角色>/<Mod>/
    library/_deps/<依赖>/

一个顶层目录算"按角色分组"，只有它**自己没有** .ini/封面、且至少有一个直接子目录带 .ini。
否则它就是**一个 Mod**（包裹层原样保留）。

⚠️ 两条产品语义在这里：**重复副本只标注、绝不自动删**；**穿透只有一个子目录的包裹层**
（否则同一个 Mod 被扫成两条，界面上出现两个同名条目、还会同时进 staging）。

扫描本身不下判断：分类归 `classify`、角色归 `characters`、动作归 `actions`。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...mods.constants import LEGACY_CHARACTER_NAMES
from ...mods.text import stable_id
from .actions import mod_requires_eff, parse_mod_actions
from .characters import infer_character_detail
from .classify import infer_kind_and_group, is_touch_mod, looks_like_ui_mod
from .models import ModInfo
from .ports import Ports

def scan_library(ports: Ports, library_root: Path, mods_root: Path) -> list[ModInfo]:
    """Scan a flat or grouped mod library.

    Supported layouts::

        library/<Mod>/
        library/<Character>/<Mod>/
        library/_deps/<Dependency>/

    A top-level directory is treated as a character group only when it contains
    no direct .ini/cover and has at least one immediate child with direct .ini.
    Otherwise it is treated as a single mod (wrapper folders are preserved).
    """
    library_root = library_root.resolve()
    mods_root = mods_root.resolve()
    mods: list[ModInfo] = []
    if not ports.files.is_dir(library_root):
        return mods

    for entry in ports.files.subdirs(library_root):
        if entry.name.startswith("."):
            continue
        if entry.name.lower() == "_deps":
            for dep in ports.files.subdirs(entry):
                if not ports.files.has_any_ini(dep):
                    continue
                meta = ports.files.load_sidecar(dep)
                mods.append(_make_mod_info(ports, dep, dep, "_deps", "dependency", meta, mods_root))
            continue
        if entry.name.lower() in {"_endfieldmodcontroller_managed", "endfieldmodcontrollermanaged"}:
            continue

        if ports.files.is_group_layout(entry):
            children = [child for child in ports.files.subdirs(entry)
                        if ports.files.has_any_ini(child)]
            # **穿透"只有一个子目录"的包裹层**（2026-10-01 用户要求 B）：很多包被**整包**拷进
            # 库时会多包一层（`<包名>/<真 Mod>/…`）。只有一个子目录时那不是"按角色分组"，而是
            # "多包了一层" —— 若仍按分组处理，同一个 Mod 会被扫成**两条**（真实案例：
            # `library\Hide UI＆UID` 与 `library\【辅助】隐藏UI和UID_alt加1\Hide UI＆UID`
            # 各算一个，界面上出现两个同名条目、还会同时进 staging）。这里把它当**一个 Mod**，
            # 名字取里层目录名（与"导入 zip"得到的结果一致）；**只改扫描视角，不动文件系统**。
            # 子目录 ≥2 个时仍按"分组布局"处理（那才是 `library/<角色>/<Mod>/`）。
            if len(children) == 1:
                children = [children[0]]     # 包裹层 → 当作"一个 Mod"，不再按分组展开
            for child in children:
                meta = ports.files.load_sidecar(child)
                # 包裹层（只有一个子目录）时**不带外层包名**参与识别 —— 否则组名/角色会取到
                # 包名（实测：`【辅助】隐藏UI和UID_alt加1` 这种归档名会被当成 group）。
                parts = [child.name] if len(children) == 1 else [entry.name, child.name]
                kind, group = infer_kind_and_group(ports, parts, meta, child)
                mods.append(_make_mod_info(ports, child, child, group, kind, meta, mods_root,
                                           char_detail=infer_character_detail(ports, parts, meta, kind)))
            continue

        has_ini = ports.files.has_any_ini(entry)
        shader_only = (not has_ini) and ports.files.is_dir(entry / "ShaderFixes")
        if not has_ini and not shader_only:
            continue
        meta = ports.files.load_sidecar(entry)
        parts = [entry.name]
        if shader_only:
            kind, group = "assist", str(meta.get("group") or "隐藏界面")
        else:
            kind, group = infer_kind_and_group(ports, parts, meta, entry)
        mods.append(_make_mod_info(ports, entry, entry, group, kind, meta, mods_root,
                                   char_detail=infer_character_detail(ports, parts, meta, kind)))

    # **重复副本标注**（2026-10-01 用户要求 B）：内容指纹相同的 Mod 只**标注**、
    # 绝不自动删（真实案例：`Hide UI＆UID` 在库里被放了两份 → 界面上两个同名条目、
    # 还会同时进 staging）。标注由前端显示成"与「X」内容相同（重复副本）"。
    first_by_fingerprint: dict[str, ModInfo] = {}
    for mod in mods:
        fingerprint = ports.files.mod_fingerprint(mod.path)
        if not fingerprint:
            continue
        seen = first_by_fingerprint.get(fingerprint)
        if seen is None:
            first_by_fingerprint[fingerprint] = mod
        else:
            mod.duplicate_of = seen.name
    return mods


def _make_mod_info(
    ports: Ports,
    source_root: Path,
    mod_root: Path,
    group: str,
    kind: str,
    meta: dict[str, Any],
    mods_root: Path,
    char_detail: dict[str, Any] | None = None,
) -> ModInfo:
    source_resolved = source_root.resolve()
    mod_resolved = source_resolved if mod_root == source_root else mod_root.resolve()
    name = str(meta.get("name") or source_root.name)
    mod_id = str(meta.get("id") or stable_id(str(source_resolved), name))
    # **辅助 mod 不参与同角色互斥**（用户 2026-10-01）：它的 conflict_group 用自身路径，
    # 每个辅助 mod 独占一组 —— 于是"隐藏 UI"能和任意角色服装同时生效，多个辅助 mod
    # 也能一起开；否则它们会共用 group（例如都以目录名为组）而互相挤掉。
    if kind == "assist":
        conflict_group = f"assist:{source_resolved}"
    else:
        conflict_group = str(meta.get("conflict_group") or meta.get("character") or group)
        # 男女管理员已合并为同一角色「管理员」⇒ 旧名统一归到同一互斥组。
        conflict_group = LEGACY_CHARACTER_NAMES.get(conflict_group, conflict_group)
    requires = meta.get("requires") or meta.get("dependencies") or []
    if isinstance(requires, str):
        requires = [requires]
    # ⚠️ **自带 UI（游戏内菜单）的 Mod 不把动作送进 ReShade 面板**
    # （2026-10-03 用户：「有 ui 就…**那个 mod 不加入 reshade 的界面里**」）。
    # 这类 Mod 的 actions 绝大多数是"菜单怎么操作"（导航/点击/翻页），
    # 实测那个模块化菜单包被提取出 **63 条**、还有大量重复 —— 塞进面板毫无意义，
    # 而且面板发它的"键"还会和鼠标/手柄操作打架。它自己就有菜单，用户直接用它。
    if looks_like_ui_mod(ports, mod_root, [group or "", str(meta.get("name", ""))], meta):
        actions = []
    else:
        actions = parse_mod_actions(ports, mod_root, mods_root)
    requires_eff = mod_requires_eff(ports, mod_root)
    cover = ports.files.find_cover(source_root, mod_root, meta)
    meta_path = next(
        (base / n for base in (source_root, mod_root)
         for n in ("mod.meta.json", "mod_info.json", "mod.yaml", "mod.yml")
         if ports.files.is_file(base / n)),
        None,
    )
    detail = char_detail or {}
    return ModInfo(
        # 触摸形变 Mod（EndfieldJiggle）的标注：辅助页据此显示「自己到上游下载」。
        # ⚠️ 只对 kind=assist 探目录（判据在 classify.is_touch_mod），避免给每个服装
        #    Mod 都做一次目录探测 —— 探目录本身也走端口。
        is_touch=(is_touch_mod(ports, mod_root, (group or "", name))
                  if kind == "assist" else False),
        requires_eff=requires_eff,
        id=mod_id,
        name=name,
        path=mod_resolved,
        group=group,
        kind=kind,
        conflict_group=conflict_group,
        char_confidence=str(
            detail.get("confidence") or ("high" if group and group != "未分类" else "none")
        ),
        char_candidates=[str(c) for c in (detail.get("candidates") or [])],
        char_guess=str(detail.get("guess") or ""),
        requires=[str(x) for x in requires],
        source=str(meta.get("source") or ""),
        source_id=str(meta.get("source_id") or ""),
        site_category=str(meta.get("site_category") or ""),
        site_category_root=str(meta.get("site_category_root") or ""),
        source_page=str(meta.get("source_page") or ""),
        actions=actions,
        meta_path=meta_path,
        cover_path=cover.resolve() if cover else None,
        source_root=source_resolved,
    )

