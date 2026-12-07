# SPDX-License-Identifier: AGPL-3.0-only
"""外部世界**在哪**：随包资产的落点、系统目录、XXMI 的配置与日志、扫盘。

这里只回答"东西在哪"与"读出来是什么"，不回答"要不要动它"：
候选路径的顺序、扫盘的深度上限、日志只读末尾 256 KB —— 都是**拆包前就有的**
实测结论（写在下面每一处的注释里），搬过来时原样保留。

⚠️ 只有一处与拆包前不同：开发期根目录用 `parents[2]`（本文件在
`endfieldmodcontroller/reshade/` 里，比原来的门面深一层）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from ..config import resource_root
from . import constants as _constants


def resource_roots() -> list[Path]:
    """找随包资产时要看的根：**资源根**（打包后 = `_MEIPASS`）在前，开发期工作区在后。"""
    roots = [resource_root()]
    if not getattr(sys, "frozen", False):
        roots.append(Path(__file__).resolve().parents[2])
    return roots


#: 随包自研面板 addon 的候选相对路径（按优先级）。
BUILT_ADDON_RELATIVE = (
    ("assets", "addon", _constants.ADDON_NAME),
    (_constants.ADDON_NAME,),
    ("reshade_addon", "build", _constants.ADDON_NAME),
    ("reshade_addon", "build", "endfieldmodcontroller.addon"),
    ("dist", _constants.ADDON_NAME),
    ("dist", "endfieldmodcontroller.addon"),
)


def built_addon_path() -> Path | None:
    """随包的自研 ReShade 面板（addon）在哪。

    ① 资源根（打包后 = PyInstaller 的 `_MEIPASS`，源码 = 工作区）——
       这是**唯一**在发布版里也能命中的位置（旧实现用
       `Path(__file__).parents[1] / "dist"`，onefile 下永远返回 None，
       部署那一步被静默跳过）；
    ② 开发期的构建产物目录。找不到时**由调用方记日志**，绝不静默。
    """
    seen: set[str] = set()
    for root in resource_roots():
        key = str(root).lower()
        if key in seen:
            continue
        seen.add(key)
        for parts in BUILT_ADDON_RELATIVE:
            candidate = root.joinpath(*parts)
            if candidate.is_file():
                return candidate
    return None


def system_font_dir() -> Path:
    """系统字体目录（用 `WINDIR`，与拆包前一致）。"""
    import os

    return Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"


#: 候选中文字体（按优先级：先雅黑，再黑体/等线/宋体）。
FONT_NAMES = ("msyh.ttc", "msyhbd.ttc", "simhei.ttf", "Deng.ttf", "simsun.ttc")


def program_data_dir() -> Path:
    import os

    return Path(os.environ.get("ProgramData", r"C:\ProgramData"))


def global_reshade_apps_path() -> Path:
    """全局 ReShade 的应用清单（`%ProgramData%\\ReShade\\ReShadeApps.ini`）。"""
    return program_data_dir() / "ReShade" / "ReShadeApps.ini"


def system_module_path(name: str) -> Path | None:
    """同名系统模块在 `System32` 里的位置（没有返回 None）。"""
    import os

    root = os.environ.get("SystemRoot") or r"C:\Windows"
    original = Path(root) / "System32" / name
    try:
        return original if original.is_file() else None
    except OSError:
        return None


def xxmi_config_path(launcher: Path) -> Path | None:
    """XXMI 的配置文件在哪（沿 launcher 往上三级各看一次）。"""
    candidates = [
        launcher.parent.parent.parent / "XXMI Launcher Config.json",
        launcher.parent.parent / "XXMI Launcher Config.json",
        launcher.parent / "XXMI Launcher Config.json",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def xxmi_log_candidates(launcher: Path, config_path: Path | None) -> list[Path]:
    """XXMI 启动日志的候选位置（配置目录 + launcher 往上三级）。"""
    bases = [p for p in (config_path.parent if config_path else None,
                         launcher.parent, launcher.parent.parent,
                         launcher.parent.parent.parent) if p is not None]
    seen: set[Path] = set()
    ordered: list[Path] = []
    for base in bases:
        if base in seen:
            continue
        seen.add(base)
        ordered.append(base / "XXMI Launcher Log.txt")
    return ordered


def find_endfield_dir_below(root: Path, *, max_depth: int, budget: int) -> Path | None:
    """在 `root` 下**有限层数、有限次数**地找一个含 `Endfield.exe` 的目录。

    限制是刻意的：`game_folder` 可能是个盘根（`E:/`），无限制遍历会把界面冻住
    （2026-10-01 的教训：`get_state()` 扫盘 18 秒 ⇒ 窗口白屏）。
    """
    queue: list[tuple[Path, int]] = [(root, 0)]
    visited = 0
    while queue and visited < budget:
        current, depth = queue.pop(0)
        if depth >= max_depth:
            continue
        try:
            children = sorted(current.iterdir())
        except OSError:
            continue
        for child in children:
            if not child.is_dir():
                continue
            visited += 1
            if (child / "Endfield.exe").is_file():
                return child
            if visited >= budget:
                break
            queue.append((child, depth + 1))
    return None


def endfield_local_low_dirs() -> list[Path]:
    """游戏自己的 LocalLow 目录候选（厂商两家的都认，见 `fsutil` 的注释）。"""
    from .. import fsutil

    return fsutil.endfield_local_low_dirs()


def auto_detect_game_dir() -> str | None:
    """兜底：全盘搜游戏本体（实现在 `config`，那里有缓存与盘符遍历）。"""
    from ..config import auto_detect_game_dir as _auto

    return _auto()
