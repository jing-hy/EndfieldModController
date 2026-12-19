# SPDX-License-Identifier: AGPL-3.0-only
r"""DLSS5 的**底座文件**：目录里该有的东西、shader 与贴图依赖。

判据全部是"文件在不在 / 内容与随包基准是否一致"，动作只有三种：补、重铺、如实报。
三件套缺一个，ReShade 侧就是 `DLSS5_Feed.fx is not loaded` 或编译报错，
而用户看到的是"DLSS5 没启动"。
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any, Callable

from ...selfcheck.constants import (
    DLSS5_FEED_EFFECT,
    DLSS5_REQUIRED_FILES,
    DLSS5_SHADER_FILES,
)
from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def check_dlss5_dir(ports: _ports.Ports, config: Any, report: Report,
                    log: Callable[[str], None] | None = None) -> None:
    r"""DLSS5 目录里该有的文件（缺了先找素材、再联网补，都不行才如实报）。"""
    dlss5 = config.dlss5_path
    if not ports.files.is_dir(dlss5):
        report.add("dlss5_dir", False, f"DLSS5 目录不存在: {dlss5}", manual=True)
        return

    for name in DLSS5_REQUIRED_FILES:
        target = dlss5 / name
        if ports.files.is_file(target):
            report.add(f"dlss5:{name}", True, "已就位")
            continue
        # 被单独停用（挪到 _disabled）的插件不算缺失
        if ports.files.is_file(dlss5 / "_disabled" / name):
            report.add(f"dlss5:{name}", True, "已按开关停用（在 _disabled 目录）")
            continue
        source = ports.files.find_file(config, name)
        if source is not None and name.lower() == "d3d12.dll":
            # ⚠️ 不是所有叫 `d3d12.dll` 的都是 ReShade 底座：反馈者游戏目录里那份 157,520 B 的
            #    就不是（程序当时判"内容不像 ReShade 载荷"并跳过，那个判断是对的）。往 DLSS5
            #    目录里复制一份错的底座，会把"明摆着缺文件"变成"补齐了却更查不出来"。
            if not ports.components.looks_like_reshade_dll(source):
                source = None
        if source is None:
            # ⑧ **本机别处都没有 ⇒ 直接联网补齐**（2026-10-04 用户要求①）：`d3d12.dll` /
            #    `dlss5-feed.addon64` **不随包分发**，所以"只找本地素材"这条路上它们永远补不上
            #    ⇒ 用户看到的就是"填错目录 / 组件不全 ⇒ 注入链静默失效 + 一句提示"。
            #    现在：能下就下（判据与依赖页共用 `dlss5_fetcher.COMPONENTS`），下不动才退回
            #    原来那句清楚的手动指引。
            key = ports.packages.component_key_for_file(name)
            if key:
                try:
                    outcome = ports.packages.install_component(config, key, log=log)
                    if ports.files.is_file(target):
                        report.add(f"dlss5:{name}", True,
                                   f"已联网下载补齐（组件 {key}）", fixed=True)
                        report.action(f"下载补齐 {name}")
                        continue
                    detail = ""
                    if isinstance(outcome, dict):
                        detail = str(outcome.get("message") or "")
                    report.add(f"dlss5:{name}", False,
                               f"缺失，联网补齐失败{('：' + detail) if detail else ''}"
                               "（可到「依赖」页重试）", manual=True)
                    continue
                except Exception as exc:  # noqa: BLE001
                    report.add(f"dlss5:{name}", False,
                               f"缺失，联网补齐失败: {exc}（可到「依赖」页重试）", manual=True)
                    continue
            # ⚠️ 说清"这是**缺下载**，不是坏了"（2026-10-04 用户实测）：
            # 他点「自动修复」后依然报 `dlss5:d3d12.dll / dlss5:dlss5-feed.addon64 缺失且找不到
            # 素材来源`，看起来像"修不好"。其实这两个文件上游都有（ReShade 官网 / DLSS5-Feeder），
            # 只是**修复这条路只找本地随包素材、不联网**。文案要点明这一点，好让前端/用户
            # 知道该去依赖页下载（判据 `dlss5_fetcher.downloadable_file_names()`）。
            downloadable = name.lower() in ports.packages.downloadable_names()
            report.add(
                f"dlss5:{name}", False,
                (f"缺失（有公开上游，**可到「依赖」页联网下载补齐**）: {name}" if downloadable
                 else f"缺失且找不到素材来源: {name}"),
                manual=True,
            )
            continue
        try:
            ports.files.copy(source, target)
        except OSError as exc:
            report.add(f"dlss5:{name}", False, f"复制失败: {exc}", manual=True)
            continue
        report.add(f"dlss5:{name}", True, f"已从 {source.parent} 补齐", fixed=True)
        report.action(f"补齐 {name}")

    plugin = ports.files.find_plugin(config)
    if plugin is None:
        report.add("dlss5:plugin", False, "找不到 RenoDX-DLSS5 插件(renodx-dlss5*.addon64)", manual=True)
    elif plugin.parent != dlss5 and plugin.parent != (dlss5 / "_disabled"):
        dest = dlss5 / plugin.name
        try:
            ports.files.copy(plugin, dest)
            report.add("dlss5:plugin", True, f"已从 {plugin.parent} 补齐 {plugin.name}", fixed=True)
            report.action(f"补齐 {plugin.name}")
        except OSError as exc:
            report.add("dlss5:plugin", False, f"复制 {plugin.name} 失败: {exc}", manual=True)
    else:
        report.add("dlss5:plugin", True, plugin.name)

    # shader 包：只看关键 shader 是否在
    feed_fx = dlss5 / "reshade-shaders" / "Shaders" / DLSS5_FEED_EFFECT
    if ports.files.is_file(feed_fx):
        report.add("dlss5:shaders", True, "reshade-shaders 已就位")
    else:
        source_zip = None
        for directory in ports.files.source_dirs(config):
            candidate = directory / "reshade-shaders.zip"
            if ports.files.is_file(candidate):
                source_zip = candidate
                break
            parent_zip = directory.parent / "reshade-shaders.zip"
            if ports.files.is_file(parent_zip):
                source_zip = parent_zip
                break
        if source_zip is None:
            # DLSS5_Feed.fx 等关键 shader 会由随后的 check_dlss5_shaders 从随包资产补齐，
            # 这里不再提前记假红灯。
            has_local_feed = any(
                ports.files.is_file(d / "shaders" / DLSS5_FEED_EFFECT)
                or ports.files.is_file(d / DLSS5_FEED_EFFECT)
                for d in ports.files.source_dirs(config)
            )
            if has_local_feed:
                report.add("dlss5:shader_deps", True, "等待随包 shader 资产补齐")
            else:
                report.add("dlss5:shader_deps", False,
                           "reshade-shaders 缺失且找不到 reshade-shaders.zip", manual=True)
        else:
            try:
                # 同名文件先留备份（U6）：这个包里含 ReShade.ini / d3d12.dll，
                # 用户可能手改过、或换过别的版本
                backed = ports.files.extract_zip_with_backup(source_zip, dlss5)
                note = f"已从 {source_zip.name} 解压恢复"
                if backed:
                    note += f"（{len(backed)} 个同名文件已备份为 .mc.bak）"
                report.add("dlss5:shader_deps", True, note, fixed=True)
                report.action("解压恢复 reshade-shaders")
            except (OSError, zipfile.BadZipFile) as exc:
                report.add("dlss5:shader_deps", False, f"解压失败: {exc}", manual=True)


def check_dlss5_shaders(ports: _ports.Ports, config: Any, report: Report,
                        log: Callable[[str], None] | None = None) -> None:
    r"""DLSS5 需要的 shader 与 ReShade 标准头必须在位、Textures 目录必须存在。"""
    if not config.dlss5_injection:
        report.add("dlss5:shader_deps", True, "DLSS5 已在启动页关闭（跳过 shader 依赖检查）")
        return
    root = config.dlss5_path / "reshade-shaders"
    # ⚠️ **不能用 `Path(__file__).resolve().parents[1]`** —— 打包成单文件 exe 后 `__file__`
    # 指向 PyInstaller 的临时解压目录（`sys._MEIPASS`），而 assets 既没打进 exe、也不在那里，
    # 于是 exe 版**永远补不上 shader 标准头**，用户看到的就是
    # `Failed to compile 'DLSS5_Feed.fx': preprocessor error: could not open included file
    #  'ReShade.fxh'`（2026-09-29 实测）。`assets` 和 config.json / runtime / library 一样位于
    # **数据根**（exe 所在目录），所以走 `config.base_dir`。
    base_dir = getattr(config, "base_dir", None) or ports.files.project_root()
    project_assets = Path(base_dir) / "assets" / "dlss5"
    sources = [project_assets / "shaders", root / "Shaders"]
    sources = [p for p in sources if ports.files.is_dir(p)]

    missing: list[str] = []
    installed: list[str] = []

    for relative in DLSS5_SHADER_FILES:
        target = root.joinpath(*relative)
        source = next((base.joinpath(*relative[1:]) for base in sources
                       if ports.files.is_file(base.joinpath(*relative[1:]))), None)
        if ports.files.is_file(target):
            # ★★ **"文件存在"不等于"内容正确"**（2026-10-13 修，用户现场就是这个）：
            #    本机实测 `runtime\dlss5\reshade-shaders\Shaders\DLSS5_Feed.fx` 是 **5,342 B**
            #    的旧版，而随包 `assets\dlss5\shaders\DLSS5_Feed.fx` 是 **52,600 B**。
            #    旧逻辑 `if target.is_file(): continue` 只看"在不在" ⇒ 永远不修、
            #    界面一路"shader 依赖就绪"，用户看到的却是 shader 行为异常/编译报错。
            #    现在按**随包基准的大小**比对，不一致就备份后重铺（留 `.mc.bak-<时间戳>` 可回滚）。
            if source is None:
                continue
            try:
                if ports.files.stat_size(target) == ports.files.stat_size(source):
                    continue
                stamp = ports.observe.now_stamp()
                ports.files.replace(target, target.with_name(f"{target.name}.mc.bak-{stamp}"))
                ports.files.copy(source, target)
                installed.append("/".join(relative) + "（内容与随包不一致，已重铺）")
                report.action(f"重铺 DLSS5 shader 依赖 {relative[-1]}（与随包资产不一致）")
            except OSError as exc:
                missing.append(f"{'/'.join(relative)}（重铺失败: {exc}）")
            continue
        if source is None:
            missing.append("/".join(relative))
            continue
        try:
            ports.files.mkdir(target.parent)
            ports.files.copy(source, target)
            installed.append("/".join(relative))
            report.action(f"补齐 DLSS5 shader 依赖 {relative[-1]}")
        except OSError as exc:
            missing.append(f"{'/'.join(relative)}（写入失败: {exc}）")

    # Textures：**逐个贴图核对**（2026-10-13 修）。
    # 现场（用户反馈的机器，ReShade 日志原文）：
    #     ERROR | Source 'AreaLUT.png' for texture 'v_areaLUT' was not found in any of the
    #             texture search paths!
    # 而那台机器 `Textures\` 目录**在、里面也有别的贴图** —— 旧判据只问"目录存在且有文件"
    # ⇒ 一路显示"纹理就绪"，谁都查不出来（用户的原话：「文件夹有问题，但在这个软件上却
    # 显示完整，导致一直排查不出来，应该有个 bug」）。
    # 现在以**随包 `assets\dlss5\textures` 为基准**逐个核对：缺的补、大小不符的备份后重铺。
    textures = root / "Textures"
    try:
        ports.files.mkdir(textures)
    except OSError as exc:
        missing.append(f"Textures 目录（创建失败: {exc}）")
    texture_sources = [project_assets / "textures", root / "Textures"]
    texture_base = next((p for p in texture_sources
                         if ports.files.is_dir(p) and ports.files.list_dir(p)), None)
    missing_textures: list[str] = []
    added_textures: list[str] = []
    patched_textures: list[str] = []
    if texture_base is None:
        # 连基准都没有（随包 assets 不全、别处也没有）⇒ 如实报出，别假装"就绪"。
        try:
            if not ports.files.list_dir(textures):
                missing_textures.append("Textures（没有任何可用的贴图来源）")
        except OSError:
            missing_textures.append("Textures（目录不可读）")
    else:
        for item in ports.files.list_dir(texture_base):
            if not ports.files.is_file(item):
                continue
            target = textures / item.name
            try:
                if ports.files.is_file(target) and ports.files.stat_size(target) == ports.files.stat_size(item):
                    continue
                if ports.files.is_file(target):
                    stamp = ports.observe.now_stamp()
                    ports.files.replace(target, target.with_name(f"{target.name}.mc.bak-{stamp}"))
                    patched_textures.append(item.name)
                else:
                    added_textures.append(item.name)
                ports.files.copy(item, target)
            except OSError as exc:
                missing_textures.append(f"{item.name}（写入失败: {exc}）")
    if added_textures or patched_textures:
        report.action(
            f"补齐 DLSS5 纹理（新增 {len(added_textures)} 个、内容不符重铺 "
            f"{len(patched_textures)} 个 → reshade-shaders\\Textures）")
        if log:
            _log(log, "DLSS5 纹理补齐: 新增 " + ("、".join(added_textures) or "无")
                      + "；重铺 " + ("、".join(patched_textures) or "无"))
    missing.extend(missing_textures)

    if missing:
        report.add("dlss5:shader_deps", False,
                   "缺少 DLSS5 shader 依赖（会导致 ReShade 编译出错）: " + "、".join(missing),
                   manual=True)
    else:
        report.add("dlss5:shader_deps", True,
                   f"DLSS5 shader 依赖就绪（本轮补齐 {len(installed)} 个）" if installed
                   else "DLSS5 shader 依赖就绪（DLSS5_Feed.fx + ReShade 标准头）",
                   fixed=bool(installed))
    if log and installed:
        _log(log, f"补齐 DLSS5 shader 依赖: {', '.join(installed)}")
