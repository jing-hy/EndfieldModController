# SPDX-License-Identifier: AGPL-3.0-only
"""Streamline / NGX server manifest 损坏：判据与自动替换。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import shutil
import time

from pathlib import Path
from typing import Any, Callable
from ..config import AppConfig
from ..messages import msg

from . import constants as _constants
from . import paths as _paths



def _broken_config_file(path: Path) -> str:
    r"""这份 NGX / Streamline 配置是不是**坏到读不了**（返回原因，正常则空串）。

    为什么按内容判而不是按文件名（2026-10-06 两位反馈者对照，报的是同一条
    `parseServerManifest` 错，但坏的文件不同）：
      * 一位 `nvngx_server_config.txt` = **0 字节**，`nvngx_mapping.json` = 700 B（正常）；
      * 另一位 `nvngx_server_config.txt` = 5,296 B（正常），**`nvngx_mapping.json` = 0 字节**。
    判据只认三种**确定**的坏：空文件 / `.json` 解析失败 / 含 NUL 或大量不可打印字节。
    """
    try:
        size = path.stat().st_size
    except OSError:
        return ""
    if size == 0:
        return msg("crash.streamline.broken.empty")
    if size > 4 * 1024 * 1024:                       # 大文件不动（那不是"读不懂的清单"）
        return ""
    try:
        raw = path.read_bytes()
    except OSError:
        return ""
    if b"\x00" in raw:
        return msg("crash.streamline.broken.nul")
    if path.suffix.lower() == ".json":
        import json as _json

        try:
            _json.loads(raw.decode("utf-8", errors="strict"))
        except Exception as exc:  # noqa: BLE001
            return msg("crash.streamline.broken.json", kind=type(exc).__name__)
    else:
        printable = sum(1 for b in raw if 9 <= b <= 13 or 32 <= b < 127 or b >= 128)
        if printable < len(raw) * 0.9:
            return msg("crash.streamline.broken.unprintable")
    return ""




def streamline_manifest_broken(config: AppConfig, *, since: float | None = None) -> str:
    """游戏当前 `Player.log` 里有没有"Streamline 读不懂它的 server manifest"。

    仅检查当前活跃的 `Player.log`（跳过轮转的 `Player-prev.log` 与归档旧日志），
    防止修好后仍被历史日志劫持并反复搬走健康的 NGX 清单。
    """
    for path in _paths._player_log_candidates(config):
        if "prev" in path.name.lower():
            continue
        if not path.is_file():
            continue
        try:
            if since and path.stat().st_mtime < float(since):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        hits = sum(1 for line in text.splitlines()
                   if any(mark in line for mark in _constants._STREAMLINE_MANIFEST_MARKERS))
        if hits:
            return msg("crash.streamline.manifest_unreadable", hits=hits)
        break
    return ""




def streamline_ota_files(config: AppConfig) -> list[Path]:
    r"""要清理的 NGX / Streamline 缓存文件（server manifest 与 OTA 缓存）。

    只列**确定的目标**：NGX 的 `models\config\versions\*\files\nvngx_server_config.txt`
    与 Streamline 用户目录下的小文件。**不碰** `nvngx_config.txt` / `sl_sdk_*` 这些
    内容正常、驱动需要的表。
    """
    out: list[Path] = []
    # ⚠️ **必须遍历 `nvidia_config_roots()` 的全部候选根**（2026-10-06 第二次踩坑）：
    #   采集列出了 6 个根，而这里一度只写 `%LOCALAPPDATA%\NVIDIA\NGX` 一个 ⇒
    #   反馈者的坏配置在别的根里 ⇒ 判据命中但"没找到可清理的缓存文件"，修复没做。
    for root in _paths.nvidia_config_roots():
        if not root.is_dir():
            continue
        if root.name.lower() == "ngx":
            # ① **按内容判坏**：两位反馈者坏的文件不同（一位空的是 `nvngx_server_config.txt`、
            #    另一位空的是 `nvngx_mapping.json`），报的却是同一条 `parseServerManifest` 错
            #    ⇒ 只按文件名挑会漏掉一半。
            for item in sorted(root.glob("models/config/versions/*/files/*")):
                if item.is_file() and _broken_config_file(item):
                    out.append(item)
            # ② 名字直接对应报错函数的那份（server manifest）——内容看着正常也一并搬走
            out.extend(sorted(root.glob("models/config/versions/*/files/nvngx_server_config.txt")))
            # ③ ★★ **`nvngx_deny_list.txt` 才是 `ota.cpp` 真正读的那个清单**（2026-10-06 定案）。
            #    它的内容就是 `[streamline-ota]` 段（正常机器上 33 B：`[streamline-ota]` +
            #    `app_xxx = 1`），而反馈者那台 **是 0 字节** ⇒
            #    `[streamline][error] ota.cpp:329[parseServerManifest] Unexpected line in
            #    manifest file` ⇒ 内存暴涨后进程自己退出。
            #    ⚠️ **必须与上面那份成组一起清**：v1.0.24 只清了 `server_config`，
            #    结果驱动重建 OTA 时把 `deny_list` 写坏（那时它还不是 0 字节，按内容判不到）
            #    ⇒ 症状照旧。成组清掉、让驱动整套重建才有效。
            out.extend(sorted(root.glob("models/config/versions/*/files/nvngx_deny_list.txt")))
        else:
            for item in sorted(root.rglob("*")):
                if not item.is_file():
                    continue
                # **只取与 manifest / OTA 缓存有关的**（更保守：别把整个目录内容都搬走）
                name = item.name.lower()
                if any(key in name for key in ("manifest", "server", "ota", "cache")):
                    out.append(item)
    # 去重（①② 可能命中同一个文件）
    seen: set[str] = set()
    unique: list[Path] = []
    for path in out:
        key = str(path).lower()
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique




def repair_streamline_manifest(config: AppConfig, *,
                               log: Callable[[str], None] | None = None) -> list[str]:
    """把坏的 server manifest / OTA 缓存**备份移走**（只搬不删，驱动下次启动会重建）。

    返回被移走的文件名。**只有在判据命中时才会被调用**（见 `initialize` 的自检项）。
    """
    moved: list[str] = []
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for path in streamline_ota_files(config):
        try:
            dest = path.with_name(path.name + f".mc-backup-{stamp}")
            shutil.move(str(path), str(dest))
        except OSError:
            continue
        moved.append(path.name)
    if moved and log:
        log("Streamline/NGX 的 server manifest 缓存已备份移走（驱动下次启动会自动重建）："
            + "、".join(moved[:6]) + ("…" if len(moved) > 6 else ""))
    return moved
