# SPDX-License-Identifier: AGPL-3.0-only
r"""DLSS5 的 ReShade preset：必须启用哪两条 technique、运动矢量来源对不对。

这是一个**静默失效**的重灾区：preset 缺失 / technique 未启用 / `DLSS5_MV_PROVIDER`
被打回 0，面板上表现都一样（NGX hook 建不出来、成功 NR 帧 0），而文件看着都齐。
所以判据必须严（`"出现过"不算数`），动作必须**就地增补**（绝不整体重写）。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

from ...selfcheck.constants import (
    DLSS5_FEED_EFFECT,
    DLSS5_MV_PROVIDER_LAUNCHPAD,
    DLSS5_PRESET_TECHNIQUES,
    DLSS5_PROVIDER_EFFECT,
)
from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def check_dlss5_preset(ports: _ports.Ports, config: Any, report: Report,
                       log: Callable[[str], None] | None = None) -> None:
    r"""DLSS5 的 ReShade preset 必须存在、且启用 `DLSS5_Feed`。

    2026-09-27 查到的一个「静默失效」：`ReShade.ini` 里 `PresetPath` 指向的
    `ReShadePreset.ini` **缺失**时，ReShade 不会启用任何 technique —— 而 DLSS5 addon
    **只在 `DLSS5_Feed` technique 执行之后**才会去调 DLSS / NGX。于是面板上表现为
    「NGX Hook: 创建0 / 成功NR帧: 0 / 0xBAD00007」，看起来像插件坏了、D3D11 挡路或
    显卡不支持，实际只是没人把 technique 打开。

    `DLSS5_Feed.fx` 自身写明还要求 `MartysMods_Launchpad` 启用**且排在上面**，
    所以两条一起写、按此顺序。
    """
    if not getattr(config, "dlss5_addon_enabled", True):
        report.add("dlss5:preset", True, "DLSS5 已在启动页关闭（跳过 preset 检查）")
        return

    dlss5 = config.dlss5_path
    ini = config.dlss5_ini_path
    if not ports.files.is_file(ini):
        report.add("dlss5:preset", False, "ReShade.ini 不存在，无法确定 preset 路径", manual=True)
        return

    preset_path: Path | None = None
    try:
        for line in ports.files.read_text(ini, encoding="utf-8-sig", errors="replace").splitlines():
            stripped = line.strip()
            if stripped.startswith("PresetPath="):
                raw = stripped.split("=", 1)[1].strip()
                if raw:
                    candidate = Path(raw)
                    preset_path = (candidate if candidate.is_absolute()
                                   else dlss5 / (raw or "").lstrip(".\\/"))
                break
    except OSError as exc:
        report.add("dlss5:preset", False, f"读取 ReShade.ini 失败: {exc}", manual=True)
        return

    if preset_path is None:
        report.add("dlss5:preset", False, "ReShade.ini 里没有 PresetPath", manual=True)
        return

    body = ""
    if ports.files.is_file(preset_path):
        try:
            body = ports.files.read_text(preset_path, encoding="utf-8-sig", errors="replace")
        except OSError:
            body = ""

    # 判据必须严：**"出现过"不算数** —— 两项都要启用（`=1`）且排序里 Launchpad 在前。
    # 2026-10-01 用户报「DLSS5 又出现不开始」，日志里写着
    # `LaunchPad technique found (DISABLED)`；而旧判据只看"有没有 DLSS5_Feed@DLSS5_Feed.fx"
    # 就直接放行，所以这种"写了但没启用 / 顺序不对"的状态**永远不会被修**，
    # 用户只能看到面板 NGX Hook 创建0 / 成功NR帧 0。
    # ⚠️ **technique 全名要按 effect 的**实际相对路径**算**（2026-10-07 修，见
    #    `effect_relative_path` 的说明）：`MartysMods_LAUNCHPAD.fx` 在 `iMMERSE\` 子目录里，
    #    写 `MartysMods_Launchpad@MartysMods_LAUNCHPAD.fx` 时 ReShade 认不出 ⇒ 视为禁用 ⇒
    #    `provider MartysMods_Launchpad is installed but DISABLED` ⇒ 神经渲染 UNAVAILABLE。
    #    而旧判据只看"文本里有没有这两行"（两份都写着 `=1`）⇒ 永远报 OK、永不修复。
    shaders_root = dlss5 / "reshade-shaders" / "Shaders"
    launchpad_name = f"MartysMods_Launchpad@{ports.ini.effect_relative_path(shaders_root, DLSS5_PROVIDER_EFFECT)}"
    feed_name = f"DLSS5_Feed@{ports.ini.effect_relative_path(shaders_root, DLSS5_FEED_EFFECT)}"
    # ReShade 的 preset 里 technique 有两种写法：`Name@Effect.fx`（**列出即启用**，ReShade
    # 自己写出来的就是这种）与 `Name@Effect.fx=1`/`=0`（显式启用/禁用）。两种都要认 ——
    # 只认 `=1` 会把 ReShade 写的合法格式误判成"没启用"，于是每次启动都去"修"一遍
    # （2026-09-29 实测：ReShade 写的是不带 `=1` 的形式）。
    enabled_map: dict[str, str] = {}
    # ⚠️⚠️ **只扫 `Techniques=` 那一行**（2026-10-04 修）。
    # 原来对**整份 preset** 做正则，而 `TechniqueSorting=` / `EffectSorting=` 两行本身
    # 就是 `Name@Effect.fx` 形式、并且**列出全部 technique（含未启用的）** ——
    # 于是只要排序表里出现过 `DLSS5_Feed@DLSS5_Feed.fx`（几乎必然），它就会被记成 "1"，
    # 下面"两项都启用"的分支**恒成立** ⇒ 用户停用后自检**永远报 OK、永不修复**
    #（与注释里批判的"旧判据只看有没有就放行"是同一个洞）。
    # technique 的真实启用状态写在 `Techniques=` 行：列出即启用，也可写 `=1`/`=0`。
    techniques_line = ""
    for line in body.splitlines():
        if line.strip().startswith("Techniques="):
            techniques_line = line.split("=", 1)[1]
            break
    scan_text = techniques_line if techniques_line else body   # 老格式/空 preset 退回旧行为
    # ⚠️ 正则要让**路径里的分隔符**通过（2026-10-07 修）：`MartysMods_Launchpad@iMMERSE\
    # MartysMods_LAUNCHPAD.fx` 这种带子目录的全名，原字符类 `[\w.\-]` **匹配不到** ⇒
    # 带路径的（= ReShade 真正认的）写法会被当成"没启用"，于是自检误报"需要修复"、
    # 每轮一键启动都去改一遍。反斜杠在字符类里要转义。
    for name, value in re.findall(r"([\w.\-\\/]+@[\w.\-\\/]+\.fx)\s*(?:=\s*([01]))?", scan_text):
        enabled_map[name.replace("/", "\\")] = value or "1"
    sorting_line = ""
    for line in body.splitlines():
        if line.strip().startswith("TechniqueSorting="):
            sorting_line = line.split("=", 1)[1]
            break
    order_ok = True
    if sorting_line:
        pos_launchpad = sorting_line.find(launchpad_name)
        pos_feed = sorting_line.find(feed_name)
        order_ok = pos_launchpad != -1 and (pos_feed == -1 or pos_launchpad < pos_feed)
    # `EffectSorting` 也必须查：addon 判断 provider 能不能用，看的是 **effect list** 的顺序
    # （DLSS5_Feed.fx 说明书第 16-24 行），少了它只会得到
    # `motion-vector provider MartysMods_Launchpad is installed but DISABLED:
    #  enable it above DLSS 5 Feed.`（2026-09-29 实测）—— 而且旧判据不查它，
    # 这种状态永远不会被修。
    effect_order_line = ""
    for line in body.splitlines():
        if line.strip().startswith("EffectSorting="):
            effect_order_line = line.split("=", 1)[1]
            break
    effect_order_ok = False
    if effect_order_line:
        pos_provider = effect_order_line.find(DLSS5_PROVIDER_EFFECT)
        pos_feed_fx = effect_order_line.find(DLSS5_FEED_EFFECT)
        effect_order_ok = (pos_provider != -1
                           and (pos_feed_fx == -1 or pos_provider < pos_feed_fx))
    # **判据 = 两项都启用**（2026-10-01 修）：顺序**不再**作为"必须修复"的条件 ——
    # 我们写入的顺序和 ReShade 自己重排后的顺序都可能变，拿顺序当判据会陷入
    # "每轮一键启动都报需要修复、修完自己又判不过"的死循环：一份真实诊断包里
    # `DLSS5 preset 需要修复：… technique 顺序正确=False、effect 顺序正确=False`
    # 从 10:33 一路报到 11:09，而 DLSS5 其实完全正常（feature ready + 帧统计都有），
    # 这种日志只会把用户和排查的人一起带偏。
    # 顺序不对时**只提示**：真出问题时面板与 `dlss5-feed.log` 会写明
    # `enable it above DLSS 5 Feed`，那时再按提示手动调。
    # ★★ **还必须检查 `DLSS5_MV_PROVIDER=1` 那一行**（2026-10-06 两机对照定案）。
    #    它是**编译预处理宏**（写在 preset 的 `PreprocessorDefinitions=` 行里），决定
    #    DLSS5_Feed.fx 按哪个"运动矢量来源"编译：`1` = iMMERSE Launchpad。
    #    丢了它就按默认值 `0`（texMotionVectors）编译，而那个 provider 并没装 ⇒
    #    `motion vectors will be zero (still images only)` ⇒ NGX 建不出 feature。
    #    ⚠️ 光查 `Techniques` 检查不出这个状态（把那行删掉，`Techniques` 两项照样完好），
    #    所以必须单独判 —— 这正是"更新后仍然开不了"的那位的现场。
    preset_pp = ""
    for line in body.splitlines():
        if line.strip().startswith("PreprocessorDefinitions="):
            preset_pp = line.split("=", 1)[1]
            break
    mv_ok = f"DLSS5_MV_PROVIDER={DLSS5_MV_PROVIDER_LAUNCHPAD}" in preset_pp.replace(" ", "")
    if enabled_map.get(launchpad_name) == "1" and enabled_map.get(feed_name) == "1" and mv_ok:
        if not (order_ok and effect_order_ok):
            _log(log, "DLSS5 preset 顺序提示："
                      f"technique 顺序正确={order_ok}、effect 顺序正确={effect_order_ok} —— "
                      "ReShade 会按自己的规则重排这两行，通常无碍；"
                      "若面板或 dlss5-feed.log 出现 provider DISABLED"
                      "（enable it above DLSS 5 Feed），再把 MartysMods_Launchpad 排到 DLSS 5 Feed 之前")
        report.add("dlss5:preset", True,
                   f"{preset_path.name} 已启用 MartysMods_Launchpad + DLSS5_Feed"
                   "（含 DLSS5_MV_PROVIDER=1）"
                   + ("（顺序也正确）" if (order_ok and effect_order_ok)
                      else "（顺序由 ReShade 自行重排，不影响启用）"))
        return
    _log(log, "DLSS5 preset 需要修复："
              f"MartysMods_Launchpad={enabled_map.get(launchpad_name, '缺失')}、"
              f"DLSS5_Feed={enabled_map.get(feed_name, '缺失')}、"
              f"DLSS5_MV_PROVIDER={'有' if mv_ok else '★缺失'}、"
              f"technique 顺序正确={order_ok}、effect 顺序正确={effect_order_ok}")

    techniques = ",".join(DLSS5_PRESET_TECHNIQUES)
    # **就地增补，绝不整体重写**（ReShade 自己写的那份有 17 KB，含 500+ technique 排序和
    # 各效果的变量表；整体重写会把"已启用"状态一起丢掉 —— 2026-09-29 反复踩）。
    # 同时**不带 `=1`**、与 ReShade 自己写出来的格式保持一致（它认"列出即启用"）。
    updated = body or ""
    updated = ports.ini.merge_line(
        updated, "PreprocessorDefinitions",
        [f"DLSS5_MV_PROVIDER={DLSS5_MV_PROVIDER_LAUNCHPAD}"],
    )
    # provider 必须排在 DLSS5_Feed **之上**（effect list 与 technique 顺序都要）。
    # ⚠️ 2026-10-01 修正：这里原来写的是 `[feed_name, launchpad_name]`（**feed 在前**），
    #    与上面的判据、与这里的注释、与 addon 的要求**全都相反** —— 于是每轮修完自己
    #    还是判不过，日志永远在报"需要修复"。现在统一成"launchpad（provider）在前"。
    # ⚠️ **不要写 `=1`** —— 照 ReShade 自己写出来的格式（"列出即启用"）。
    # 2026-09-29 实测：手写 `DLSS5_Feed@DLSS5_Feed.fx=1` 时 addon 一直不开 session，
    # 而 ReShade 自己写成不带 `=1` 之后 `feature ready / frame delivered` 才出现。
    updated = ports.ini.merge_line(updated, "Techniques", [launchpad_name, feed_name])
    updated = ports.ini.merge_line(updated, "TechniqueSorting",
                                  [launchpad_name, feed_name], front=True)
    updated = ports.ini.merge_line(updated, "EffectSorting",
                                  [DLSS5_PROVIDER_EFFECT, DLSS5_FEED_EFFECT], front=True)
    # ⚠️⚠️ **写入前先确认目标在我们自己的地盘里**（2026-10-04 修的 U5）。
    # `preset_path` 来自 `ReShade.ini` 的 `PresetPath`，而它**可以是任意绝对路径** ——
    # 那份 ini 被第三方整合包改歪、或用户手工填了别处的路径时，这里就会往**游戏目录外面**写
    # （原来没有任何护栏，`core.PathGuard` 在生产代码里零调用）。
    # 允许的只有两处：DLSS5 目录（我们自己的 ReShade 底座）与游戏目录。
    allowed_roots = [dlss5]
    game_dir = ports.files.game_dir(config)
    if game_dir is not None:
        allowed_roots.append(Path(game_dir))
    if not any(ports.files.is_within(root, preset_path) for root in allowed_roots):
        report.add("dlss5:preset", False,
                   f"preset 路径不在 DLSS5/游戏目录内，已拒绝写入: {preset_path}", manual=True)
        return
    try:
        if body:
            backup = preset_path.with_name(f"{preset_path.name}.bak-before-fix")
            if not ports.files.is_file(backup):
                ports.files.copy(preset_path, backup)
        ports.files.mkdir(preset_path.parent)
        ports.files.write_text(preset_path, updated + "\n", encoding="utf-8", newline="\r\n")
    except OSError as exc:
        report.add("dlss5:preset", False, f"写入 preset 失败: {exc}", manual=True)
        return

    report.add(
        "dlss5:preset",
        True,
        f"已{'修复' if body else '重建'} {preset_path.name}"
        "（启用 MartysMods_Launchpad + DLSS5_Feed，保留其余内容）",
        fixed=True,
    )
    report.action(f"增补 {preset_path.name}（不覆盖 ReShade 写的内容）")
