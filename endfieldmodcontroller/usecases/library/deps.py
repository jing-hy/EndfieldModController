# SPDX-License-Identifier: AGPL-3.0-only
r"""依赖检查：这个库里"要用到"哪些前置，哪些没装。

判据（踩过的两个坑）：
* **注释里提到不算用到** —— 庄方宜旗袍那句 `Draw-local isolation from optional RabbitFX`
  是"声明不依赖"，早期扫全文把它当引用 ⇒ 误激活 RabbitFX ⇒ 崩在着色器编译器；
* `CommandList\<列表名>\<命令名>` 是 **ini 内部的命令引用**，不是外部依赖
  （`pre run = CommandList\SlotFix\SaveDefault` 曾把 SlotFix 误判成缺失依赖）。

`KNOWN_BAD_DEPENDENCIES` 现在**是空的**（RabbitFX 已由用户实测洗清），闸门机制保留。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from ...mods.constants import DEFAULT_DEPENDENCIES, _COMMANDLIST_REF, _COMMENT
from .models import ModInfo
from .ports import Ports

def dependency_key_of(name: str) -> str:
    """这个名字属于哪个已知依赖（`rabbitfx` / `orfix` / `slotfix`）？都不像就返回空串。

    **按"包含"匹配，不是相等**（2026-10-02 用户实测暴露的问题）：用户手动导入库的依赖包
    往往带前缀/后缀 —— `（重要前置）RabbitFX v24_3d366`、`RabbitFX -ENDMI-`、
    `（重要前置）RabbitFX+v24_3d366_2` —— 用相等匹配**永远命不中**，于是"按需激活"看着
    在跑、实际上一个依赖都进不了 staging。
    """
    lowered = str(name or "").lower()
    for key in DEFAULT_DEPENDENCIES:
        if key in lowered:
            return key
    return ""


def collect_required_dependency_names(ports: Ports, mods: Sequence[ModInfo]) -> list[str]:
    required: set[str] = set()
    known = {key.lower(): info["display"] for key, info in DEFAULT_DEPENDENCIES.items()}
    for mod in mods:
        for req in mod.requires:
            required.add(known.get(req.lower(), req))
        texts: list[str] = []
        for ini_path in ports.ini.list_files(mod.path):
            try:
                texts.append(ports.ini.read_text(ini_path))
            except OSError:
                continue
        # ① 先剔**注释**：注释里"提到"某个依赖不等于"用到"它（旗袍那句 isolation 声明
        #    直接把 RabbitFX 误激活了，见 _COMMENT 的注释）。
        haystack = _COMMENT.sub("", "\n".join(texts))
        # ② 3DMigoto 的 `CommandList\<列表名>\<命令名>` 是 **ini 内部的命令引用**，不是外部依赖。
        #    不先剔掉它，像 `pre run = CommandList\SlotFix\SaveDefault` 这样的行会让
        #    "SlotFix" 被误判成缺失依赖（2026-09-27 实测的误报来源）。
        haystack = _COMMANDLIST_REF.sub(" ", haystack).lower()
        for dep_id in DEFAULT_DEPENDENCIES:
            if dep_id.lower() in haystack:
                required.add(known[dep_id.lower()])
    return sorted(required)


def check_dependencies(ports: Ports, library_root: Path, mods: Sequence[ModInfo]) -> dict[str, Any]:
    """Return a simple dependency status report without performing network I/O."""
    deps_dir = library_root / "_deps"
    present = ({p.name.lower(): str(p) for p in ports.files.subdirs(deps_dir)}
               if ports.files.is_dir(deps_dir) else {})
    required = collect_required_dependency_names(ports, mods)
    return {
        "required": required,
        "present": present,
        "missing": [r for r in required if r.lower() not in present],
        "unknown": [r for r in required if r.lower() not in DEFAULT_DEPENDENCIES],
    }

