# SPDX-License-Identifier: AGPL-3.0-only
r"""生效那份 `ReShade.ini` 的规则：缺项重建、路径改写、中文、运动矢量来源、
以及「NR 要不要等相机 hook」的那条开关。

⚠️ 这一族**每一行都有事故出处**（重建判据太少 ⇒ DLSS5 整条链不工作；只写 `Language` ⇒
第一人称没有快捷键；不写 `PreventUnloading` ⇒ 补丁装了却没生效）。改之前先看注释。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...selfcheck.constants import ENHANCER_SECTION
from . import ports as _ports
from .report import Report


def check_reshade_ini(ports: _ports.Ports, config: Any, report: Report,
                      log: Callable[[str], None] | None = None) -> None:
    r"""ReShade.ini 必须存在、含 `[endfield-enhancer]` 段、且路径指向当前 DLSS5 目录。"""
    ini = config.dlss5_ini_path
    dlss5 = config.dlss5_path
    text = ""
    if ports.files.is_file(ini):
        try:
            text = ports.files.read_text(ini, encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            report.add("reshade_ini", False, f"读取失败: {exc}", manual=True)
            return

    # ⚠️ 光有 `[endfield-enhancer]` 段**不足以**判定 ini 完好：从零环境里 ReShade.ini
    #    可能只剩各个 addon 运行时自己写进去的段（`[endfield-enhancer]` / `[INSTALL]` /
    #    `[RenoDX.DLSS5]`），**没有 `[GENERAL]`** —— 于是既没有 `EffectSearchPaths`
    #    （ReShade 不知道去哪找 shader）也没有 `PresetPath`（没有 preset），DLSS5 整条链
    #    都不工作。用户 2026-09-29 报「dlss5 还是没启动」，日志原文：
    #        DLSS5_Feed.fx is not loaded (technique/textures missing)
    #    所以这里把这些关键项一并作为"需要重建"的判据。
    needs_rebuild = (
        (not text)
        or (ENHANCER_SECTION not in text)
        or ("[GENERAL]" not in text)
        or ("EffectSearchPaths" not in text)
        or ("PresetPath" not in text)
    )
    did_rebuild = False
    if needs_rebuild:
        rebuilt_text = ports.ini.rebuild(config, text)
        if rebuilt_text is None:
            report.add("reshade_ini", False, "ReShade.ini 缺失/缺少 [endfield-enhancer] 段，且找不到可用的模板或备份", manual=True)
            return
        try:
            if ports.files.is_file(ini):
                ports.files.copy(ini, ini.with_suffix(".ini.bak-before-rebuild"))
            ports.files.write_text(ini, rebuilt_text, encoding="utf-8", newline="\r\n")
        except OSError as exc:
            report.add("reshade_ini", False, f"重建失败: {exc}", manual=True)
            return
        report.action("重建 ReShade.ini")
        text = rebuilt_text
        did_rebuild = True

    # 路径是否指向当前目录（目录被搬动过就要重写）
    if str(dlss5).lower() not in text.lower():
        rewritten = ports.ini.rewrite_paths(text, dlss5)
        try:
            ports.files.write_text(ini, rewritten, encoding="utf-8", newline="\r\n")
            text = rewritten
            did_rebuild = True
            report.action("重写 ReShade.ini 路径")
        except OSError as exc:
            report.add("reshade_ini", False, f"重写路径失败: {exc}", manual=True)
            return
    # 中文补丁（终末地EE.addon64 / renodx-endfield-enhancer.addon64）的说明书
    # （包里的 `ini文件修改内容.txt`）只写了一件事：
    #     [INSTALL]
    #     PreventUnloading=1
    # 没有它，ReShade 卸载时会把 addon 一并卸掉，表现就是"补丁装了但面板还是英文/没生效"。
    # 2026-10-01 用户反馈「第一人称中文补丁还是没打上」—— 查下来 dlss5 目录那份
    # ReSade.ini（真正生效的那份）缺这一段，而 migoto 目录那份有。
    candidate, changed = ports.ini.ensure_prevent_unloading(text)
    if changed:
        try:
            if ports.files.is_file(ini):
                backup = ini.with_name(ini.name + ".bak-before-preventunloading")
                if not ports.files.is_file(backup):
                    ports.files.copy(ini, backup)
            ports.files.write_text(ini, candidate, encoding="utf-8", newline="\r\n")
            text = candidate
            did_rebuild = True
            report.action("写入 [INSTALL] PreventUnloading=1（第一人称中文补丁要求）")
        except OSError as exc:
            report.add("reshade_ini", False, f"写入 PreventUnloading 失败: {exc}", manual=True)
            return

    # 语言：初始化就把第一人称插件与 ReShade 面板配成中文（用户 2026-10-01 要求）
    try:
        # DLSS5 的运动矢量来源：不写这个宏，运动矢量全零 ⇒ 只对静止画面有效（"不生成帧"）
        text, mv_changed = ports.ini.ensure_mv_provider(text)
        if mv_changed:
            ports.files.write_text(ini, text, encoding="utf-8", newline="\r\n")
            report.action("写入 DLSS5_MV_PROVIDER=1（运动矢量来源：iMMERSE Launchpad）")
        language_text, language_changed = ports.ini.ensure_chinese_language(text)
        if language_changed:
            if ports.files.is_file(ini):
                backup = ini.with_name(ini.name + ".bak-before-language")
                if not ports.files.is_file(backup):
                    ports.files.copy(ini, backup)
            ports.files.write_text(ini, language_text, encoding="utf-8", newline="\r\n")
            text = language_text
            report.action("写入中文语言（第一人称插件 Language=ZH）")
    except OSError as exc:  # noqa: PERF203
        report.add("reshade_language", False, f"写入中文语言设置失败: {exc}", manual=True)

    report.add(
        "reshade_ini",
        True,
        "已重建/修正 ReShade.ini（含 [endfield-enhancer] 段，路径正确）"
        if did_rebuild
        else "ReShade.ini 就绪（含 [endfield-enhancer] 段，路径正确）",
        fixed=did_rebuild,
    )


def check_defer_nr_until_camera_hook(ports: _ports.Ports, config: Any, report: Report,
                                     log: Callable[[str], None] | None = None) -> None:
    r"""把生效那份 `ReShade.ini` 的 `[RenoDX.DLSS5] NeuralUplift` 压成 **0**。

    **为什么（2026-10-05 用户在自己机器上实测定案）**：DLSS5 的 NR 若**抢在**
    「RenoDX Endfield Enhancer 装相机 hook」**之前**激活，那次 hook 会
    `error 8`（分配 hook trampoline 内存失败）装不上 ⇒ 第一人称面板报
    「不支持相机控制」。把 NR 推到相机 hook 装好之后再开，两边就都能用 ——
    用户实测原话：「现在可以使用第一人称了，而且我进游戏开了 dlss5，
    nr 帧在增加，第一人称也能用」。

    对照证据（同一台机器两次运行）：
      * 失败那次：`feature 18 created` 在 18:05:42，相机 hook 18:06:28 ❌；
      * 成功那次：相机 hook 18:22:33，`feature 18 created` 18:23:23 ✅。

    **补开 NR 的那一半**由 `nr_autostart` 在游戏运行期间自动做掉（它从 ReShade 日志里
    读出 NR 的实际快捷键，等 `Camera controls installed.` 出现后按一次）。

    ⚠️ **必须每次启动都压**：用户在游戏里开 NR 之后，插件会把 `NeuralUplift=1`
    **写回** ini，下次启动就又变成「NR 先上」⇒ 第一人称又坏（本机实测复现）。
    """
    # ★ **按「要不要用第一人称」分流**（2026-10-06）：enhancer 的相机 hook 与 NR 抢位置 ——
    #   NR 先上 ⇒ hook 装不上（`error 8`）⇒ **第一人称与相机控制都不能用**（实测现场）。
    #   * 要用第一人称 ⇒ 压 `NeuralUplift=0`，等 hook 装好后由 `nr_autostart` 补按 NR 键；
    #   * 不用 ⇒ 保持"启动就开"，NR 照样自动出帧（没有 hook 要保护）。

    _want_firstperson = ports.components.firstperson_camera_wanted(config)
    immediate = (bool(getattr(config, "start_dlss5_nr_immediately", True))
                 and not _want_firstperson)
    if not immediate and not getattr(config, "auto_enable_nr_after_camera_hook", True):
        report.add("dlss5:nr_defer", True,
                   "「神经渲染延迟到相机 hook 之后自动打开」已在设置页关闭（跳过）")
        return
    if not getattr(config, "dlss5_addon_enabled", True):
        report.add("dlss5:nr_defer", True, "DLSS5 神经渲染已在启动页关闭（跳过）")
        return
    ini = Path(config.reshade_runtime_path) / "ReShade.ini"
    if not ports.files.is_file(ini):
        report.add("dlss5:nr_defer", True, "生效那份 ReShade.ini 还不存在（跳过）")
        return
    try:
        if ports.files.stat_size(ini) > 1_048_576:
            backup = ports.files.unique_sibling(ini.with_name(ini.name + ".bloated.bak"))
            try:
                ports.files.rename(ini, backup)
                ports.files.write_text(ini, "", encoding="utf-8", newline="\r\n")
                report.add("reshade_ini:bloated", True, f"生效 ReShade.ini 异常膨胀已备份并重置（{backup.name}）", fixed=True)
                report.action(f"备份并重置异常膨胀的 ReShade.ini → {backup.name}")
            except OSError as exc:
                report.add("dlss5:nr_defer", False, f"ReShade.ini 异常巨大且重置失败: {exc}", manual=True)
                return
        text = ports.files.read_text(ini, encoding="utf-8", errors="replace")
    except OSError as exc:
        report.add("dlss5:nr_defer", False, f"读取生效 ReShade.ini 失败: {exc}", manual=True)
        return
    # ★ **启动就开**（2026-10-06 默认）：写 `NeuralUplift=1`，不再等相机 hook。
    #   保守方案（新开关设 False 时）才写 0，并仍由 `nr_autostart` 在 hook 装好后补按。
    want = "1" if immediate else "0"
    updated, changed = ports.ini.set_nr_uplift(text, want)
    if not changed:
        report.add("dlss5:nr_defer", True,
                   "神经渲染已处于「启动就开」状态" if immediate
                   else "神经渲染已处于「延迟到相机 hook 之后」状态")
        return
    try:
        ports.files.write_text(ini, updated.replace("\r\n", "\n").replace("\n", "\r\n"),
                               encoding="utf-8", newline="")
    except OSError as exc:
        report.add("dlss5:nr_defer", False, f"写入生效 ReShade.ini 失败: {exc}", manual=True)
        return
    report.add("dlss5:nr_defer", True,
               ("已把神经渲染设为**启动就开**（NeuralUplift=1）—— 不再依赖"
                "「相机 hook 装好」这个前提，不用第一人称的机器也能出帧")
               if immediate else
               ("已把神经渲染压到相机 hook 之后（NeuralUplift=0）—— 这样第一人称的相机 hook "
                "才装得上；进游戏后会自动补开 NR"), fixed=True)
