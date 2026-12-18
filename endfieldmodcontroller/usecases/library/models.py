# SPDX-License-Identifier: AGPL-3.0-only
"""领域的数据记录：一个动作（`Action`）、一个 Mod（`ModInfo`）、一份热键补丁（`PatchRecord`）。

三个都是**纯数据**：字段 + 序列化。`ModInfo.to_dict()` 里的两处"判断"都是纯的：
`description` 只看名字（`classify.guess_mod_description`）；`is_touch` 是**扫描时**
经端口判好写进字段的（探目录属于"怎么动手"，见 `scan._make_mod_info`）——
记录本身依然可单测、可跨层传递。

⚠️ `ModInfo.to_dict()` 是**显式列字段**的：新增展示字段必须加进那个字典，否则前端
永远拿不到（历史上漏过一次）。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .classify import guess_mod_description


@dataclass
class Action:
    id: str
    mod_id: str
    mod_name: str
    label: str
    kind: str                      # cycle | toggle | command
    ini_rel: str
    section: str
    namespace: str
    var_name: str | None = None
    values: list[str] = field(default_factory=list)
    run_command: str | None = None
    run_command_full: str | None = None
    original_keys: list[str] = field(default_factory=list)
    condition: str = ""
    source: str = ""
    target_absolute: str | None = None
    description: str = ""
    wire_id: int = 0
    targets: list[str] = field(default_factory=list)
    option_values: list[list[str]] = field(default_factory=list)
    send_index: bool = False
    # ── 统一面板用的展示字段（用户 2026-10-01：「要标明原快捷键，要自动识别那个
    #    变量的名称，推测含义」）──────────────────────────────────────────────
    hint: str = ""                              # 推测含义（中文，推不出就是空）
    var_phrase: str = ""                        # 变量名清洗后的英文短语（中文推不出时的兜底）
    key_label: str = ""                         # 原快捷键可读写法：`VK_LEFT` → `←`
    char_group: str = "未分类"                  # 角色/分组，面板按它分栏
    context_tokens: list[str] = field(default_factory=list)   # 推断用的网格/资源证据

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["values"] = list(self.values)
        d["original_keys"] = list(self.original_keys)
        d["context_tokens"] = list(self.context_tokens)
        return d


@dataclass
class ModInfo:
    id: str
    name: str
    path: Path
    group: str = "未分类"
    kind: str = "character"        # character | dependency | tool | unknown
    conflict_group: str = ""
    # 角色归属的置信度：high = 可直接采用；low / none = 需要用户在界面上确认
    # （见 match_character_detail；用户需求「如果不确定就弹窗让用户选择」）
    char_confidence: str = "high"
    char_candidates: list[str] = field(default_factory=list)
    # **预识别**角色（用户 2026-10-01 要求「对没法完全确定归属的 Mod 进行预识别，
    # 匹配与哪个角色相关字数最多」）：只用于界面预选/预填，不改变 char_confidence ——
    # 卡片上那行黄字"角色待确认"照旧显示。
    char_guess: str = ""
    # **重复副本标注**（2026-10-01 用户要求 B）：如果库里存在另一个**内容指纹相同**的 Mod，
    # 这里记下那个 Mod 的名字（前端显示成"与「X」内容相同（重复副本）"）。
    # 只标注，**绝不自动删/自动移出** —— 去不去重由用户在界面上决定。
    duplicate_of: str = ""
    requires: list[str] = field(default_factory=list)
    source: str = ""
    source_id: str = ""
    # ── 网站分类（香蕉网：`Skins` / `UI` / `Other/Misc`，Skins 下还带角色名）──────────
    # 2026-10-04 由「下载时写进 sidecar」接入（写入点在 `api._write_source_sidecar`，
    # 解析在 `moddl.gamebanana_category`）。这里是**只读展示字段**：
    # ⚠️ 它**不参与** `kind` / `group` 的自动判据 —— 那是"作者投稿时自己选的"分类，
    # 拿它去改判定等于把用户库里的归属交给别人填的表单（实例：RabbitFX 挂在 Other/Misc，
    # 但它确实是配套依赖）。要用它做归类，得由用户在界面上确认。
    site_category: str = ""
    site_category_root: str = ""
    source_page: str = ""
    # 触摸形变 Mod（EndfieldJiggle）：只在 kind=assist 时才探目录，**扫描时经端口判一次**
    # （端口由扫描层持有；记录本身不摸文件系统，见 to_dict 的说明）。
    is_touch: bool = False
    requires_eff: bool = False
    actions: list[Action] = field(default_factory=list)
    meta_path: Path | None = None
    cover_path: Path | None = None
    source_root: Path | None = None

    @property
    def is_dependency(self) -> bool:
        return self.kind in {"dependency", "tool"}

    def to_dict(self, include_actions: bool = True) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "path": str(self.path),
            "group": self.group,
            "kind": self.kind,
            "conflict_group": self.conflict_group,
            # 角色归属置信度：前端靠它决定要不要弹窗让用户确认
            # （注意这里是**显式列字段**，新增字段必须加进来，否则前端永远拿不到）
            "char_confidence": self.char_confidence,
            "char_candidates": list(self.char_candidates),
            "char_guess": self.char_guess,
            # 重复副本标注（前端卡片上显示"与「X」内容相同（重复副本）"）
            "duplicate_of": self.duplicate_of,
            "requires": list(self.requires),
            "source": self.source,
            "source_id": self.source_id,
            # 网站分类（卡片上的"皮肤 / UI / 其它"徽章用它）
            "site_category": self.site_category,
            "site_category_root": self.site_category_root,
            "source_page": self.source_page,
            "cover": str(self.cover_path) if self.cover_path else "",
            "source_root": str(self.source_root) if self.source_root else "",
            # 触摸形变 Mod（EndfieldJiggle）：辅助页据此显示「自己到上游下载」的提示
            # （2026-12-12 起本程序不再代它下载，「更新到最新版」那一项已删除）。
            # ⚠️ 只对 kind=assist 判，避免给每个服装 Mod 都做一次目录探测。
            "is_touch": self.is_touch,
            "requires_eff": self.requires_eff,
            "description": guess_mod_description(self.name, self.path),
        }
        if include_actions:
            data["actions"] = [a.to_dict() for a in self.actions]
        return data


@dataclass
class PatchRecord:
    mod_id: str
    original_text: str
    patched_text: str
    rel_path: str

