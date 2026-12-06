# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃包·游戏侧：终末地自己的日志、全量 Player.log、崩溃转储、游戏配置、注入文件。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import shutil

from pathlib import Path
from ..config import AppConfig

from . import paths as _paths



def collect_game_logs(config: AppConfig, dest: Path) -> list[str]:
    """把**终末地自己的日志**复制到 dest（Player.log / CrashSight / 崩溃转储）。"""
    dest.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    low = _paths._endfield_local_low()
    for name in ("Player.log", "Player-prev.log"):
        src = low / name
        if src.is_file():
            try:
                shutil.copy2(src, dest / f"Endfield-{name}")
                copied.append(f"Endfield-{name}")
            except OSError:
                pass
    # Hypergryph 启动器/游戏日志（体积大，只取最近一个的尾部）
    for extra in (low.parent / "33a0a6296a20400d503c59ac0fd6341e" / "logs" / "games.log",):
        if extra.is_file():
            try:
                lines = extra.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
                (dest / "launcher-games-tail.log").write_text("\n".join(lines), encoding="utf-8")
                copied.append("launcher-games-tail.log")
            except OSError:
                pass
    from .. import reshade_integration

    game_dir = reshade_integration.detect_game_dir(config)
    if game_dir is not None:
        cs = game_dir / "CrashSightLog"
        if cs.is_dir():
            files = sorted(cs.glob("CrashSight.*.log"), key=lambda p: p.stat().st_mtime, reverse=True)[:6]
            for f in files:
                try:
                    shutil.copy2(f, dest / f"CrashSight-{f.name}")
                    copied.append(f"CrashSight-{f.name}")
                except OSError:
                    pass
    root = _paths._crash_root()
    if root.is_dir():
        dirs = sorted([d for d in root.iterdir() if d.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)[:2]
        for d in dirs:
            target = dest / f"Endfield-{d.name}"
            try:
                shutil.copytree(d, target, dirs_exist_ok=True)
                copied.append(f"Endfield-{d.name}/")
            except OSError:
                pass
    return copied




def _collect_full_game_logs(config: AppConfig, bundle_dir: Path) -> None:
    """**完整的** `Player.log`（含 `-prev`）—— 不再只取尾部 15 行。

    "跑四十多秒就闪退"的关键信息在**退出前最后几十行**，而此前的包只收尾部，
    且夹在报告正文里；现在整份收进来。
    """
    low = _paths._endfield_local_low()
    for name in ("Player.log", "Player-prev.log"):
        src = low / name
        if src.is_file() and src.stat().st_size <= 32 * 1024 * 1024:
            try:
                shutil.copy2(src, bundle_dir / f"Endfield-{name}")
            except OSError:
                pass




def _collect_crash_dumps(config: AppConfig, bundle_dir: Path) -> int:
    """官方崩溃转储目录 `Crashes/Crash_*`（含 crash.dmp / error.log / output_log.txt）。

    这是判断"到底崩没崩、崩在哪个模块"的一手材料；此前完全没进包。
    """
    root = _paths._crash_root()
    if not root.is_dir():
        return 0
    taken = 0
    try:
        dirs = sorted((d for d in root.iterdir() if d.is_dir()),
                      key=lambda d: d.stat().st_mtime, reverse=True)[:3]
    except OSError:
        return 0
    for d in dirs:
        dest = bundle_dir / "official-crash" / d.name
        try:
            dest.mkdir(parents=True, exist_ok=True)
        except OSError:
            continue
        for src in sorted(d.rglob("*")):
            if not src.is_file():
                continue
            try:
                if src.stat().st_size > 64 * 1024 * 1024:   # 单个 dmp 一般几十 MB，过大的跳过
                    continue
                shutil.copy2(src, dest / src.name)
                taken += 1
            except OSError:
                continue
    return taken




def _collect_game_config(config: AppConfig, bundle_dir: Path) -> None:
    """EFMI 侧的配置与 Mod 清单 —— 判断"按键/Mod 状态"必须的两份文件。"""
    try:
        from .config import auto_detect_migoto_loader  # 延迟导入避免循环依赖
        loader = auto_detect_migoto_loader()
        if loader:
            root = Path(loader)
            for name in ("d3dx.ini", "d3dx_user.ini"):
                src = root / name
                if src.is_file() and src.stat().st_size <= 8 * 1024 * 1024:
                    shutil.copy2(src, bundle_dir / f"efmi-{name}")
            mods = root / "Mods"
            if mods.is_dir():
                listing = []
                for item in sorted(mods.iterdir()):
                    try:
                        kind = "dir" if item.is_dir() else f"{item.stat().st_size} B"
                    except OSError:
                        kind = "?"
                    listing.append(f"{item.name}\t{kind}")
                (bundle_dir / "efmi-mods-listing.txt").write_text(
                    "EFMI Mods 目录清单\n" + "\n".join(listing) + "\n", encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass




def _collect_injection_files(config: AppConfig, bundle_dir: Path) -> None:
    """收**注入链上的文件本体**（2026-10-05 用户批准：「加一下」）。

    收三样，都是"光有哈希查不了、必须有本体"的东西：

    * **`ReShade.ini` 正文**（2 KB 级）—— 诊断包以前只收它的哈希，于是**看不到里面写了什么**。
      而 DLSS5 / 第一人称的钩子开关、`[RenoDX.DLSS5]` 段（含已知会破坏第一人称相机 hook 的
      `NeuralUplift`）全在那里面。实测反馈者那份只有 **2,259 B**、开发机是 **6,708 B**，
      差三倍却无从比对 —— 2 KB 的东西收不到纯亏。两份都收：部署源 + **生效那份**
      （`RESHADE_BASE_PATH_OVERRIDE` 指向 `runtime\\reshade`）。
    * **游戏目录里的 proxy 本体**（`d3dcompiler_47.dll` / `vulkan-1.dll` / `plugin\\*.dll`）：
      各几十 KB。反馈者那份 `d3dcompiler_47.dll` 是 **35,840 B**，开发机是 **14,336 B**，
      **不是同一个版本** —— 只有拿到本体，才能对他的文件跑依赖检查（`pedeps`）。
    """
    # ① 两份 ReShade.ini 的正文
    try:
        candidates: list[tuple[str, Path]] = [("dlss5", Path(config.dlss5_path) / "ReShade.ini")]
        runtime_ini = Path(config.reshade_runtime_path) / "ReShade.ini"
        candidates.append(("effective", runtime_ini))
        for tag, src in candidates:
            if src.is_file() and src.stat().st_size <= 2 * 1024 * 1024:
                shutil.copy2(src, bundle_dir / f"reshade-{tag}-ReShade.ini")
    except Exception:  # noqa: BLE001
        pass
    # ② 游戏目录里的 proxy 本体（含 plugin\ 下的 DLL）
    try:
        from .. import reshade_integration

        game_dir = reshade_integration.detect_game_dir(config, prefer_actual=True)
        if game_dir is not None:
            for name in reshade_integration.LOADER_PROXY_MODULES:
                src = game_dir / name
                try:
                    if src.is_file() and src.stat().st_size <= 8 * 1024 * 1024:
                        shutil.copy2(src, bundle_dir / f"game-{name}")
                except OSError:
                    continue
            plugin_dir = game_dir / reshade_integration.PLUGIN_DIR_NAME
            if plugin_dir.is_dir():
                for item in sorted(plugin_dir.glob("*.dll")):
                    try:
                        if item.is_file() and item.stat().st_size <= 32 * 1024 * 1024:
                            shutil.copy2(item, bundle_dir / f"game-plugin-{item.name}")
                    except OSError:
                        continue
    except Exception:  # noqa: BLE001
        pass
