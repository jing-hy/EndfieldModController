# SPDX-License-Identifier: AGPL-3.0-only
"""证据摘要·DLSS5 侧：运行库指纹、神经渲染出帧判据、shader 文件清单。"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .ports import Ports


def nvngx_fingerprint(ports: Ports, config: Any) -> list[str]:
    """把 DLSS5 那两个运行库的「指纹」写进诊断包 summary。

    为什么要有（2026-09-30 issue #3）：用户只报"dlss5 开不了"，而我们能拿到的
    `runtime\\dlss5` 证据只有日志里的展开记录 —— 文件到底在不在、是不是随包那份，
    以前全靠猜。这两个数（精确字节 + 与基线的 sha256 是否一致）一眼就能判定。
    """
    lines = ["", "-- DLSS5 运行库指纹（出不出帧先看这里）--"]
    dlss5_dir = Path(config.dlss5_path)
    try:
        entries = {name: dict(entry)
                   for _g, _root, name, entry in ports.observe.runtime_manifest_entries(config)}
    except Exception as exc:  # noqa: BLE001
        lines.append(f"（读取随包清单失败: {exc}）")
        return lines
    for name in ("nvngx_dlss.dll", "nvngx_dlssnr.dll"):
        entry = entries.get(name) or {}
        expected = int(entry.get("size") or 0)
        want_sha = str(entry.get("sha256") or "")
        path = dlss5_dir / name
        if not ports.files.is_file(path):
            lines.append(f"{name}: **缺失**（随包基线 {expected:,} 字节）—— DLSS5 的 NR 一定起不来")
            continue
        try:
            actual = ports.files.size(path)
            got = ports.observe.runtime_sha256(path) if want_sha else ""
        except OSError as exc:
            lines.append(f"{name}: 读取失败 {exc}")
            continue
        verdict = "n/a"
        if want_sha:
            verdict = "是" if got.lower() == want_sha.lower() else "**否（内容被换过）**"
        lines.append(
            f"{name}: size={actual:,}（基线 {expected:,}）与随包基线 sha256 一致={verdict} "
            f"sha256={got[:16]}…"
        )
    return lines


def nr_frames_summary(ports: Ports, config: Any) -> list[str]:
    """DLSS5 神经渲染**到底出没出帧**（2026-10-06 加）。

    起因：反馈者机器上 `feature 18 created` 之后紧跟
    `NR workset pool exhausted; preserving game output for this evaluation`，
    面板「成功NR帧」停在 4 不动；而这条判据**以前既不在自检里、也不在包里**，
    第一轮排查只能靠翻全量 `ReShade.log`（还得先发现"日志在 `runtime\\reshade`、
    不在 `runtime\\dlss5`"）。现在结论直接写在摘要里，一眼就能看到。
    """
    lines = ["", "-- DLSS5 神经渲染出帧判据（面板「成功NR帧」不动时先看这里）--"]
    path: Path | None = None
    try:
        candidate = ports.observe.nr_reshade_log_path(config)
        path = candidate if ports.files.is_file(candidate) else None
    except Exception:  # noqa: BLE001
        path = None
    if path is None:
        legacy = Path(config.dlss5_path) / "ReShade.log"
        path = legacy if ports.files.is_file(legacy) else None
    if path is None:
        lines.append("（没有生效那份 ReShade.log —— 还没进过游戏？）")
        return lines
    text = ports.files.read_text(path)
    if not text and ports.files.size(path) > 0:
        lines.append(f"（读不到 {path}）")
        return lines
    marker = "Initializing crosire's ReShade"
    last = text.rfind(marker)
    recent = text[last:] if last >= 0 else text
    counts = [int(value) for value in re.findall(r"evaluation succeeded \(count=(\d+)", recent)]
    best = max(counts) if counts else 0
    created = "feature 18 created" in recent
    exhausted = ("workset pool exhausted" in recent
                 or "NR workset completion fence could not be signaled" in recent)
    failed = "feature 18 create failed" in recent
    lines.append(
        f"源: {path}（{ports.files.size(path):,} B）；本次运行内：建特征="
        f"{'是' if created else '否'}、评估成功的最大帧号={best or '无'}、"
        f"池耗尽={'是' if exhausted else '否'}、建特征失败={'是' if failed else '否'}"
    )
    if best > 1:
        lines.append("结论: NR 正常出帧（帧号在增长）。")
        return lines
    if exhausted:
        lines.append(
            "结论: **NR 建立了特征、但一帧都没产出** —— 引擎 workset 池 fail closed"
            "（它认为那批 GPU 提交始终没完成，于是每帧把游戏自己的画面原样放行）。"
            "**与设置无关**：改 NR 风格 / 强度 / 超分档位、重装组件、换版本都改变不了它。"
        )
        hits = [line.rstrip() for line in recent.splitlines()
                if any(key in line for key in (
                    "feature 18 created", "evaluation succeeded",
                    "created inline NR resources", "workset pool exhausted",
                    "NR workset completion fence", "queue submission tracker"))]
        lines.append("现场原文（末 6 行）:")
        lines.extend(f"    {line}" for line in hits[-6:])
        return lines
    if failed:
        lines.append("结论: NR 特征创建失败（错误码见上面 ReShade.log 相关摘录）。")
        return lines
    if created:
        lines.append("结论: 建了特征但没有出帧记录（可能是刚开就退出）。")
        return lines
    lines.append("结论: 本次运行没有 NR 活动（没开 NR / 没进到场景）。")
    return lines


def shader_summary(ports: Ports, config: Any) -> list[str]:
    """DLSS5 shader 文件清单（关键几个）+ ReShade 的搜索路径与 preset 启用状态。

    为什么要有（2026-09-30）：反馈者说"ReShade 面板里没有 DLSS5 / 第一人称的菜单"，
    而他历史截图报过 `DLSS5_Feed.fx(60): could not open included file 'ReShade.fxh'`
    —— 这类问题**只能靠"文件在不在、是不是 0 字节/被截断"来判**，日志里看不出来
    （addon 那句 `technique MISSING` 在**能用的环境**里启动头几秒也会出现，不是判据）。
    **只看存在与字节数**，不读内容。
    """
    lines = ["", "-- DLSS5 shader 文件清单（面板里没有 DLSS5 / 第一人称菜单时看这里）--"]
    root = Path(config.dlss5_path) / "reshade-shaders"
    for relative in ports.observe.dlss5_shader_files():
        # ⚠ relative 自带 "Shaders" / "iMMERSE" 前缀，root 只到 reshade-shaders，所以要用全量
        # （第一版写成 relative[1:] 少了一层，8 个文件全被误报"缺失" —— 靠导包读回才发现）
        path = root.joinpath(*relative)
        if ports.files.is_file(path):
            size = ports.files.size(path)
            flag = "**0 字节！**" if size == 0 else "存在"
            lines.append(f"{flag}  {size:>8,} B  {'/'.join(relative)}")
        else:
            lines.append(f"**缺失**  {'/'.join(relative)}")
    immer = root / "Shaders" / "iMMERSE"
    try:
        files = sorted((Path(p) for p in ports.files.glob_files(immer, "*.fx")),
                       key=lambda p: p.name)
    except OSError:
        files = []
    lines.append(f"iMMERSE 目录: {len(files)} 个 .fx" + ("（目录不存在）" if not files else ""))
    for path in files:
        lines.append(f"    {ports.files.size(path):>8,} B  {path.name}")
    textures = root / "Textures"
    count = len(ports.files.glob_files(textures, "*"))
    lines.append(f"Textures 目录: {count} 个文件")
    ini = root.parent / "ReShade.ini"
    if ports.files.is_file(ini):
        for line in ports.files.read_text(ini).splitlines():
            if line.startswith(("EffectSearchPaths=", "TextureSearchPaths=", "PresetPath=")):
                lines.append(f"ReShade.ini {line}")
    preset = root.parent / "ReShadePreset.ini"
    if ports.files.is_file(preset):
        for line in ports.files.read_text(preset).splitlines():
            if line.startswith(("Techniques=", "TechniqueSorting=", "EffectSorting=")):
                lines.append(f"Preset {line[:180]}")
    return lines
