# SPDX-License-Identifier: AGPL-3.0-only
"""配置的**根路径**：数据根（可写）与资源根（只读）差在哪、打包后各指向哪。

这一份是"程序自己住哪儿"的唯一判据。两条容易搞反的规则（都有真实事故）：

* **数据根**（config.json / runtime / library）：打包成 exe 时必须落在 **exe 所在目录** ——
  PyInstaller 会把 `__file__` 指向临时解压目录（`sys._MEIPASS`），照旧用 `parents[1]` 会
  把用户的配置、Mod 库和日志写进临时目录，一退出就凭空消失。
* **资源根**（`web/`、随包 addon）：正好相反，必须走 `sys._MEIPASS`，否则打包后找不到。
  这是全项目**唯一**一份实现，`app._resource_root()` 与 ReShade addon 的定位都复用它 ——
  曾经因为两处各写一份，发布版里 addon 路径恒为 None（lesson 2026-10-01：onefile 下
  `__file__` 派生路径必须单独验）。

2026-12-08 v2 重构 · 卡「配置与路径」：从 config.py 原样搬出，语义与注释不变。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def detect_project_root() -> Path:
    """数据根目录（config.json / runtime / library 的所在地）。

    **打包成 exe 时必须落在 exe 所在目录**：PyInstaller 会把 `__file__` 指向它自己的
    临时解压目录（`sys._MEIPASS`），若照旧用 `parents[1]`，用户的配置、Mod 库和日志
    会被写进临时目录，一退出就凭空消失。

    Tauri 壳将后端释放到系统缓存目录运行时，会通过 `EMC_DATA_ROOT` 显式传入用户 exe
    所在目录，优先采纳该环境变量。
    """
    override = os.environ.get("EMC_DATA_ROOT", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


PROJECT_ROOT = detect_project_root()
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"
DEFAULT_DATA_ROOT = PROJECT_ROOT / "runtime"

# 内置 XXMI 里 Launcher exe 的已知布局（先精确、后兜底）。
# 用户 2026-10-01：「xxmi 如果留空应该就找内置正常会放的地方，没有就下载」。
BUILTIN_XXMI_EXE_NAMES = ("XXMI Launcher.exe", "XXMI-Launcher.exe")


def resource_root() -> Path:
    """**只读资源根**（`web/`、随包 addon 等）—— 与数据根正好相反。

    打包后 `--add-data` 的东西被解压到 PyInstaller 临时目录（`sys._MEIPASS`），
    所以这里必须走 `_MEIPASS`；源码方式跑就是工作区根。
    这是全项目**唯一**一份实现，`app._resource_root()` 与 ReShade addon 的定位都
    复用它 —— 曾经因为两处各写一份，发布版里 addon 路径恒为 None（lesson
    2026-10-01：onefile 下 `__file__` 派生路径必须单独验）。
    """
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", None) or Path(sys.executable).resolve().parent)
    return Path(__file__).resolve().parents[1]


def resolve_dependency_manifest(value: str, base_dir: Path) -> Path:
    """依赖清单路径：数据根那份优先；默认名缺失时回退到随包资源里的默认清单。"""
    raw = str(value or "dependencies.json").strip()
    resolved = Path(raw).expanduser()
    if not resolved.is_absolute():
        resolved = base_dir / resolved
    resolved = resolved.resolve()
    if resolved.is_file():
        return resolved
    if raw == "dependencies.json":
        bundled = resource_root() / "dependencies.json"
        if bundled.is_file():
            return bundled
    return resolved


def builtin_xxmi_launcher(builtin_runtime_root: Path) -> Path | None:
    """在内置运行环境里找 XXMI Launcher（找不到返回 None，调用方会去下载）。"""
    root = Path(builtin_runtime_root) / "XXMI"
    if not root.is_dir():
        return None
    candidates: list[Path] = []
    for name in BUILTIN_XXMI_EXE_NAMES:
        candidates.append(root / "Resources" / "Bin" / name)
        candidates.append(root / name)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    # 兜底：XXMI 换过目录布局（Resources/Bin 之外），浅层扫两层即可，不做全盘扫描
    for name in BUILTIN_XXMI_EXE_NAMES:
        for hit in sorted(root.glob(f"*/{name}")) + sorted(root.glob(f"*/*/{name}")):
            if hit.is_file():
                return hit
    return None


#: 兼容旧名（拆包前叫 `_detect_project_root` / `_BUILTIN_XXMI_EXE_NAMES`）。
_detect_project_root = detect_project_root
_BUILTIN_XXMI_EXE_NAMES = BUILTIN_XXMI_EXE_NAMES
