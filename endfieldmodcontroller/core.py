# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 库与控制器的门面：**只做 re-export 与端口注入**，没有第二份实现。

分层（2026-12-09 v2 重构，卡 #27）::

    core.py（本文件）             门面：调用方与测试按 `core.X` 取用；编排入口在这里注入端口
      ↓ 只调
    usecases/library/             领域：扫什么、怎么分组、生成什么（纯判断与顺序）
      ↓ 只调端口
    usecases/library/ports.py     端口（Protocol，由领域声明）
      ↑ 实现
    adapters/library_ports.py     薄转发到 mods/*
      ↓ 转发
    mods/*                        接口层：文本、ini 解析/写入/体检、文件与封面、角色数据

为什么这里还是"一堆 import + 一层 wrapper"：这是 36 个调用方与 25 个测试文件按名字
取用的**旧入口**，签名与名字漂移会变成运行时 AttributeError。真正的实现在两个子包里，
**这个文件里不再有第二份编排**：凡是带顺序或判断的入口，一律 `_build_ports()` 注入后
转给 `usecases/library/`；纯原语直接 re-export 同一批函数对象（patch 与状态共享）。

⚠️ 保留下来的模块对象（`os` / `json` / `time` / `uuid` / `hashlib` / `tempfile` / `re` /
`fsutil` / `hotkey_hints`）是**故意 re-export 的**：几十年来的调用方与测试按
`core.<模块>` 取模块对象打桩/取值，删掉就断。它们没有在本文件里被使用。
"""
from __future__ import annotations

# ⚠️ 这些 import 是**故意保留的 re-export**（`core.os` / `core.time` / `core.Path` …），
# 不是本文件的依赖：删掉会改变门面对外的东西。见文件头的说明。
import hashlib
import json
import os
import re
import tempfile
import time  # noqa: F401
import uuid
from dataclasses import asdict, dataclass, field  # noqa: F401
from pathlib import Path
from typing import Any, Callable, Iterator, Sequence  # noqa: F401

from . import fsutil  # noqa: F401
from . import hotkey_hints  # noqa: F401
from .adapters.library_ports import build_ports as _build_ports

# ── 接口层原语（同一批函数对象，不做包装）─────────────────────────────────────
from .mods import characters as _mods_characters
from .mods.characters import CHARACTERS_JSON  # noqa: F401
from .mods.constants import (  # noqa: F401
    ASSIST_FUNC_HINTS,
    ASSIST_GROUP_HIDE,
    ASSIST_GROUP_OTHER,
    ASSIST_GROUP_TEXTURE,
    ASSIST_GROUP_TOOL,
    ASSIST_HINTS,
    ASSIST_RESOURCE_DIRS,
    ASSIST_RESOURCE_EXTS,
    ASSIST_SKIP_RE,
    CHARACTER_ALIASES,
    CHARACTER_CONFLICT_MERGE,
    CONTROLLER_ACTION_VAR,
    CONTROLLER_NAMESPACE,
    CONTROLLER_VALUE_VAR,
    COVER_DIRS,
    COVER_HINTS,
    DEFAULT_DEPENDENCIES,
    DEPENDENCY_NAME_HINTS,
    GARMENT_HINTS,
    HOTKEY_LOCK_ENABLED,
    IMAGE_EXTENSIONS,
    KNOWN_BAD_DEPENDENCIES,
    LEADING_NAME_LIMIT,
    LOCKED_MOD_HOTKEY,
    MESH_DIR_HINTS,
    MESH_EXTS,
    PANEL_LIST_PREFIX,
    SKIP_WALK_DIRS,
    TEXTURE_DIR_HINTS,
    TEXTURE_EXTS,
    TOUCH_INI_NAME,
    TOUCH_MOD_HINTS,
    UI_INPUT_HINTS,
    UI_MENU_VARS,
    WALLPAPER_DIR_HINTS,
    WALLPAPER_GROUP,
    WALLPAPER_NEGATIVE_HINTS,
    _ASM_TEXT_LINE_SUFFIX,
    _ASM_TEXT_SECTION_SUFFIXES,
    _COMMANDLIST_REF,
    _COMMENT,
    _GENDER_SUFFIX_RE,
    _PANEL_BEGIN,
    _PANEL_END,
)
from .mods.errors import (  # noqa: F401
    EndfieldModControllerError,
    IniParseError,
    PathGuardError,
)
from .mods.files import (  # noqa: F401
    PathGuard,
    _direct_images,
    _pick_cover_from_dir,
    _is_group_layout,
    _is_image,
    direct_ini,
    find_cover,
    has_any_ini,
    has_mod_resources,
    iter_ini_files,
    load_sidecar,
    mod_fingerprint,
)
from .mods.ini_health import (  # noqa: F401
    find_unbalanced_asm_inis,
    ini_asm_if_unbalanced,
    sanitize_ini_control_flow,
)
from .mods.ini_parse import (  # noqa: F401
    ConstantDecl,
    IniSection,
    _CONDITION_EQ_RE,
    _CONDITION_RE,
    _CONST_RE,
    _INI_SECTION_RE,
    _KEY_RE,
    _NAMESPACE_RE,
    _RUN_RE,
    _TYPE_RE,
    _VAR_ASSIGN_RE,
    _namespace_from_ini_path,
    namespaced_section_reference,
    parse_constants,
    parse_namespace,
    split_ini,
)
from .mods.ini_write import _format_user_var, _user_var_key  # noqa: F401
from .mods.text import (  # noqa: F401
    _COMPACT_DROP_RE,
    absolute_var,
    compact_text,
    normalized_var_name,
    read_text,
    safe_name,
    sha256_text,
    stable_id,
    tsv_cell,
)

# ── 领域层纯函数（无端口，直接 re-export 同一对象）──────────────────────────
from .usecases.library.actions import (  # noqa: F401
    _common_prefix,
    _enrich_action,
    _group_action_label,
    _group_option_label,
    _humanize_action_label,
    internal_marker_vars,
)
from .usecases.library.characters import (  # noqa: F401
    _apply_gender_suffix,
    _match_in,
)
from .usecases.library.classify import (  # noqa: F401
    assist_group_of,
    fold_name,
    guess_mod_description,
    is_loading_page,
    looks_like_wallpaper,
    site_category_character,
)
from .usecases.library.deps import dependency_key_of  # noqa: F401
from .usecases.library.hotkeys import hotkey_for_mod  # noqa: F401
from .usecases.library.launchcmd import build_xxmi_launch_command  # noqa: F401
from .usecases.library.models import Action, ModInfo, PatchRecord  # noqa: F401
from .usecases.library.panel import (  # noqa: F401
    _short_var_of,
    condition_switches,
    next_step_lines,
    panel_list_section,
)
from .usecases.library.uservars import locate_d3dx_user_ini  # noqa: F401
from .usecases.library import actions as _uc_actions
from .usecases.library import characters as _uc_characters
from .usecases.library import classify as _uc_classify
from .usecases.library import controller as _uc_controller
from .usecases.library import deps as _uc_deps
from .usecases.library import hotkeys as _uc_hotkeys
from .usecases.library import launchcmd as _uc_launchcmd
from .usecases.library import panel as _uc_panel
from .usecases.library import prepare as _uc_prepare
from .usecases.library import scan as _uc_scan
from .usecases.library import touch_mod as _uc_touch
from .usecases.library import uservars as _uc_uservars

#: 「更新版角色表」的位置。**门面持有**这个变量（拆包前它就是本模块的模块级变量，
#: 测试与调用方按 `core.CHARACTERS_OVERRIDE` 读它、也会 `monkeypatch.setattr(core, …)`），
#: 真正的读取方是接口层 —— 所以每次进入前用 `_sync_character_state()` 送过去。
CHARACTERS_OVERRIDE: Path | None = None

#: 门面**转发读**的活跃全局（键是门面上的名字，值是"真正的所有者"）。
_LIVE_GLOBALS = {
    "_CHARACTER_ALIAS_CACHE": (_mods_characters, "_CHARACTER_ALIAS_CACHE"),
    "_COMPACT_ALIAS_CACHE": (_mods_characters, "_COMPACT_ALIAS_CACHE"),
}


def _sync_character_state() -> None:
    """把门面这一份角色表状态（override + 两个缓存）同步给接口层。

    为什么需要它：拆包前这三样都是**本模块的模块级变量**，测试按
    `monkeypatch.setattr(core, "CHARACTERS_OVERRIDE" / "_CHARACTER_ALIAS_CACHE", …)`
    清理它们（`tests/library/test_character_sync.py`）。打桩打在门面上，只有"门面是
    唯一入口"时才真正生效 —— 否则实现模块里那份不会被清，用例就成了假绿。

    `_CHARACTER_ALIAS_CACHE` / `_COMPACT_ALIAS_CACHE` **只在门面 globals 里出现**
    （未打桩时由 `__getattr__` 转发读接口层那份，值始终是真相），所以判据是
    "名字在不在本模块的 globals 里"：在 = 被显式设置过，才同步过去。
    """
    if _mods_characters.CHARACTERS_OVERRIDE != CHARACTERS_OVERRIDE:
        _mods_characters.set_characters_override(CHARACTERS_OVERRIDE)
    # 门面 globals 里的缓存**只认"清空"这一种打桩语义**（测试写的是
    # `monkeypatch.setattr(core, "_CHARACTER_ALIAS_CACHE", None)`）。
    # ⚠️ 不能把门面里那份**陈旧列表**回推给接口层：monkeypatch 的 undo 会先 getattr 记原值
    # （`__getattr__` 转发的是接口层当时的缓存），teardown 再把那份列表写回门面 globals ——
    # 于是"另一张表算出来的缓存"被永久推着用。2026-12-10 全量实测代价：
    # `Endministrator (F)` 被认不出来（拿到了 runtime 表的缓存，包内表却已复位）。
    for name in ("_CHARACTER_ALIAS_CACHE", "_COMPACT_ALIAS_CACHE"):
        if name in globals() and globals()[name] is None:
            setattr(_mods_characters, name, None)


def set_characters_override(path: Path | None) -> None:
    """切换"更新版角色表"的位置并清缓存（`character_sync` 同步完会调它）。"""
    global CHARACTERS_OVERRIDE
    CHARACTERS_OVERRIDE = Path(path) if path else None
    _mods_characters.set_characters_override(CHARACTERS_OVERRIDE)


def _ports() -> Any:
    """组合根：每次调用现造一组端口（轻量、无状态），并先把角色表覆盖位置同步过去。"""
    _sync_character_state()
    return _build_ports()


def load_character_aliases() -> list[tuple[str, tuple[str, ...]]]:
    """载入角色别名表（`[(canonical, (alias, ...)), ...]`）。"""
    _sync_character_state()
    return _mods_characters.load_character_aliases()


def character_alias_pairs() -> list[tuple[str, str]]:
    """`[(alias_lower, canonical)]`，按别名长度降序。"""
    _sync_character_state()
    return _mods_characters.character_alias_pairs()


def compact_alias_pairs() -> list[tuple[str, str]]:
    """紧凑写法（去掉分隔符）的别名对，按长度降序、去重。"""
    _sync_character_state()
    return _mods_characters.compact_alias_pairs()


def __getattr__(name: str) -> Any:
    """让 `core.CHARACTERS_OVERRIDE` 这类**可变全局**始终读到接口层的当前值。

    不能在这里 `from .mods.characters import CHARACTERS_OVERRIDE`：那是**导入时的一份
    快照**，`set_characters_override()` 改了模块里的全局之后，门面这一份还是旧值
    （`tests/library/test_character_sync.py` 直接断言它，会红）。
    """
    entry = _LIVE_GLOBALS.get(name)
    if entry is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    owner, attribute = entry
    return getattr(owner, attribute)


#: 本文件自己用的实现别名 —— **不是对外面**，不让它们出现在 `dir(core)` 里
#: （拆包前 `dir(core)` 有 164 个名字，这条守护让对外面不会悄悄变大）。
_INTERNAL = frozenset({
    "_build_ports", "_ports", "_sync_character_state", "_LIVE_GLOBALS", "_INTERNAL",
    "_mods_characters",
    "_uc_actions", "_uc_characters", "_uc_classify", "_uc_controller", "_uc_deps",
    "_uc_hotkeys", "_uc_launchcmd", "_uc_panel", "_uc_prepare", "_uc_scan", "_uc_touch",
    "_uc_uservars",
})


def __dir__() -> list[str]:
    """对外面 = 本模块的真实名字 + 上面那几个活跃全局（与拆包前逐字一致）。"""
    return sorted((set(globals()) | set(_LIVE_GLOBALS)) - _INTERNAL)


# ── 编排入口：**组合根**在这里注入端口（顺序与判断在 usecases/library，不在这）──


def scan_library(*args: Any, **kwargs: Any) -> list[ModInfo]:
    """扫描 Mod 库（布局判据与分类归组在 `usecases/library/scan.py`）。"""
    return _uc_scan.scan_library(_ports(), *args, **kwargs)


def _make_mod_info(*args: Any, **kwargs: Any) -> ModInfo:
    """把一个目录整理成 `ModInfo`（事实采集在 `usecases/library/scan.py`）。"""
    return _uc_scan._make_mod_info(_ports(), *args, **kwargs)


def infer_kind_and_group(*args: Any, **kwargs: Any) -> tuple[str, str]:
    """这个 Mod 属于哪一类、归哪一组（判据在 `usecases/library/classify.py`）。"""
    return _uc_classify.infer_kind_and_group(_ports(), *args, **kwargs)


def is_touch_mod(*args: Any, **kwargs: Any) -> bool:
    """是不是触摸形变 Mod（名字特征词 + 一层目录探测；探测经端口）。"""
    return _uc_classify.is_touch_mod(_ports(), *args, **kwargs)


def is_dependency_package(*args: Any, **kwargs: Any) -> bool:
    """是不是真正的依赖包（"名字像"且"自己不带换装资源"）。"""
    return _uc_classify.is_dependency_package(_ports(), *args, **kwargs)


def looks_like_assist(*args: Any, **kwargs: Any) -> bool:
    """是不是辅助 Mod（不换装、只改行为）。"""
    return _uc_classify.looks_like_assist(_ports(), *args, **kwargs)


def looks_like_texture_only(*args: Any, **kwargs: Any) -> bool:
    """是不是"只替换贴图、不换模型"那一类。"""
    return _uc_classify.looks_like_texture_only(_ports(), *args, **kwargs)


def looks_like_ui_mod(*args: Any, **kwargs: Any) -> bool:
    """这个 Mod 是不是自带游戏内 UI（菜单）。"""
    return _uc_classify.looks_like_ui_mod(_ports(), *args, **kwargs)


def match_character(*args: Any, **kwargs: Any) -> str:
    """目录名/元数据 → 官方中文名（匹配规则在 `usecases/library/characters.py`）。"""
    return _uc_characters.match_character(_ports(), *args, **kwargs)


def match_character_detail(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """角色匹配 + 置信度（"不确定就弹窗让用户选择"靠它）。"""
    return _uc_characters.match_character_detail(_ports(), *args, **kwargs)


def guess_character(*args: Any, **kwargs: Any) -> str:
    """预识别角色（只用于界面预选，不抬高置信度）。"""
    return _uc_characters.guess_character(_ports(), *args, **kwargs)


def infer_character_detail(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """角色归属 + 置信度（辅助 Mod 与显式分组直接算 high）。"""
    return _uc_characters.infer_character_detail(_ports(), *args, **kwargs)


def parse_mod_actions(*args: Any, **kwargs: Any) -> list[Action]:
    """抽出一个 Mod 的用户动作（解析在 `usecases/library/actions.py`）。"""
    return _uc_actions.parse_mod_actions(_ports(), *args, **kwargs)


def mod_requires_eff(*args: Any, **kwargs: Any) -> bool:
    """这个 Mod 是否是 EFF 专用格式（EFMI 不会加载）。"""
    return _uc_actions.mod_requires_eff(_ports(), *args, **kwargs)


def generate_controller_mod(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """生成 controller.ini / actions.tsv / lint（**唯一**的生成顺序在那里）。"""
    return _uc_controller.generate_controller_mod(_ports(), *args, **kwargs)


def inject_panel_lists(*args: Any, **kwargs: Any) -> list[str]:
    """把"切到下一档"注入 Mod 自己的（staging）ini。"""
    return _uc_panel.inject_panel_lists(_ports(), *args, **kwargs)


def inject_panel_lists_for_actions(*args: Any, **kwargs: Any) -> dict[str, str]:
    """给一组动作注入面板命令列表（返回 `{action.id: run = 的引用}`）。"""
    return _uc_panel.inject_panel_lists_for_actions(_ports(), *args, **kwargs)


def patch_mod_hotkeys(*args: Any, **kwargs: Any) -> list[PatchRecord]:
    """把 `[Key*]` 统一改绑到锁键（分配与还原在 `usecases/library/hotkeys.py`）。"""
    return _uc_hotkeys.patch_mod_hotkeys(_ports(), *args, **kwargs)


def restore_mod_hotkeys(*args: Any, **kwargs: Any) -> None:
    """按补丁记录还原热键。"""
    return _uc_hotkeys.restore_mod_hotkeys(_ports(), *args, **kwargs)


def set_user_var(*args: Any, **kwargs: Any) -> str:
    """写一个 d3dx_user.ini 变量（读改写与并发在 `mods/ini_write.py`）。"""
    return _uc_uservars.set_user_var(_ports(), *args, **kwargs)


def read_user_var(*args: Any, **kwargs: Any) -> str | None:
    """读一个 d3dx_user.ini 变量。"""
    return _uc_uservars.read_user_var(_ports(), *args, **kwargs)


def write_action_queue(*args: Any, **kwargs: Any) -> None:
    """把一次面板动作入队（先写动作号、再写值）。"""
    return _uc_uservars.write_action_queue(_ports(), *args, **kwargs)


def set_user_var_full(*args: Any, **kwargs: Any) -> str:
    r"""按 `$\<ns>\<var>` 全键写一个变量。"""
    return _uc_uservars.set_user_var_full(_ports(), *args, **kwargs)


def collect_required_dependency_names(*args: Any, **kwargs: Any) -> list[str]:
    """这个库要用到哪些前置（判据在 `usecases/library/deps.py`）。"""
    return _uc_deps.collect_required_dependency_names(_ports(), *args, **kwargs)


def check_dependencies(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """依赖体检报告（缺什么、多什么）。"""
    return _uc_deps.check_dependencies(_ports(), *args, **kwargs)


def build_reshade_launch_env(*args: Any, **kwargs: Any) -> dict[str, str]:
    """ReShade 的环境变量覆盖（让它留在游戏目录之外）。"""
    return _uc_launchcmd.build_reshade_launch_env(_ports(), *args, **kwargs)


# ── 触摸形变 Mod（EndfieldJiggle）：识别 + 归一 + 本地收编，**不下载、不安装** ──


def ensure_touch_mod_in_library(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """保证触摸形变 Mod **被识别进库**（缺 sidecar 补四项；旧的本地副本收编进来）。"""
    return _uc_touch.ensure_in_library(_ports(), *args, **kwargs)


def touch_mod_status(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """它在不在库、目录、版本、是否勾选（只读，供界面与自检显示）。"""
    return _uc_touch.status(_ports(), *args, **kwargs)


def prepare_runtime(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """扫描 → 按需打补丁 → 生成控制器 → 依赖体检（**只有这一处顺序**）。"""
    return _uc_prepare.prepare_runtime(_ports(), *args, **kwargs)


if __name__ == "__main__":  # pragma: no cover - tiny manual smoke path
    import argparse

    parser = argparse.ArgumentParser(description="EndfieldModController PoC core")
    parser.add_argument("--library", default="library")
    parser.add_argument("--mods-root", default="runtime/EFMI/Mods")
    parser.add_argument("--runtime", default="runtime")
    parser.add_argument("--patch", action="store_true",
                        help="改写 Mod 自带热键为锁键（默认不改，见 prepare_runtime）")
    parser.add_argument("--dry-run", action="store_true")
    ns = parser.parse_args()
    result = prepare_runtime(
        Path(ns.library),
        Path(ns.mods_root),
        Path(ns.runtime),
        patch=ns.patch,
        dry_run=ns.dry_run,
    )
    print(json.dumps({
        "mod_count": len(result["mods"]),
        "patch_count": len(result["patch_records"]),
        "action_count": len(result["actions_manifest"]["actions"]),
        "dependency_report": result["dependency_report"],
    }, ensure_ascii=False, indent=2))
