# SPDX-License-Identifier: AGPL-3.0-only
"""证据摘要·目录实况：目录清单、同名 addon 重复、DLSS5 目录、"我们以为的游戏目录 vs 实际跑的"。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import clocks
from .ports import Ports
from .postmortem import try_capture
from .summary_xxmi import xxmi_importer_fields


def dir_listing(ports: Ports, config: Any, root: Path, *, limit: int = 120,
                subdirs: int = 10) -> list[str]:
    """一个目录的顶层清单（名字/字节/时间）+ 子目录一层摘要。

    为什么要有（2026-10-04）：包里对 `dlss5_dir` 只有 8 条固定文件名的探测，**没有目录枚举**，
    于是"这个目录里到底有什么、有几份同名 addon、ReShade.ini 在不在"全都回答不了 ——
    而反馈者正是把 `dlss5_dir` 填成了游戏目录，目录内容就是判据本身。
    """
    root = Path(root)
    if not ports.files.is_dir(root):
        return [f"**目录不存在**  {root}"]
    entries = ports.files.entries(root)
    if not entries:
        return [f"读取失败 {root}"]
    files = [item for item in entries if not item.get("is_dir")]
    folders = [item for item in entries if item.get("is_dir")]
    lines = [f"{root}  （{len(files)} 个文件 / {len(folders)} 个子目录）"]
    for item in files[:limit]:
        if not item.get("mtime"):
            lines.append(f"    ?  {item['name']}")
            continue
        stamp = clocks.minute_text(float(item["mtime"]))
        lines.append(f"    {int(item['size']):>12,} B  {stamp}  {item['name']}")
    if len(files) > limit:
        lines.append(f"    …另有 {len(files) - limit} 个文件")
    for item in folders[:subdirs]:
        count = int(item.get("count") or 0)
        lines.append(f"    [目录] {item['name']}/  （{count if count >= 0 else '?'} 项）")
    if len(folders) > subdirs:
        lines.append(f"    …另有 {len(folders) - subdirs} 个子目录")
    return lines


def addon_duplicate_report(ports: Ports, bases: list[Path]) -> list[str]:
    """同名 `.addon` 与 `.addon64` 同时存在 = 必有一次注册失败（ReShade 两种后缀都扫）。"""
    lines: list[str] = []
    for base, name64, twin in ports.files.addon_duplicate_names(bases):
        lines.append(f"    !! {base} 里 {name64} 与 {twin} **同时存在**"
                     "（会被加载两次，第二次注册必失败）")
    return lines


def dlss5_dir_summary(ports: Ports, config: Any, game_dir: Path | None) -> list[str]:
    """`dlss5_dir`（DLSS5 / 第一人称目录）+ ReShade 底座所在目录的**完整清单**与重名检查。

    这是 2026-10-04 那次最直接的判据：反馈者把设置页的「DLSS5 / 第一人称目录」填成了**游戏目录**
    （`E:\\新建文件夹\\Arknights Endfield`），而底座 `d3d12.dll` 在**上一级** `E:\\新建文件夹` ——
    两边各有什么文件，包内原本一个字都没有，只能靠猜。
    """
    lines = ["", "-- DLSS5 目录 / ReShade 底座目录的内容（“填错目录”只能靠这里看）--"]
    bases: list[Path] = [Path(config.dlss5_path)]
    dll = config.reshade_dll_path
    if dll is not None:
        bases.append(Path(dll).parent)
    bases.append(Path(config.reshade_runtime_path))
    if game_dir is not None:
        bases.append(Path(game_dir))
    seen: set[str] = set()
    for base in bases:
        key = str(base).lower()
        if key in seen:
            continue
        seen.add(key)
        lines.append("")
        lines.extend(try_capture(ports, config, f"目录清单 {base}", dir_listing,
                                 ports, config, base) or [])
        lines.append("    → d3d12.dll（ReShade 底座）: "
                     + ("在" if ports.files.is_file(base / "d3d12.dll") else "**不在**"))
    dupes = try_capture(ports, config, "同名 addon 检查", addon_duplicate_report, ports, bases) or []
    lines.append("")
    if dupes:
        lines.append("同名 addon 重复检查：")
        lines.extend(dupes)
    else:
        lines.append("同名 addon 重复检查：没有发现 `.addon` / `.addon64` 同名并存")
    return lines


def game_dir_reality_summary(ports: Ports, config: Any, game_dir: Path | None) -> list[str]:
    """把"我们以为的游戏目录"与"实际跑的那个"摆在一起。

    2026-10-04 反馈者现场：`config.game_exe` 指向官方启动器推断出来的
    `D:\\Hypergryph Launcher\\games\\Arknights Endfield`，而游戏实际跑在
    `E:\\新建文件夹\\Arknights Endfield`（XXMI 的 `EFMI.Importer.game_folder == "E:/"`，
    进程命令行也是 E 盘）。于是 `game-inventory.txt`、proxy 归属、`plugin\\` 清单**整段都在看一个
    他根本不玩的安装**，真目录一份清单都没有 —— 这类"目录错位"会让后面每一条结论都失效，
    所以必须并列摆出来，而不是默认 `game_exe` 就是游戏。
    """
    lines = ["", "-- 游戏目录：我们以为的 vs 实际跑的（错位时下面所有“游戏目录”结论都失效）--"]
    lines.append(f"config.game_exe         : {config.game_exe or '(未配置)'}")
    lines.append(f"config.official_launcher: {config.official_launcher or '(未配置)'}")
    lines.append(f"本次采集用的 game_dir   : {game_dir or '(没有)'}")
    fields = try_capture(ports, config, "XXMI importer 字段",
                         xxmi_importer_fields, ports, config) or {}
    if fields:
        lines.append(f"XXMI EFMI.game_folder   : {fields.get('game_folder')!r}")
        lines.append(f"XXMI game_folder_names  : {fields.get('game_folder_names')!r}")
        lines.append(f"XXMI game_folder_children: {fields.get('game_folder_children')!r}")
        for lib in [x.strip() for x in str(fields.get("extra_libraries") or "").splitlines()
                    if x.strip()]:
            lines.append(f"XXMI 注入库             : {lib}")
    else:
        lines.append("XXMI EFMI 段            : （读不到 —— 没配 XXMI 或配置还没生成）")
    try:
        ids = ports.processes.process_ids("Endfield.exe")
    except Exception:  # noqa: BLE001
        ids = []
    if ids:
        for pid in ids[:3]:
            lines.append(f"正在运行的 Endfield.exe : pid={pid} "
                         f"命令行={ports.processes.command_line(pid)}")
    else:
        lines.append("正在运行的 Endfield.exe : （当前没有在跑）")
    lines.append("注：`game_exe` 只是“我们按官方启动器推断出来的”一个候选；真正在跑的那个以上面的"
                 "XXMI game_folder / 进程命令行为准。")
    return lines
