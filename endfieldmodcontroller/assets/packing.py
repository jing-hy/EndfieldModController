# SPDX-License-Identifier: AGPL-3.0-only
"""分卷流式解压与**原子落位**（怎么把 `.xz` 分卷安全地变成一个文件）。

设计要点（都对应用户踩过的坑）：

* **流式**：按分卷顺序喂 `LZMADecompressor`，全程不把 165 MB 读进内存；
* **先校验后落盘**：解压到同目录的 `.mc-tmp`，比对大小与 sha256 通过后
  `os.replace` 原子改名——中途断电/磁盘满不会留下半截的 DLL；
* **临时文件独一无二**：见下面 `staging_path()`。

⚠️ 本文件只做"怎么动手"，不判断"这次要不要展开"（那在 `usecases/assets/`）。
"""
from __future__ import annotations

import lzma
import os
import shutil
import threading
import time
from pathlib import Path
from typing import Any, Callable

from ..config import AppConfig
from ..messages import msg

from .constants import CHUNK, DLSSNR_TARGET, TMP_SUFFIX
from .digest import sha256_file
from .models import AssetResult, Progress

# ★ 展开的**并发保护**（2026-10-05 修；反馈者 23:50 那份日志是现场）：
#   一键启动会在两条路径上各展开一次（`initialize.ensure_all` 与 `ensure_injections`），
#   而临时文件原先用**固定名**（`<目标>.mc-tmp`）⇒ 两个线程踩同一个 tmp：
#   一个在算 sha256 时读到另一个正在写的内容 ⇒ 日志报
#   「sha256 校验失败（得到 2d8b3e2f…，期望 e16bcf15…）」，**运气差还会把半成品落位**。
#   现在两道闸：① `ensure_all` 整段串行（省掉重复的 165 MB 干活，锁在组合根）；
#   ② 临时文件名带 pid + 线程号（即便真有并发也互不踩，各写各的、各自校验后原子替换）。
_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()


def target_lock(target: Path) -> threading.Lock:
    """取这个目标文件专属的进程内锁（懒建；键按小写路径，Windows 不区分大小写）。

    ⚠️ 当前展开路径**没有**用它（并发保护改由"整段串行 + 唯一临时名"两道闸承担，
    见上面那段）。保留它是为了不丢这条既有的并发原语：将来若要按目标粒度加锁
    （例如并行展开多个小资产），判据与键规则仍只有这一处。
    """
    key = str(target).lower()
    with _LOCKS_GUARD:
        lock = _LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _LOCKS[key] = lock
        return lock


def staging_path(target: Path) -> Path:
    """展开用的临时文件：**每次独一无二**。

    必须和目标**同目录**（`os.replace` 跨盘会报 `WinError 17`），所以只加后缀、不换目录。
    """
    return Path(target).with_name(f"{Path(target).name}.{os.getpid()}-{threading.get_ident()}{TMP_SUFFIX}")


def import_staging_path(directory: Path) -> Path:
    """导入单个运行库时的暂存文件（也必须**在目标目录里**，跨盘 `os.replace` 会报 WinError 17）。"""
    return Path(directory) / f"nvngx_dlssnr.import-{os.getpid()}.tmp"


def decompress_parts(parts: list[Path], dest: Path, *, progress: Progress, name: str) -> int:
    """按序拼接分卷并流式解压到 dest，返回写出的字节数。"""
    total = sum(part.stat().st_size for part in parts)
    written = 0
    done = 0
    decompressor = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    with open(dest, "wb") as out:
        for part in parts:
            with open(part, "rb") as fh:
                while True:
                    chunk = fh.read(CHUNK)
                    if not chunk:
                        break
                    done += len(chunk)
                    data = decompressor.decompress(chunk)
                    if data:
                        out.write(data)
                        written += len(data)
                    if progress:
                        progress(name, done, total)
            if decompressor.eof:
                break
        if not decompressor.eof:
            raise lzma.LZMAError(msg("pack.incomplete_stream"))
    return written


def ensure_file(
    config: AppConfig,
    name: str,
    entry: dict[str, Any],
    root: Path,
    *,
    group: str = "",
    progress: Progress = None,
    log: Callable[[str], None] | None = None,
    force: bool = False,
    verify: bool = False,
    install_as: str = "",
) -> AssetResult:
    """确保 `dlss5_dir\\<name>` 在位（缺失/损坏时从内置资产展开）。

    `install_as`：把源资产落成**另一个目标名** —— DLSS5 运行库的变体机制用它
    （源文件叫 `nvngx_dlssnr.sf.dll`，但 NGX 只认 `nvngx_dlssnr.dll`）。留空 = 原名。
    """
    target = config.dlss5_path / (install_as or name)
    expected_size = int(entry.get("size") or 0)
    expected_sha = str(entry.get("sha256") or "")

    if target.is_file() and not force:
        size = target.stat().st_size
        if not expected_size or size == expected_size:
            if verify and expected_sha:
                actual = sha256_file(target)
                if actual == expected_sha:
                    return AssetResult(name, "present", f"{size:,} B（已校验）", size, actual, str(target), group)
                if log:
                    log(f"{name}: 内容校验不符，将从内置资产修复")
            else:
                return AssetResult(name, "present", f"{size:,} B 已就位", size, "", str(target), group)
        elif log:
            log(f"{name}: 现有文件 {size:,} B 与内置版本 {expected_size:,} B 不符，重新展开")

    part_names = [str(p) for p in (entry.get("parts") or [])]
    if not part_names:
        return AssetResult(name, "missing_source", "清单里没有分卷记录", 0, "", str(target), group)
    parts = [root / part for part in part_names]
    missing = [part.name for part in parts if not part.is_file()]
    if missing:
        return AssetResult(
            name, "missing_source",
            f"内置资产缺分卷 {missing}（重新运行 scripts\\pack_nvngx_assets.py）",
            0, "", str(target), group,
        )

    packed_bytes = sum(part.stat().st_size for part in parts)
    try:
        config.dlss5_path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return AssetResult(name, "error", f"无法创建 {config.dlss5_path}: {exc}", 0, "", str(target), group)

    try:
        free = shutil.disk_usage(config.dlss5_path).free
        if expected_size and free < expected_size + (16 << 20):
            return AssetResult(
                name, "error",
                f"磁盘空间不足：需要约 {expected_size // 1048576} MB，可用 {free // 1048576} MB",
                0, "", str(target), group,
            )
    except OSError:
        pass

    # ⚠️ 临时文件必须**独一无二**（2026-10-05 修）：固定名时两个并发展开会互踩，
    #    一个算出的是另一个正在写的内容 ⇒ 假报 sha256 失败、甚至把半成品落位。
    tmp = staging_path(target)
    started = time.time()
    if log:
        log(f"展开内置资产 {name}（{packed_bytes / 1048576:.1f} MB 压缩包 → {expected_size / 1048576:.1f} MB）")
    actual_sha = ""
    try:
        written = decompress_parts(parts, tmp, progress=progress, name=name)
        if expected_size and written != expected_size:
            raise lzma.LZMAError(msg("pack.size_mismatch", written=written, expected_size=expected_size))
        actual_sha = sha256_file(tmp)
        if expected_sha and actual_sha != expected_sha:
            raise lzma.LZMAError(msg("pack.sha256_mismatch",
                                      actual=actual_sha[:16], expected=expected_sha[:16]))
        os.replace(tmp, target)
    except (OSError, lzma.LZMAError, EOFError) as exc:
        try:
            tmp.unlink()
        except OSError:
            pass
        return AssetResult(name, "error", f"展开失败: {exc}", 0, "", str(target), group)
    elapsed = time.time() - started
    return AssetResult(
        name, "extracted",
        f"已从内置资产展开（{target.stat().st_size:,} B，{elapsed:.1f}s）",
        target.stat().st_size, actual_sha, str(target), group, elapsed,
    )


def copy_plain_dll(
    config: AppConfig, source: Path | None, target: Path,
    *, log: Callable[[str], None] | None = None,
) -> AssetResult:
    """把下载来的**裸 dll** 复制成目标名（旧的先备份成 `.bak-<时间戳>`）。"""
    if source is None or not source.is_file():
        return AssetResult(DLSSNR_TARGET, "missing_source", "下载来的运行库不在位", 0, "", str(target), "nvngx")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file():
            backup = target.with_name(target.name + f".bak-{time.strftime('%Y%m%d-%H%M%S')}")
            try:
                shutil.copy2(target, backup)
            except OSError:
                pass
        # ⚠️ 临时文件必须**独一无二**（2026-10-05 修）：固定名时两个并发展开会互踩，
        #    一个算出的是另一个正在写的内容 ⇒ 假报 sha256 失败、甚至把半成品落位。
        tmp = staging_path(target)
        shutil.copy2(source, tmp)
        os.replace(tmp, target)
    except OSError as exc:
        return AssetResult(DLSSNR_TARGET, "error", f"复制运行库失败: {exc}", 0, "", str(target), "nvngx")
    if log:
        log(f"已按显卡架构切换运行库：{source.name} → {target.name}")
    return AssetResult(
        DLSSNR_TARGET, "extracted",
        f"已从 {source.name} 切换（{target.stat().st_size:,} B）",
        target.stat().st_size, "", str(target), "nvngx",
    )
