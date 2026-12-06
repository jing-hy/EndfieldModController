# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃包·旁证：Mods 树清单、Windows 事件日志、XXMI 日志与配置。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import shutil
import subprocess
import time

from pathlib import Path
from ..config import AppConfig



def _collect_event_log(config: AppConfig, bundle_dir: Path, started_at: float | None) -> None:
    """把该时段的 Windows 事件日志导出来 —— 应用崩溃/挂起事件会写**出错模块名**。"""
    import subprocess

    since = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime((started_at or time.time()) - 300))
    ps = (
        "$ErrorActionPreference='SilentlyContinue';"
        f"Get-WinEvent -FilterHashtable @{{LogName='Application','System';StartTime='{since}'}} "
        "-MaxEvents 400 | Select-Object TimeCreated,Id,LevelDisplayName,ProviderName,Message | Format-List"
    )
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                             capture_output=True, text=True, encoding="utf-8", errors="replace",
                             timeout=60, creationflags=flags)
        text = (out.stdout or "") + (out.stderr or "")
        if text.strip():
            (bundle_dir / "windows-events.txt").write_text(text, encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass




def _collect_xxmi_log(config: AppConfig, bundle_dir: Path) -> None:
    """XXMI 自己的日志（注入记录、dll_paths、错误都在里面）。"""
    try:
        from .config import auto_detect_xxmi
        root = auto_detect_xxmi()
        if not root:
            return
        for candidate in (Path(root) / "XXMI Launcher Log.txt",):
            if candidate.is_file() and candidate.stat().st_size <= 16 * 1024 * 1024:
                shutil.copy2(candidate, bundle_dir / "xxmi-launcher-log.txt")
        # 配置也带上：active_importer / extra_libraries / 签名长度都在这
        cfg = Path(root) / "XXMI Launcher Config.json"
        if cfg.is_file() and cfg.stat().st_size <= 2 * 1024 * 1024:
            shutil.copy2(cfg, bundle_dir / "xxmi-config.json")
    except Exception:  # noqa: BLE001
        pass




def _collect_mods_tree(config: AppConfig, bundle_dir: Path) -> int:
    """**把整个 EFMI `Mods` 目录的文件收进包**（2026-10-01 用户要求：
    「上传包加一项，增加整个 mod 目录中的文件」）。

    取舍：**诊断价值高的小文本（`.ini`/`.json`/`.txt`/`.cfg`/`.tsv` 等）一律收**；
    大资源（`.dds`/`.buf`/`.mesh`）**只登记进清单**（含大小与 sha256），因为它们对定位问题
    没有信息量、却能把包撑到几百 MB。**清单永远完整列出所有文件**，并在表头写明收了多少、
    合计多大、上限多少。总量上限 200 MB、单文件 64 MB。
    """
    import hashlib

    try:
        from .config import auto_detect_migoto_loader

        loader = auto_detect_migoto_loader()
        mods = Path(loader) / "Mods" if loader else None
        if not mods or not mods.is_dir():
            return 0
    except Exception:  # noqa: BLE001
        return 0

    TEXT_EXT = {".ini", ".json", ".txt", ".cfg", ".md", ".xml", ".yaml", ".yml",
                ".log", ".tsv", ".csv"}
    LIMIT_TOTAL = 200 * 1024 * 1024
    LIMIT_FILE = 64 * 1024 * 1024

    def digest(path: Path) -> str:
        try:
            h = hashlib.sha256()
            with path.open("rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            return h.hexdigest()
        except OSError:
            return "?"

    listing: list[str] = []
    taken = 0
    total = 0
    for src in sorted(mods.rglob("*")):
        if not src.is_file():
            continue
        try:
            size = src.stat().st_size
        except OSError:
            continue
        rel = src.relative_to(mods)
        is_text = src.suffix.lower() in TEXT_EXT
        copy_it = (total + size <= LIMIT_TOTAL and size <= LIMIT_FILE
                   and (is_text or size <= 2 * 1024 * 1024))
        if copy_it:
            try:
                dest = bundle_dir / "efmi-mods" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
                taken += 1
                total += size
                listing.append(f"{rel}\t{size} B\t已收入包")
            except OSError as exc:
                listing.append(f"{rel}\t{size} B\t复制失败: {exc}")
        else:
            listing.append(f"{rel}\t{size} B\t仅登记（sha256={digest(src)}）")

    header = (f"EFMI Mods 目录完整清单：共 {len(listing)} 个文件；"
              f"已收入包 {taken} 个、合计 {total / 1048576:.1f} MB"
              f"（上限 {LIMIT_TOTAL // 1048576} MB，单文件 {LIMIT_FILE // 1048576} MB）\n"
              f"目录: {mods}\n\n")
    (bundle_dir / "efmi-mods-tree.txt").write_text(header + "\n".join(listing) + "\n",
                                                   encoding="utf-8")
    return taken
