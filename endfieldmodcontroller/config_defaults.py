# SPDX-License-Identifier: AGPL-3.0-only
"""配置的**纯数据**：主题白名单、数据根相对字段清单、数据根布局标志段。

这里只有常量与元组，**零判断、零 IO**（2026-12-08 v2 重构 · 卡「配置与路径」）。放在
接口层最里侧，是为了让用例层与模型都能引用同一份清单 —— 主题白名单曾经在前后端各写
一份，结果用户选的配色"存不住、下次启动被静默改回 light"（2026-10-04 的教训）。
"""
from __future__ import annotations

# 主题：**底色（明暗）与强调色分开选**（2026-11-28 用户要求）。两份白名单都必须与
# `frontend/src/store.js` 的 `THEME_BASES` / `THEME_ACCENTS` 完全一致（2026-10-04 的教训：
# 两边不一致 ⇒ 用户选的存不住、下次启动被静默改回 light）。
THEME_BASES = ("light", "dark")
THEME_ACCENTS = ("blue", "amber", "cyan", "violet", "emerald")
# 旧版把强调色当整套主题存（theme=amber/...）⇒ 读老配置时迁移成 dark + 对应强调色。
LEGACY_THEMES = {"amber": "amber", "cyan": "cyan", "violet": "violet", "emerald": "emerald"}
THEMES = THEME_BASES

# 这两个白名单是**取值约束**，不是路径：越界一律回默认值。
MOD_STORE_NSFW_VALUES = ("show", "blur", "hide")
MOD_STORE_NSFW_DEFAULT = "blur"
LANGUAGE_VALUES = ("zh", "en")
LANGUAGE_DEFAULT = "zh"

# ---------------------------------------------------------------
# 数据根自愈（2026-10-02 群反馈）
# ---------------------------------------------------------------
# 这些字段的值**本该是"相对数据根"的相对路径**，但历史上可能被写成绝对路径：
#   * `secondary_motion.import_pack` 装 sbm 时写的是 `str(tool.parent)`（绝对）；
#   * `autofill(deep=True)` 的全盘探测（XXMI / migoto / 官方启动器）返回的也是绝对路径；
#   * 前端在字段留空时会把 `detected_xxmi` 这类绝对路径回写进配置。
# 一旦用户把程序目录改名或搬走，这些"旧数据根的绝对路径"就全成了指向别处的死路径。
DATA_ROOT_RELATIVE_FIELDS = (
    "library_dir",
    "runtime_dir",
    "mod_backup_dir",
    "builtin_runtime_dir",
    "staging_mods_dir",
    "dlss5_dir",
    "reshade_dll",
    "poser_dir",
    "jiggle_efmi_dir",
    "dlss5_source_dir",
    "nvngx_assets_dir",
    "dependency_manifest",
    "secondary_motion_dir",
    "secondary_motion_dll",
    "xxmi_launcher",
    "migoto_loader",
    "official_launcher",
)
# 数据根内部的固定子目录名：绝对路径里一旦出现这些段，它后面那截就是"数据根内的布局"。
DATA_ROOT_MARKERS = ("runtime", "library", "mod-backup", "assets")

#: 兼容旧名（拆包前它们就在 `config` 里，且下划线开头，调用方按旧名取用）。
_DATA_ROOT_RELATIVE_FIELDS = DATA_ROOT_RELATIVE_FIELDS
_DATA_ROOT_MARKERS = DATA_ROOT_MARKERS
