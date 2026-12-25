# SPDX-License-Identifier: AGPL-3.0-only
"""配置的**路径自动探测**：在别人机器上把游戏、XXMI、migoto、官方启动器、乳摇找出来。

为什么单列一个模块（2026-12-08 v2 重构 · 卡「配置与路径」）：这些函数都**会扫盘**，
原先与「配置怎么存、怎么迁」混在一个文件里，结果 ① 每个探测点各自决定要不要缓存，
② 有的把**空结果**也缓存进进程，之后整局都拿空（表现为「游戏目录未定位」「注入不完整」）。
下面三条约定是踩出来的，改之前先读：

1. **空结果不进缓存**（game_dir / xxmi / migoto / launcher 四处统一）：探测失败常常是一时的
   （刚启动盘还没就绪、被杀软拖慢、UAC 未提权），固化空串等于把偶发故障变成常驻故障。
2. **界面只读缓存**（`cached_detect`）：`get_state()` 里同步跑一次全盘扫描能把加载页卡住
   十几秒；值由后台预热线程填（`AppConfig.autofill(deep=True)` 走同一套探测）。
3. **打包后不能用 `__file__` 派生**：`__file__` 指向 PyInstaller 临时解压目录，内嵌 runtime
   必须按 `PROJECT_ROOT`（= exe 所在目录）找，否则 exe 版永远找不到（2026-10-01 修）。
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from .config_roots import DEFAULT_DATA_ROOT, PROJECT_ROOT


def available_drives() -> list[str]:
    """动态列出当前可用盘符（不写死 C:/D:/E:）。"""
    import string

    if os.name == "nt":
        try:
            import ctypes

            mask = ctypes.windll.kernel32.GetLogicalDrives()
        except (AttributeError, OSError):
            mask = 0
        if mask:
            drives: list[str] = []
            for idx, letter in enumerate(string.ascii_uppercase):
                if not (mask & (1 << idx)):
                    continue
                root = f"{letter}:/"
                try:
                    if os.path.isdir(root):
                        drives.append(root)
                except OSError:
                    continue
            return drives

    drives = []
    for letter in string.ascii_uppercase:
        root = f"{letter}:/"
        try:
            if os.path.isdir(root):
                drives.append(root)
        except OSError:
            continue
    return drives


# 探测结果缓存：这些函数会被 get_state 每次调用，全盘扫描一次要 5 秒以上，
# 不缓存会把界面拖死（表现为 Mod 列表迟迟渲染不出来）。需要重新探测时传 refresh=True。
_DETECT_CACHE: dict[str, str] = {}


def cached_detect(key: str) -> str:
    """**只读**探测缓存，绝不触发全盘扫描。

    界面刷新（`get_state()`）原先会同步跑 `auto_detect_xxmi/migoto_loader/
    official_launcher`，首次全盘扫一遍能把加载页卡住十几秒。现在改成读这里：
    值由后台预热线程填（`AppConfig.autofill(deep=True)` 会走同一套探测），
    还没填好就先返回空串，前端稍后再刷新一次即可（2026-10-01 改）。
    """
    return _DETECT_CACHE.get(key, "")


def auto_detect_game_dir(refresh: bool = False) -> str:
    """自动搜索《终末地》本体目录（即含 Endfield.exe 的那层）。

    依次尝试：常见启动器布局（Hypergryph Launcher / GRYPHLINK）→ 各盘符浅层
    扫描 `\\games\\Endfield Game`。搜不到返回空串，由调用方提示用户手填。
    """
    if not refresh and "game_dir" in _DETECT_CACHE:
        return _DETECT_CACHE["game_dir"]
    result = _scan_game_dir()
    # **不要缓存空结果**：搜索失败常常是一时的（程序刚启动、某个盘暂时不可访问等），
    # 一旦把空串固化下来，之后所有调用都会拿到空 —— 表现为「游戏目录未定位」，并连带
    # sbm 检查报「注入不完整」（2026-09-29 定位到的两个现象是同一个根因）。
    if result:
        _DETECT_CACHE["game_dir"] = result
    return result


def auto_detect_game_exe(refresh: bool = False) -> str:
    """返回探测到的《终末地》主程序路径（`<游戏目录>/Endfield.exe`）；不存在则返回空串。"""
    game_dir = auto_detect_game_dir(refresh=refresh)
    if not game_dir:
        return ""
    exe = Path(game_dir) / "Endfield.exe"
    return str(exe) if exe.is_file() else ""


def _scan_game_dir() -> str:
    layouts = (
        "games/Endfield Game",
        "games/EndField Game",
        "games/Arknights Endfield",
        "Endfield Game",
        "EndField Game",
        "Arknights Endfield",
    )
    drives = available_drives()
    # ① 常见启动器目录
    for drive in drives:
        for parent in ("Hypergryph Launcher", "GRYPHLINK", "Program Files/GRYPHLINK", "Games/Hypergryph Launcher"):
            base = os.path.join(drive, parent)
            if not os.path.isdir(base):
                continue
            for layout in layouts:
                candidate = os.path.join(base, layout)
                if os.path.isfile(os.path.join(candidate, "Endfield.exe")):
                    return str(Path(candidate))
    # ② 盘符下一层扫描（覆盖自定义安装位置）
    for drive in drives:
        try:
            with os.scandir(drive) as scan:
                for entry in scan:
                    try:
                        if not entry.is_dir(follow_symlinks=False):
                            continue
                    except OSError:
                        continue
                    for layout in layouts:
                        candidate = os.path.join(entry.path, layout)
                        try:
                            if os.path.isfile(os.path.join(candidate, "Endfield.exe")):
                                return str(Path(candidate))
                        except OSError:
                            continue
        except OSError:
            continue
    return ""


def auto_detect_xxmi(refresh: bool = False) -> str:
    """找 XXMI Launcher：**优先用工作区内嵌的那份**，再退到外部安装。

    带缓存（与 migoto / launcher 的探测保持一致）：它会浅扫所有盘符，
    界面刷新时同步调用能把加载页卡住十几秒（2026-10-01 改）。
    """
    if not refresh and "xxmi" in _DETECT_CACHE:
        return _DETECT_CACHE["xxmi"]
    result = _scan_xxmi()
    if result:
        _DETECT_CACHE["xxmi"] = result
    return result


def _scan_xxmi() -> str:
    builtin = DEFAULT_DATA_ROOT / "builtin" / "XXMI"
    for candidate in (
        builtin / "Resources" / "Bin" / "XXMI Launcher.exe",
        builtin / "XXMI Launcher.exe",
    ):
        if candidate.is_file():
            return str(candidate)
    appdata = Path(os.environ.get("APPDATA", ""))
    localappdata = Path(os.environ.get("LOCALAPPDATA", ""))
    home = Path.home()
    roots = [
        appdata / "XXMI Launcher",
        localappdata / "XXMI Launcher",
        localappdata / "Programs" / "XXMI Launcher",
        home / "XXMI Launcher",
        Path("C:/XXMI Launcher"),
        Path("D:/XXMI Launcher"),
        Path("C:/Program Files/XXMI Launcher"),
        Path("D:/Program Files/XXMI Launcher"),
    ]
    for root in roots:
        for candidate in (
            root / "Resources" / "Bin" / "XXMI Launcher.exe",
            root / "XXMI Launcher.exe",
        ):
            if candidate.is_file():
                return str(candidate)
    # Shallow scan of common drive roots for folders whose name contains xxmi.
    for drive in available_drives():
        try:
            with os.scandir(drive) as scan:
                for entry in scan:
                    if "xxmi" not in entry.name.lower():
                        continue
                    try:
                        if not entry.is_dir(follow_symlinks=False):
                            continue
                    except OSError:
                        continue
                    for candidate in (
                        os.path.join(entry.path, "Resources", "Bin", "XXMI Launcher.exe"),
                        os.path.join(entry.path, "XXMI Launcher.exe"),
                    ):
                        if os.path.isfile(candidate):
                            return str(Path(candidate))
        except OSError:
            continue
    found = shutil.which("XXMI Launcher.exe")
    return found or ""


def auto_detect_secondary_motion() -> str:
    """找 SecondaryMotion 工具目录（含 Manager exe 的那层）。

    优先用工作区内嵌的那份（runtime\\secondary_motion），再扫外部安装目录。
    """
    builtin = DEFAULT_DATA_ROOT / "secondary_motion"
    for candidate in (
        builtin / "SecondaryMotion" / "SecondaryMotion.Manager.exe",
        builtin / "SecondaryMotion.Manager.exe",
    ):
        if candidate.is_file():
            return str(builtin)

    for drive in available_drives():
        try:
            with os.scandir(drive) as scan:
                for entry in scan:
                    low = entry.name.lower()
                    if not ("shakingbreast" in low or low.startswith("secondarymotion") or "secondary-motion" in low):
                        continue
                    try:
                        if not entry.is_dir(follow_symlinks=False):
                            continue
                    except OSError:
                        continue
                    for candidate in (
                        os.path.join(entry.path, "SecondaryMotion", "SecondaryMotion.Manager.exe"),
                        os.path.join(entry.path, "SecondaryMotion.Manager.exe"),
                    ):
                        if os.path.isfile(candidate):
                            return str(Path(entry.path))
        except OSError:
            continue
    return ""


def auto_detect_migoto_loader(refresh: bool = False) -> str:
    if not refresh and "migoto" in _DETECT_CACHE:
        return _DETECT_CACHE["migoto"]
    result = _scan_migoto_loader()
    # ⚠️ **空结果不进缓存**（2026-10-04 修，与 game_dir / xxmi 对齐）：
    # 探测失败常常是**一时**的（刚启动时盘还没就绪、被杀软拖慢、UAC 未提权），
    # 一旦把空串固化进进程内缓存，之后所有调用都拿空 —— 一键启动时就会「定位不到
    # 3DMigoto loader」。同一个问题另两处早已按这个写法处理（见 auto_detect_game_dir），
    # 这里与 launcher 是漏改的同一处。
    if result:
        _DETECT_CACHE["migoto"] = result
    return result


_MIGOTO_SKIP_ROOT_DIRS = frozenset({
    "$recycle.bin",
    "system volume information",
    "windows",
    "recovery",
    "perflogs",
    "msocache",
    "config.msi",
    "programdata",
})


def _walk_migoto_dir(dirpath: str, depth: int, max_depth: int = 4) -> str:
    """用 os.scandir 递归浅扫目录，找 loader.exe + d3d11.dll + d3dx.ini。"""
    try:
        with os.scandir(dirpath) as scan:
            subdirs: list[str] = []
            has_loader = False
            for entry in scan:
                name_low = entry.name.lower()
                if name_low == "loader.exe":
                    try:
                        if entry.is_file(follow_symlinks=False):
                            has_loader = True
                    except OSError:
                        pass
                    continue
                if depth < max_depth:
                    if depth == 0 and name_low in _MIGOTO_SKIP_ROOT_DIRS:
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            subdirs.append(entry.path)
                    except OSError:
                        continue
    except OSError:
        return ""
    if has_loader:
        if os.path.isfile(os.path.join(dirpath, "d3d11.dll")) and os.path.isfile(os.path.join(dirpath, "d3dx.ini")):
            return str(Path(dirpath) / "loader.exe")
    for sub in subdirs:
        found = _walk_migoto_dir(sub, depth + 1, max_depth)
        if found:
            return found
    return ""


def _scan_migoto_loader() -> str:
    """Find a working 3DMigoto loader directory (loader.exe + d3d11.dll + d3dx.ini)."""
    # 打包后 `__file__` 指向 PyInstaller 的临时解包目录，这里必须用 PROJECT_ROOT
    # （= exe 所在目录），否则永远找不到内嵌的 runtime/migoto ——
    # 与 detect_project_root() 的约定保持一致（2026-10-01 修）。
    root = PROJECT_ROOT
    for internal in (root / "runtime" / "migoto" / "loader.exe", root / "runtime" / "builtin" / "XXMI" / "EFMI" / "loader.exe"):
        if internal.is_file():
            return str(internal)
    for drive in available_drives():
        found = _walk_migoto_dir(drive, 0, 4)
        if found:
            return found
    return ""


def auto_detect_official_launcher(refresh: bool = False) -> str:
    if not refresh and "launcher" in _DETECT_CACHE:
        return _DETECT_CACHE["launcher"]
    result = _scan_official_launcher()
    # ⚠️ **空结果不进缓存**（2026-10-04 修，理由同 auto_detect_migoto_loader）
    if result:
        _DETECT_CACHE["launcher"] = result
    return result


def _launcher_candidates(root: Path) -> list[Path]:
    """在启动器根目录下找 `Launcher.exe`（根目录或任意版本号子目录）。"""
    found: list[Path] = []
    root_str = str(root)
    direct = os.path.join(root_str, "Launcher.exe")
    if os.path.isfile(direct):
        found.append(Path(direct))
    sub_found: list[tuple[str, str]] = []
    try:
        with os.scandir(root_str) as scan:
            for entry in scan:
                try:
                    if not entry.is_dir(follow_symlinks=False):
                        continue
                except OSError:
                    continue
                candidate = os.path.join(entry.path, "Launcher.exe")
                if os.path.isfile(candidate):
                    sub_found.append((entry.name, candidate))
    except OSError:
        return found
    sub_found.sort(key=lambda item: item[0], reverse=True)
    for _name, candidate in sub_found:
        found.append(Path(candidate))
    return found


def _scan_official_launcher() -> str:
    """Find the Hypergryph / Gryphline official launcher near the game directory."""
    # 先由自动搜到的游戏目录反推启动器（游戏目录通常是 <root>\\games\\Endfield Game）
    game = auto_detect_game_dir()
    if game:
        for parent in list(Path(game).parents)[:3]:
            found = _launcher_candidates(parent)
            if found:
                return str(found[0])
    for drive in available_drives():
        try:
            with os.scandir(drive) as scan:
                for entry in scan:
                    low = entry.name.lower()
                    if not any(tag in low for tag in ("hypergryph", "gryphline", "gryphlink")):
                        continue
                    try:
                        if not entry.is_dir(follow_symlinks=False):
                            continue
                    except OSError:
                        continue
                    found = _launcher_candidates(Path(entry.path))
                    if found:
                        return str(found[0])
        except OSError:
            continue
    return ""
