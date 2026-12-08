# SPDX-License-Identifier: AGPL-3.0-only
"""配置的**一次性迁移**：老配置里躺着的显式值，靠改 dataclass 默认值动不了。

为什么要单列（2026-12-08 v2 重构 · 卡「配置与路径」）：这些都是「**只做一次**、做过就置标记」
的规则，混在加载流程里最容易出两类事故 —— ① 迁移与探测失败互相打架（探测失败也置了标记，
用户的功能就再也不会被打开）；② 后加的迁移忘了排在前一个后面。现在每个迁移一个函数、
都回答「这份配置跟过这次变更没有」，顺序只写在 load.py 一处。

三条共同纪律（都来自真实事故）：

* **探测失败一个字都不改、也不置标记**（下次启动再试）—— 绝不因为一次读取失败就把用户的
  功能关掉；
* **用户自己设过的值不动**：迁移只处理「旧判据写进去的值」，一旦标记为 True 就再也不碰；
* **标记字段本身就是记忆**：没有标记就无法区分「用户关掉的」与「旧默认写进去的」。
"""
from __future__ import annotations

from typing import Any

from ...config_defaults import (
    LANGUAGE_DEFAULT,
    LANGUAGE_VALUES,
    LEGACY_THEMES,
    MOD_STORE_NSFW_DEFAULT,
    MOD_STORE_NSFW_VALUES,
    THEME_ACCENTS,
    THEMES,
)


def apply_value_whitelists(config: Any) -> None:
    """主题 / 强调色 / NSFW / 语言四组取值白名单。

    ⚠️ **主题白名单必须与前端一致**（2026-10-04 修）：前端 `store.js` 的 `THEMES`
    有 6 套（light/dark/amber/cyan/violet/emerald），而这里只认 dark/light ⇒
    用户选「琥珀/青蓝/紫罗兰/翡翠」存进 config.json 后，**下次启动被静默改回 light**
    （设置页下拉显示「浅色」而界面还是琥珀色，两处还对不上）。
    旧配置（theme=amber/cyan/violet/emerald）迁移成「深色底 + 对应强调色」，
    不迁移的话这些用户的配色会在升级后直接变成浅色。
    """
    legacy = str(config.theme or "").strip().lower()
    if legacy in LEGACY_THEMES:
        config.theme = "dark"
        config.theme_accent = LEGACY_THEMES[legacy]
    elif config.theme not in THEMES:
        config.theme = "light"
    accent = str(getattr(config, "theme_accent", "") or "").strip().lower()
    if accent not in THEME_ACCENTS:
        config.theme_accent = "blue"
    else:
        config.theme_accent = accent
    nsfw = str(getattr(config, "mod_store_nsfw", "") or "").strip().lower()
    config.mod_store_nsfw = nsfw if nsfw in MOD_STORE_NSFW_VALUES else MOD_STORE_NSFW_DEFAULT
    lang = str(getattr(config, "language", "") or "").strip().lower()
    config.language = lang if lang in LANGUAGE_VALUES else LANGUAGE_DEFAULT


def apply_hotkey_default(config: Any) -> bool:
    """**一次性默认值迁移**（2026-10-01 用户要求「把快捷键整合设为默认开启」）。

    老配置里躺着显式的 `"hotkey_takeover": false`，光改 dataclass 默认值对它无效 ——
    所以只要这份配置**没跟过新默认**（`hotkey_default_applied` 不为 True），就把它设成
    True 并落盘标记。用户之后自己关掉开关，标记已经是 True，下次不会再被改回来。
    """
    if config.hotkey_default_applied:
        return False
    config.hotkey_takeover = True
    config.hotkey_default_applied = True
    return True


def apply_efmi_dll_order(config: Any) -> bool:
    """同族的第二次一次性默认值迁移（2026-10-04）。

    `extra_libraries_include_efmi_dll` 的策略定案为「**列，但只列当前生效 XXMI 自己那份
    loader**」（理由见字段定义处）。这条中间被改成过 False（那会让 XXMI 把自带那份补到最
    前面 ⇒ EFMI 先、ReShade 后 ⇒ **游戏起不来**，用户实测 122 秒 → 25 秒），所以老配置
    必须迁回 True。
    """
    if config.efmi_dll_order_applied:
        return False
    config.extra_libraries_include_efmi_dll = True
    config.efmi_dll_order_applied = True
    return True


def apply_gpu_defaults(ports: Any, config: Any) -> bool:
    """按**显卡支持范围**决定 DLSS5 的默认开关；只在「还没跟过当前这套范围」时执行一次。

    用户 2026-10-01 要求：「开启时检测机器，如果不是 50 系就默认关 dlss5，开启 dlss5 的
    时候弹窗说明拒绝」。理由：当时 DLSS5 首发只支持 RTX 50 系，40 系及更早在 NGX 层会被
    `0xBAD00001` 拒掉，默认开着只会让人以为坏了。

    **2026-10-05 范围扩大**（原话：「去掉所有对非 50 系的锁，换成对 a 卡和 10 系及以下和
    核显」）⇒ 判据变成「有 tensor core 的 RTX（20 系及以上）」。于是**老 40/30/20 系用户
    那份配置里的 `False` 是旧判据写进去的，必须替他们打开** —— 这就是第二个标记
    `dlss5_gpu_scope_applied` 的用途。

    ⚠️ **只动「旧判据不支持、新判据支持」那部分机器**（`sm < 120`）：
    * 50 系：旧判据本来就支持 ⇒ 现在的 `False` 只可能是**用户自己关的**，绝不覆盖；
    * A 卡 / 核显 / GTX：新判据也不支持 ⇒ 保持关闭；
    * 探测失败（读不到设备信息）：**一个字都不改、也不置标记**，下次启动再试
      —— 绝不因为一次读取失败就把用户的功能关掉。

    返回是否改动过配置（调用方据此决定要不要落盘）。读设备信息是毫秒级注册表查询且有
    进程内缓存，只在迁移那一次真正取值。
    """
    if getattr(config, "dlss5_gpu_scope_applied", False):
        return False
    # **从 adapters 自己算**，不去读 `collect()` 里的派生字段：判据只有一处
    # （`rtx_cards`），打桩测试与真实运行才会得出同一个结论。
    detected, sm = ports.environment.dlss5_gpu_scope()
    if not detected:
        return False
    config.dlss5_gpu_scope_applied = True
    config.dlss5_gpu_default_applied = True     # 旧标记一并置位，免得两条迁移互相打架
    if sm is None:
        config.dlss5_addon_enabled = False      # 新判据也不支持（A 卡 / 核显 / GTX 10/16）
    elif sm < 120:
        config.dlss5_addon_enabled = True       # 40/30/20 系：旧判据关掉的，现在替用户打开
    return True


def apply_secondary_motion_policy(ports: Any, config: Any) -> bool:
    r"""把乳摇从「proxy 顶替游戏 DLL」切到「XXMI 注入库注入」（一次性迁移）。

    ★ 2026-12-02 用户拍板（原话：「切割」）：游戏目录里的 `d3dcompiler_47.dll` /
      `vulkan-1.dll` 被 loader proxy 顶替，是 2026-11-29 那串崩溃的现场条件；改成由
      XXMI 的 `extra_libraries` 在进程启动时注入 `sbm.dll` 后，游戏目录一个文件都不动。

    只做一次（`secondary_motion_dll_policy_applied`）：
      * 用户自己填过路径 ⇒ 只置标记、**不动**他的选择；
      * 注入源里还没有 `plugin\sbm.dll` ⇒ **不填、也不置标记**（下次加载再试；这与
        `apply_gpu_defaults`「探测失败一个字都不改」同一口径）；
      * 迁移之后再清空该字段 ⇒ 标记已 True，值不会被改回来 —— 回退是用户的显式选择。

    ⚠️ 判据经 `ports.layout.sbm_injection_source`（纯布局原语 `sbm_sources`）：这里**不再**
    `from . import secondary_motion` —— 那是为压环而藏的环（乳摇要 `AppConfig`、配置要
    乳摇的布局），现在两边共用 `sbm_sources`，环已消除。
    """
    if getattr(config, "secondary_motion_dll_policy_applied", False):
        return False
    if str(getattr(config, "secondary_motion_dll", "") or "").strip():
        config.secondary_motion_dll_policy_applied = True
        return True
    available = ports.layout.sbm_injection_source(
        data_root=config.base_dir, tool_dir=config.secondary_motion_tool_dir)
    if not available:
        return False
    config.secondary_motion_dll = "sbm/sbm.dll"
    config.secondary_motion_dll_policy_applied = True
    return True

