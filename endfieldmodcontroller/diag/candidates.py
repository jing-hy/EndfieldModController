# SPDX-License-Identifier: AGPL-3.0-only
"""候选发现（接口层）：游戏侧、ReShade 侧、EFMI 侧的日志**可能在哪**。

这一组只回答"去哪儿找"，**找不找、抓到没有留下什么痕迹**在 `usecases/diag/`。
全部**只读**、且**永远不抛异常** —— 取证代码自己失败比不取证更糟（issue #13 的教训：
`log_efmi_state` 整段包在一个 try 里，一处 `iterdir()` 抛错就把后面所有采集全吞了）。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from .. import edition
from .constants import ADDON_LOG_NAME, ADDON_LOG_LEGACY_NAMES
from .file_facts import read_head
from .paths import temp_dir, user_dirs


def reshade_log_candidates(config: Any, game_dir: Path | None) -> list[tuple[str, Path]]:
    """ReShade 日志的候选位置（带来源标签，全部返回、由采集层逐个记结果）。

    Lite 不含 ReShade：没有 ReShade.log 可采，也别去探它的目录。

    ⚠️ 为什么不能只看游戏目录（**issue #13 缺陷三**，2026-10-04 实测再次复现）：
    `launch/reshade_runtime.py` 会给游戏进程设 `RESHADE_BASE_PATH_OVERRIDE` = `runtime\\reshade`，
    **ReShade 就以此为基准目录** —— `ReShade.log` 落在 `runtime\\reshade\\`，
    游戏目录里一个 ReShade 产物都没有。原代码只抓 `game_dir / "ReShade.log"`，
    于是那份真实日志整条没进包（`_capture_tail` 又是静默 return，包里连占位都没有）。
    """
    if edition.is_lite():
        return []
    items: list[tuple[str, Path]] = []
    if game_dir is not None:
        items.append(("game", Path(game_dir) / "ReShade.log"))
    for label, value in (
        ("runtime", getattr(config, "reshade_runtime_path", None)),
        ("dlss5", getattr(config, "dlss5_path", None)),
    ):
        if value:
            items.append((label, Path(value) / "ReShade.log"))
    dll = getattr(config, "reshade_dll_path", None)
    if dll:
        items.append(("reshade-dll", Path(dll).parent / "ReShade.log"))
    loader = getattr(config, "migoto_loader_path", None)
    if loader:
        items.append(("loader", Path(loader).parent / "ReShade.log"))
    return _unique(items)


def efmi_probe_paths(config: Any) -> dict[str, Any]:
    """EFMI / 3DMigoto 侧的探测路径：**以 config 解析结果为准，loader 推导只作兜底**。

    ⚠️ **issue #13 缺陷一** + 2026-10-04 实测（反馈者 AST）：
    原代码把 `migoto_loader` 的父目录当成 EFMI 目录。那位反馈者把 `migoto_loader`
    指向了 `D:\\d3dxSkinManage\\home\\Arknights Endfield\\work`（**另一套 3DMigoto**），
    于是日志里报出一串 `…\\work\\Mods\\MC_Probe.ini exists=False`，
    而真正的 staging 在 `…\\XXMI Launcher\\EFMI\\Mods` —— 同一份日志的「应用配置」行里
    就明明白白写着。差点把结论带成"控制器铺的 Mod 一个都没进游戏"。
    现在**两个位置都探**、各自标明来源（不静默切换，也不再把"目录不存在"当异常）。
    """
    result: dict[str, Any] = {
        "staging": [], "user_ini": [], "loader_dir": None, "efmi_dir": None, "notes": [],
    }
    staging: list[tuple[str, Path]] = []
    user_ini: list[tuple[str, Path]] = []
    try:
        staging.append(("config", Path(config.staging_mods_path)))
    except Exception as exc:  # noqa: BLE001
        result["notes"].append(f"config.staging_mods_path 读不到: {exc}")
    try:
        user_ini.append(("config", Path(config.user_ini_path)))
    except Exception as exc:  # noqa: BLE001
        result["notes"].append(f"config.user_ini_path 读不到: {exc}")
    try:
        efmi_dir = config.efmi_dir
    except Exception as exc:  # noqa: BLE001
        efmi_dir = None
        result["notes"].append(f"config.efmi_dir 读不到: {exc}")
    if efmi_dir is not None:
        efmi = Path(efmi_dir)
        result["efmi_dir"] = efmi
        staging.append(("efmi", efmi / "Mods"))
        for name in ("d3dx_user.ini", "Core/d3dx_user.ini"):
            user_ini.append(("efmi", efmi / name))
    loader = getattr(config, "migoto_loader_path", None)
    if loader is not None:
        loader_dir = Path(loader).parent
        result["loader_dir"] = loader_dir
        staging.append(("loader", loader_dir / "Mods"))
        user_ini.append(("loader", loader_dir / "d3dx_user.ini"))
    result["staging"] = _unique(staging)
    result["user_ini"] = _unique(user_ini)
    return result


def efmi_log_candidates(config: Any) -> list[tuple[str, Path]]:
    """EFMI / 3DMigoto 侧的运行日志候选（`d3d11_log.txt` / `loader_debug.log` / …）。

    ⚠️ 为什么两个目录都要（2026-10-04 实测）：反馈者机器上 `d3dxSkinManage` 的
    `work\\d3d11_log.txt`（12.6 MB）**跨半小时一字未变** —— 那是**上一次运行**留下的
    旧文件，而包里把它当成"本次现场"用了。真正的 EFMI 日志在 `EFMI\\` 目录里、
    根本没被采集。现在两侧都抓，并在清单里标 `fresh`（是不是本次运行写过的）。
    """
    items: list[tuple[str, Path]] = []
    probes = efmi_probe_paths(config)
    for label, root in (("efmi", probes.get("efmi_dir")), ("loader", probes.get("loader_dir"))):
        if not root:
            continue
        root = Path(root)
        for name in ("d3d11_log.txt", "loader_debug.log", "d3dx.ini", "d3dx_user.ini", "ReShade.ini"):
            items.append((label, root / name))
    return _unique(items)


def addon_log_candidates(config: Any, game_dir: Path | None = None) -> list[tuple[str, Path]]:
    """面板 addon 自己写的那份日志可能落在哪几处。

    ⚠️ **2026-10-04 修**：这里以前只有 `endfieldmodcontroller.addon.log` —— **文件名根本不对**。
    addon 真实写的是 **`modecontroller.addon.log`**（`reshade_addon/src/endfieldmodcontroller_addon.cpp`
    的 `addon_log_path()`），于是每次诊断包里那两条都是 missing。而这次"面板为什么没加载"的
    一手证据恰恰只在这份文件里：addon 从 DllMain 第一行就开始写，**加载失败也会留下"走到哪一步"**
    （2026-10-04 起还会写 `register_addon FAILED (api=… last_error=…)`）。
    老名字保留是为了还能读懂以前导出的包。
    """
    if edition.is_lite():
        return []
    bases: list[tuple[str, Path]] = [
        ("dlss5", Path(config.dlss5_path)),
        ("reshade", Path(config.reshade_runtime_path)),
    ]
    if game_dir is not None:
        bases.append(("game", Path(game_dir)))
    temp = temp_dir()
    if temp is not None:
        bases.append(("temp", temp))
    out: list[tuple[str, Path]] = []
    seen: set[str] = set()
    for name in (ADDON_LOG_NAME, *ADDON_LOG_LEGACY_NAMES):
        for label, base in bases:
            path = base / name
            key = str(path).lower()
            if key in seen:
                continue
            seen.add(key)
            out.append((label if name == ADDON_LOG_NAME else f"{label}-{name}", path))
    return out


def addon_duplicate_names(bases: list[Path]) -> list[tuple[str, str, str]]:
    """同名 `.addon` 与 `.addon64` 同时存在的位置（ReShade 两种后缀都扫 ⇒ 必有一次注册失败）。

    返回 `[(目录, .addon64 名, .addon 名)]`；**怎么排版**在用例层。
    """
    found: list[tuple[str, str, str]] = []
    for base in bases:
        base = Path(base)
        if not base.is_dir():
            continue
        try:
            names = {p.name.lower() for p in base.iterdir() if p.is_file()}
        except OSError:
            continue
        for name in sorted(names):
            if not name.endswith(".addon64"):
                continue
            twin = name[: -len(".addon64")] + ".addon"
            if twin in names:
                found.append((str(base), name, twin))
    return found


def _unique(items: list[tuple[str, Path]]) -> list[tuple[str, Path]]:
    seen: set[str] = set()
    out: list[tuple[str, Path]] = []
    for label, path in items:
        key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        out.append((label, path))
    return out


def find_named_files(root: Path | None, names: tuple[str, ...], *, depth: int = 3,
                     limit: int = 8, prefer: tuple[str, ...] = (),
                     budget_seconds: float = 8.0) -> list[Path]:
    r"""在 `root` 下限定深度找指定文件名（只读、失败返回空表）。

    `prefer` 里的关键词命中时会**排前面**（例如 `endfield` / `hypergryph`）——
    同一台机器上常有别的 Unity 游戏，先给最可能是这个游戏的。

    ★★ 2026-11-28 加**时间预算**：原来这里是"不限时地递归"，而它要扫的是
    `%LOCALAPPDATA%\Temp` 与 `%TEMP%`（depth=5）。开发机/用过一阵的机器上这两个目录
    动辄几万个子目录 —— 实测一次「导出诊断包」里有 **93 秒**花在这一个函数上
    （`unity_crash_logs` 调它 3 次，每次 31 秒），而界面上只显示"导出中"，没有进度。
    shortcut: 超预算就停（默认 8 秒/次），可能漏掉深层的崩溃日志；
              要更全就调大 `budget_seconds`，或改成"先按 `prefer` 命中目录优先扫"。
    """
    if root is None or not root.is_dir():
        return []
    found: list[tuple[int, float, Path]] = []
    deadline = time.monotonic() + max(0.0, float(budget_seconds))
    try:
        stack: list[tuple[Path, int]] = [(root, 0)]
        while stack:
            if time.monotonic() > deadline:
                break                      # 超预算：宁可少采几条，也不让用户干等
            current, level = stack.pop()
            if level >= depth:
                continue
            try:
                children = list(current.iterdir())
            except OSError:
                continue
            for child in children:
                try:
                    if child.is_dir():
                        stack.append((child, level + 1))
                        continue
                except OSError:
                    continue
                if child.name.lower() in names:
                    lowered = str(child).lower()
                    rank = 0 if any(token in lowered for token in prefer) else 1
                    try:
                        stamp = child.stat().st_mtime
                    except OSError:
                        stamp = 0.0
                    found.append((rank, -stamp, child))
    except Exception:  # noqa: BLE001
        return []
    found.sort()
    return [path for _rank, _stamp, path in found[:limit]]


def prefer_only(found: list[Path], tokens: tuple[str, ...], limit: int) -> list[Path]:
    """优先只留"名字像这个游戏"的那些；一个都没有时才退回全部（限 `limit` 条）。"""
    preferred = [path for path in found if any(token in str(path).lower() for token in tokens)]
    return (preferred or found)[:limit]


def looks_like_our_game(path: Path) -> bool:
    """这个 `Player.log` 是不是**终末地**写的（看文件头里 Unity 子系统路径）。

    ⚠️ **为什么不只看目录名**（2026-10-06 修）：`Hypergryph` 旗下不止一个游戏 ——
    《明日方舟》PC 版的日志就在 `LocalLow\\Hypergryph\\Arknights\\Player.log`，
    按"厂商名"筛会把它一起收进诊断包（实测某反馈者的包里混进了一份 251 KB 的
    方舟日志，纯噪音、还把无关游戏的日志带进了要外发的包）。
    游戏自己写的这行是**一手判据**：
    `[Subsystems] Discovering subsystems at path <游戏目录>/<产品>_Data/UnitySubsystems`
    —— 终末地那份里必然是 `Endfield_Data`。

    读不到文件头时**一律放行**（宁可多收一份，也不要漏掉现场）。
    """
    try:
        if not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
            return True
    except OSError:
        return True
    head = read_head(path, 16384)
    marker = "Discovering subsystems at path"
    for line in head.splitlines():
        if marker in line:
            return "endfield" in line.split(marker, 1)[1].lower()
    return True      # 没写这行的（老版本 / 日志被截断）不拦


def player_log_candidates(limit: int = 4) -> list[Path]:
    """Unity 的 `Player.log` / `Player-prev.log`（终末地在 `%USERPROFILE%\\AppData\\LocalLow\\<厂商>\\Endfield`）。

    ⚠️ 为什么必须收它（2026-10-04）：这是**游戏自己**写的最后几句话 ——
    "真崩溃" / "被外部结束" / "走到了正常卸载" 三种情况的结尾完全不同。
    issue #13 的反馈者就是靠它（`Player.log` 停在 `MemoryPool::MMapMemoryBlock count:0`、
    没有任何 Unity 关闭信息）才判出"不是崩溃，而是被外部结束"。以前包里根本没有这一项。

    ⚠️ 但**别把别的 Unity 游戏的日志也收进来**（2026-10-04 实测：搜索 `LocalLow` 时
    顺手收了《城市天际线》《Subnautica》的 `Player.log`）：那对排查没用，还会把无关的
    隐私内容带进一个要往外发的包。

    ⚠️ **2026-10-06 再修一层**：那次只排除了**别的厂商**，而 token 里的 `hypergryph`
    仍会把**同一家厂商的另一个游戏**（《明日方舟》PC 版）收进来 —— 实测某反馈者的包里
    就混进了一份 251 KB 的方舟 `Player.log`。现在：
    ① token 收紧成 `endfield`（终末地目录名就是 `Endfield`，国际服 Gryphline 那份路径里
       同样含它）；② 再用 `looks_like_our_game()` 按**文件头里的 Unity 子系统路径**兜底。
    """
    dirs = user_dirs()
    tokens = ("endfield",)
    pool = find_named_files(
        dirs.get("locallow"), ("player.log", "player-prev.log"),
        depth=3, limit=max(limit * 4, 12), prefer=tokens,
    )
    picked = [path for path in prefer_only(pool, tokens, limit * 2) if looks_like_our_game(path)]
    return picked[:limit]


def unity_crash_logs(limit: int = 8) -> list[Path]:
    """Unity / 游戏自己写的崩溃报告（`Crashes\\*.log` / `error.log`），只读文本、不收 dmp。"""
    dirs = user_dirs()
    out: list[Path] = []
    for key in ("local", "profile"):
        root = dirs.get(key)
        if root is None:
            continue
        out.extend(find_named_files(
            root / "AppData" / "Local" / "Temp" if key == "profile" else root / "Temp",
            ("error.log", "crash.log", "crashreport.log"),
            depth=5, limit=limit, prefer=("endfield", "hypergryph", "gryphline", "unity"),
        ))
    seen: set[str] = set()
    unique: list[Path] = []
    for path in out:
        key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(path)
    # 与 `player_log_candidates` 同一套取舍：先留"像终末地"的，别把别的程序的崩溃日志
    # 一并塞进要外发的包（"unity" 这个 token 只是兜底，命中终末地时不会用到）。
    return prefer_only(unique, ("endfield", "hypergryph", "gryphline"), limit)


def wer_report_paths(limit: int = 8) -> list[Path]:
    """Windows 错误报告（WER）里与游戏有关的 `Report.wer`。

    为什么要有（issue #13 反馈者也提过这条判据）：**有没有 WER 记录**直接区分
    "进程自己崩了"和"进程被外部结束了" —— 崩了会有 Application Error 事件 + WER 报告，
    被 `TerminateProcess` 结束则两者都没有。以前包里完全没有这一项。
    """
    dirs = user_dirs()
    root = dirs.get("programdata")
    if root is None:
        return []
    out: list[Path] = []
    for sub in ("Microsoft/Windows/WER/ReportArchive", "Microsoft/Windows/WER/ReportQueue"):
        base = root / sub
        if not base.is_dir():
            continue
        try:
            entries_of = sorted(base.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
        except OSError:
            continue
        for entry in entries_of[:120]:
            if "endfield" not in entry.name.lower():
                continue
            report = entry / "Report.wer"
            if report.is_file():
                out.append(report)
            if len(out) >= limit:
                return out
    return out


def crash_dump_candidates(limit: int = 10) -> list[tuple[Path, int, float]]:
    """崩溃转储清单（`%LOCALAPPDATA%\\CrashDumps`）—— **只列不塞**（dmp 动辄几百 MB）。"""
    dirs = user_dirs()
    local = dirs.get("local")
    if local is None:
        return []
    base = local / "CrashDumps"
    if not base.is_dir():
        return []
    out: list[tuple[Path, int, float]] = []
    try:
        for entry in sorted(base.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_file() or entry.suffix.lower() != ".dmp":
                continue
            try:
                stat_of = entry.stat()
            except OSError:
                continue
            out.append((entry, stat_of.st_size, stat_of.st_mtime))
            if len(out) >= limit:
                break
    except OSError:
        return out
    return out
