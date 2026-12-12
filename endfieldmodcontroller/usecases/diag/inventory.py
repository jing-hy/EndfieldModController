# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录清单 + 注入归属（哪套 proxy、原版备份在不在、plugin 里都有什么）。

为什么要有（2026-10-04）：那份包里只有一句 `kind=loader_proxy … backup=None`，
看不出"这份 proxy 是谁铺的、能不能还原"。而这些正好决定"游戏起不起得来"
（game_clean 的注释就写过：proxy 移走却没补回系统原版 ⇒ 游戏直接起不来）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import clocks, state
from .collect import is_fresh
from .ports import Ports

#: 只列这些后缀的顶层文件（其余是二进制本体，列出来只会淹没判据）。
_INTERESTING_SUFFIXES = (".dll", ".exe", ".ini", ".log", ".addon64", ".json", ".txt",
                         ".bak", ".disabled")
#: 值得看内容的子目录（游戏自己的崩溃日志 / 我们动过的备份 / 官方 SDK 日志）。
_WANTED_SUBDIRS = ["_DLSS5_Backup", "CrashSightLog", "sdklogs", "launcher_tmp", "U8Data",
                   "HGEventLog_Encrypted"]
#: 「游戏自有文件本次写过没有」要看的路径。
_WATCH_PATTERNS = ("sdklogs/*.log", "sdklogs/**/*.log", "*.db", "mmkv/*", "U8Data/config/*",
                   "HGEventLog_Encrypted/*", "plugin/*.txt", "CefView/*.log")


def game_dir_inventory_text(ports: Ports, config: Any, game_dir: Path | None, *,
                            limit: int = 400) -> str:
    """游戏目录清单 + 注入归属（哪套 proxy、原版备份在不在、plugin 里都有什么）。"""
    lines = ["-- 游戏目录清单 --"]
    if game_dir is None or not ports.files.is_dir(game_dir):
        lines.append(f"（没有游戏目录：{game_dir}）")
        return "\n".join(lines) + "\n"
    game = Path(game_dir)
    lite = ports.observe.is_lite()
    lines.append(f"游戏目录: {game}")
    lines.append("")
    lines.append("== 注入 proxy（决定游戏能否加载 plugin\\*.dll）==")
    # ⚠️ 只有这两个是**我们真的会借它注入**的 loader 底座。`LOADER_PROXY_MODULES` 里
    # 其余那些（`dxgi.dll` / `d3d11.dll` / `d3d12.dll` / `nvapi64.dll` / `winmm.dll`）
    # 是"别的注入器可能占用的位置"，**正常游戏目录本来就没有** —— 对它们报"缺失"纯属噪音，
    # 会把真正要看的那两行淹掉（本机实测：一次刷出 5 行假警报）。
    # ⚠️ 2026-12-03 重装实测：**新装游戏目录里只有 `d3dcompiler_47.dll`**（4,524,496 B），
    # 没有 `vulkan-1.dll` —— 那是旧版启动器/更新包留下的布局。原来把 vulkan-1 也算"必需"，
    # 于是新装的每一份诊断包都会刷一条假的「vulkan-1.dll 缺失（proxy 与原版备份都不在）」。
    required_loaders = {"d3dcompiler_47.dll"}
    # 轻量版不含 ReShade：不把 d3d12/dxgi 这些"ReShade 可能占用的位置"列进清单。
    skip_proxy_names = {"d3d12.dll", "dxgi.dll"} if lite else set()
    disabled_suffix = ports.observe.loader_proxy_disabled_suffix()
    for name in ports.observe.loader_proxy_modules():
        if name.lower() in skip_proxy_names:
            continue
        path = game / name
        parked = path.with_name(name + disabled_suffix)
        backup = path.with_name(name + ".bak")
        # ⚠️⚠️ **不存在的也要列出来**（2026-10-04 改）。原来这一句是
        # `if not path.is_file() and not parked.is_file(): continue` —— 于是
        # "**proxy 和 .bak 都不在**"这种最危险的状态（游戏可能因为缺这个模块直接起不来，
        # 而且没有任何可还原的原版）在清单里**一个字都不出现**，恰恰是最该被看见的情况
        # 被静默跳过了。反馈者这次的退出码正是 `STATUS_DLL_NOT_FOUND`，这一行必须永远可见。
        if (not ports.files.is_file(path) and not ports.files.is_file(parked)
                and not ports.files.is_file(backup)):
            if name.lower() in required_loaders:
                lines.append(f"{name}: **缺失（proxy 与原版备份都不在）** —— "
                             "游戏若依赖它会直接起不来，而且没有可还原的原版")
            continue
        try:
            is_proxy = (ports.observe.looks_like_loader_proxy(path)
                        if ports.files.is_file(path) else False)
            kind = ports.observe.loader_kind(path) if ports.files.is_file(path) else ""
        except Exception as exc:  # noqa: BLE001
            is_proxy, kind = False, f"判定失败: {exc}"
        size = ports.files.size(path) if ports.files.is_file(path) else 0
        # 「与 System32 原版一模一样的副本」要**点名**（2026-10-05）：它不是第三方注入，
        # 所以净化**不会动它**（搬走还可能让启动器 verify_files.json 校验失败），
        # 但它会让进程里出现**同名不同路径的两份模块**（d3d11 按 exe 目录优先命中它，
        # 而 ReShade 用完整路径 hook System32 那份）⇒ 图形 hook 打偏、注入链错位。
        # 这类文件以前在这里只显示"（不是 proxy）归属=未知"，等于什么也没说。
        note = ""
        if ports.files.is_file(path) and not is_proxy:
            try:
                if ports.observe.duplicate_of_system_module(path):
                    note = ("  ⚠️ **与 System32 原版内容完全一致（系统模块副本）**："
                            "净化不会动它（不是第三方注入、搬走可能让启动器校验失败），"
                            "但它会让进程里出现同名不同路径的两份模块，注入链的 hook 可能打偏")
            except Exception:  # noqa: BLE001 —— 判不出来就别乱说
                note = ""
        lines.append(
            f"{name}: {'**loader proxy**' if is_proxy else '（不是 proxy）'} "
            f"归属={kind or '未知'} size={size:,} B "
            f"原版备份={backup.name + '（在）' if ports.files.is_file(backup) else '**缺失（无法安全还原）**'}"
            + (f" 另有停用副本 {parked.name}" if ports.files.is_file(parked) else "")
            + note
        )
    lines.append("")
    lines.append("== plugin 目录（会被 proxy 全部加载）==")
    plugin = game / ports.observe.plugin_dir_name()
    if ports.files.is_dir(plugin):
        for entry in ports.files.entries(plugin)[:80]:
            size = 0 if entry.get("is_dir") else int(entry.get("size") or 0)
            lines.append(f"    {size:>12,} B  {entry['name']}")
    else:
        lines.append("    （没有 plugin 目录）")
    lines.append("")
    lines.append("== 游戏目录文件（顶层，按修改时间倒序；只列关键后缀）==")
    interesting = _INTERESTING_SUFFIXES
    if lite:
        interesting = tuple(item for item in interesting if item != ".addon64")
    files = [item for item in ports.files.entries(game)
             if not item.get("is_dir")
             and str(item.get("name") or "").lower().endswith(interesting)]
    files.sort(key=lambda item: float(item.get("mtime") or 0.0), reverse=True)
    for item in files[:limit]:
        lines.append(f"    {int(item['size']):>12,} B  {clocks.iso(float(item['mtime']))}  "
                     f"{item['name']}")
    if len(files) > limit:
        lines.append(f"    …（还有 {len(files) - limit} 个未列出）")
    lines.append("")
    lines.append("== 游戏目录子目录（一层）==")
    for item in ports.files.entries(game):
        if not item.get("is_dir"):
            continue
        count = int(item.get("count") or 0)
        lines.append(f"    {item['name']}\\  （{count if count >= 0 else '?'} 项）")
    # ── 值得看的子目录**内容**（2026-10-04 加）─────────────────────────────────
    # 上面那一段只列子目录名与项数 —— 而"游戏为什么没起来"的答案往往就在其中某几个里：
    # `CrashSightLog\` 是**游戏自己的崩溃日志**（`0xC0000135` 那次唯一可能指名道姓的地方）、
    # `_DLSS5_Backup\` 是我们动过 DLSS5 相关文件的备份、`sdklogs\` 是官方 SDK 的日志。
    # 只列名字等于知道"那儿有东西"却看不到是什么。
    lines.append("")
    lines.append("== 值得看的子目录内容（最新 8 个）==")
    wanted = list(_WANTED_SUBDIRS)
    try:
        wanted += [p.name for p in ports.files.glob_paths(game, "_nvngx_before_dlss5*")
                   if ports.files.is_dir(p)]
    except OSError:
        pass
    for sub in wanted:
        folder = game / sub
        if not ports.files.is_dir(folder):
            continue
        items = ports.files.files_under(folder)
        if not items:
            lines.append(f"    {sub}\\  （空）")
            continue
        lines.append(f"    {sub}\\  （{len(items)} 个文件）")
        for entry in items[:8]:
            try:
                rel = Path(entry).relative_to(folder).as_posix()
            except ValueError:
                rel = Path(entry).name
            lines.append(f"        {ports.files.size(entry):>12,} B  "
                         f"{clocks.iso(ports.files.mtime(entry))}  {rel}")
    # ── 游戏自有文件**本次运行写过没有**（2026-10-05 加）────────────────────────
    # 这是「游戏走到哪一步才死的」最省事的一眼判据。2026-10-05 那份诊断包里，游戏跑了 20 秒
    # 却**一帧都没渲染**，而 `sdklogs\HGEventLog.log` 与 `eld_Endfield.db` 的 mtime
    # 全停在**上一次运行** ⇒ 游戏连「写自己的 SDK 事件、落自己的库」这一步都没到。以前这个结论
    # 要人肉把清单里每个时间戳跟启动时刻对一遍，现在直接列出来，并且把「一次都没写过」的排在最前面。
    lines.append("")
    lines.append("== 游戏自有文件：本次运行写过没有（判断「走到哪一步」最省事的一眼）==")
    started = state.game_started_at()
    if not started:
        lines.append("    （没记录到本次游戏启动时刻 —— 进程监视没发现过游戏，本段不适用）")
    else:
        lines.append("    本次游戏启动时刻: " + clocks.iso(started))
        watch_files: list[Path] = []
        for pattern in _WATCH_PATTERNS:
            watch_files.extend(ports.files.glob_files(game, pattern))
        seen_paths: set[str] = set()
        rows: list[tuple[bool, float, str]] = []
        for path in watch_files:
            key = str(path).lower()
            if key in seen_paths:
                continue
            seen_paths.add(key)
            mtime = ports.files.mtime(path)
            if not mtime:
                continue
            try:
                rel = Path(path).relative_to(game).as_posix()
            except ValueError:
                rel = Path(path).name
            rows.append((is_fresh(mtime) is True, mtime, rel))
        if not rows:
            lines.append("    （这些位置一个文件都没有）")
        else:
            rows.sort(key=lambda row: (not row[0], -row[1]))
            for fresh, mtime, rel in rows[:40]:
                flag = "✔ 本次写过" if fresh else "· 本次没写"
                lines.append(f"    {flag}  {clocks.iso(mtime)}  {rel}")
            wrote = sum(1 for row in rows if row[0])
            lines.append(f"    → 共 {len(rows)} 个游戏自有文件，其中**本次运行写过 {wrote} 个**"
                         "（连 sdklogs / *.db 都「本次没写」时，说明游戏死得非常早）")
    return "\n".join(lines) + "\n"
