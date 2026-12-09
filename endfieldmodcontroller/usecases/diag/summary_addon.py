# SPDX-License-Identifier: AGPL-3.0-only
"""证据摘要·ReShade 插件（add-on）侧：加载结果与面板 addon 自己的日志。

2026-10-04 反馈者「ReShade 没注入」那次暴露的判据缺口（用户原话：「为什么你修了这么多轮，
还是判据不够，你能不能一次加完」）。这一批全部是"数据其实已经在现场、只是没人解析/没人列"。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ...diag.constants import ADDON_LOG_NAME
from . import clocks
from .ports import Ports
from .postmortem import try_capture

_ADDON_SCAN_DIR = re.compile(r"Searching for add-ons \(\*\.addon, \*\.addon64\) in '([^']+)'")
_ADDON_REGISTERED = re.compile(
    r'Registered add-on "([^"]+)"[^ ]* ?([^ ]*) using ReShade API version (\d+)')
_ADDON_LOAD_FAILED = re.compile(r"Failed to load add-on from '([^']+)' with error code (\d+)")
_ADDON_DUPLICATE = re.compile(
    r'Failed to register add-on, because another one with the same name \("([^"]+)"\)')
_RESHADE_HOST = re.compile(r"loaded from '([^']+)' into '([^']+)'")


def reshade_addon_summary(ports: Ports, config: Any, game_dir: Path | None) -> list[str]:
    """把每份 ReShade.log 里的**插件加载结果**提炼成几行。

    为什么单列（2026-10-04 反馈者现场）：他报"ReShade 没注入"，而包里其实躺着决定性的一行
    —— `ERROR Failed to load add-on from '…\\endfieldmodcontroller.addon64' with error code 4551!`
    —— 但**没有任何代码解析它**，于是"面板没加载"这件事在摘要里完全看不见，只能靠人肉翻
    36 KB 的日志（还得先知道该翻哪一份）。

    判据本身很直白：
      * `Registered add-on "X" …` = 加载成功；
      * `Failed to load add-on from 'P' with error code N` = **DLL 加载失败**（**不是**"文件不存在"，
        文件在不在由文件快照/目录清单回答）；
      * `Failed to register add-on … same name` = 被 ReShade 拒（同名重复，通常是 `.addon` 与
        `.addon64` 同时存在）。
    ⚠️ 这里**故意不翻译 error code 的含义** —— 它不是标准 Win32 码时乱给结论只会误导
    （同族教训：「下结论之前先找对照」）。
    """
    lines = ["", "-- ReShade 插件（add-on）加载结果（面板没出来 / DLSS5 菜单缺失时先看这里）--"]
    candidates = try_capture(ports, config, "ReShade 候选", ports.files.reshade_log_candidates,
                             config, game_dir) or []
    if not candidates:
        lines.append("（没有可读的 ReShade.log —— 采集失败，或 ReShade 从未在本机加载过）")
        return lines
    parsed_any = False
    for label, path in candidates:
        path = Path(path)
        if not ports.files.is_file(path):
            continue
        text = ports.files.read_text(path)
        if not text and ports.files.size(path) > 0:
            lines.append(f"[{label}] 读取失败: {path}")
            continue
        host = _RESHADE_HOST.findall(text)
        scan_dirs = sorted(set(_ADDON_SCAN_DIR.findall(text)))
        registered = _ADDON_REGISTERED.findall(text)
        failed = _ADDON_LOAD_FAILED.findall(text)
        duplicate = sorted(set(_ADDON_DUPLICATE.findall(text)))
        lines.append(f"[{label}] {path}")
        if host:
            lines.append(f"    ReShade 底座 : {host[0][0]}")
            lines.append(f"    注入进进程   : {host[0][1]}")
        for base in scan_dirs:
            lines.append(f"    扫描插件目录 : {base}")
        for name, _version, api in registered:
            parsed_any = True
            lines.append(f"    OK  已注册   : {name}（API {api}）")
        for target, code in failed:
            parsed_any = True
            lines.append(f"    !! **加载失败**: {target}  （error code {code}）")
        for name in duplicate:
            parsed_any = True
            lines.append(f"    !! 同名重复  : {name}（`.addon` 与 `.addon64` 同时存在会被拒）")
    if not parsed_any:
        lines.append("（日志里没有任何 add-on 加载记录：ReShade 多半还没走到扫描插件那一步）")
    return lines


def addon_log_summary(ports: Ports, config: Any, game_dir: Path | None) -> list[str]:
    """面板 addon 自己的日志（`modecontroller.addon.log`）最后若干行 + 落点候选。

    加载失败时它就是唯一的"走到哪一步"记录（DllMain 第一行就开始写），所以**平铺所有候选路径**，
    包括"哪里没有"，并明确说明"没有"意味着什么。
    """
    lines = ["", "-- 面板 addon 自己的日志（加载失败时唯一能回答“走到哪一步”的东西）--"]
    found = 0
    for label, path in ports.files.addon_log_candidates(config, game_dir):
        path = Path(path)
        if not ports.files.is_file(path):
            continue
        found += 1
        text = ports.files.read_text(path)
        size = ports.files.size(path)
        if not text and size > 0:
            lines.append(f"[{label}] 读取失败 {path}")
            continue
        stamp = clocks.seconds_text(ports.files.mtime(path))
        rows = [row for row in text.splitlines() if row.strip()]
        lines.append(f"[{label}] {path}  （{size:,} B，最后写于 {stamp}，{len(rows)} 行）")
        for row in rows[-12:]:
            lines.append(f"    {row[:200]}")
    if not found:
        lines.append(f"（一条都没找到：{ADDON_LOG_NAME} 在这些候选路径里都不存在 —— "
                     "要么 addon 从未被加载过，要么它的 base path 在别处）")
    return lines
