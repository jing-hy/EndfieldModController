# SPDX-License-Identifier: AGPL-3.0-only
r"""着色器缓存（PSO cache）与显卡驱动不匹配时**自动**改名，让游戏重建。

## 为什么（2026-12-02 现场）

用户机 11-22 更新 NVIDIA 驱动（32.0.13xxx → 32.0.16.2140）后没清缓存，游戏日志出现：

    [Error] Vulkan PSO: Invalid or outdated unity cache header
    [Error] Vulkan PSO: Unable to get cache data size [...vulkan_pso_cache...]

随后崩在交换链 / PSO 初始化（HGSwapchain Adjust 之后、HGCreateSwapchain 之前）。
项目自己的开发日志（docs/dev/）早就记过这条：**更新 NVIDIA 驱动后必须清着色器缓存**
（dx11_pso_cache.bin / vulkan_pso_cache.bin，必要时还有 NVIDIA DXCache）。

## 判据：只比时间，不猜格式

缓存格式是 Unity / 游戏私有的，项目里没有权威定义 —— **不解析内容**。只用：

    cache.mtime + 60s < driver.mtime  ⇒ 驱动比缓存新 ⇒ 缓存是旧驱动时代的

反过来（缓存比驱动新）不动：那是游戏在当前驱动下重建过的缓存。
读不到驱动文件时**整个跳过**（宁可不做，也不误删用户的缓存）。

## 动作：改名，不删除

<name> → <name>.stale-<时间戳>（同盘 rename，秒级、可回滚）。
按用户 2026-12-02 的要求：**自动处理、不问、不弹窗**，只在启动日志里写一行。
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Callable

CACHE_NAMES = ("vulkan_pso_cache.bin", "dx11_pso_cache.bin")

#: 驱动文件候选（相对 System32）：DriverStore 里的 NVIDIA 驱动目录名带变体前缀
#: （如 nvlti.inf_amd64_<hash>），所以按前缀 glob。**取最新那份的 mtime** 当
#: "驱动安装时间" —— DriverStore 里的文件保留安装时间，跨机器可比。
#: ⚠️ 目录前缀**随驱动包名变**（实测见过 nvlti / nv_dispi / nvmi 三种），所以只按 nv* 扫，
#: 再按文件名认驱动 —— 写死某一种前缀会在别的驱动版本上**静默失效**。
_DRIVER_DIR_GLOBS = (
    "DriverStore/FileRepository/nv*",
    "DriverStore/FileRepository/u0*",
    "DriverStore/FileRepository/ati*",
    "DriverStore/FileRepository/iigd*",
)
_DRIVER_FILE_NAMES = (
    "nvoglv64.dll", "nvwgf2umx.dll", "nvapi64.dll",
    "amdxc64.dll", "amdvlk64.dll", "aticfx64.dll",
    "igd10iumd64.dll", "igvk64.dll",
)
#: 后备：System32 下的用户态显卡库（DriverStore 里一个都没命中时用它；同样是驱动更新时被改写）。
_SYSTEM32_DRIVER_FILES = ("nvapi64.dll", "amdxc64.dll", "igvk64.dll")

#: 缓存比驱动早这么多秒才算"旧驱动时代的"。
#: ⚠️ 用 6 小时而不是 60 秒：驱动装完当天玩过一次，缓存 mtime 就会被游戏写成"驱动之后"；
#:    留 6 小时能挡掉文件时间戳抖动，又不至于让"上午装驱动、下午才玩"的缓存漏掉。
_STALE_MARGIN_S = 6 * 3600

Log = Callable[[str], None] | None


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


def _local_low_dirs() -> list[Path]:
    from . import fsutil

    return [path for path in fsutil.endfield_local_low_dirs() if path.is_dir()]


def driver_install_mtime() -> tuple[Path, float] | None:
    """NVIDIA 驱动文件的 (路径, mtime)；读不到返回 None（调用方据此跳过）。"""
    root = Path(os.environ.get("SystemRoot") or r"C:\\Windows") / "System32"
    latest: tuple[Path, float] | None = None
    for pattern in _DRIVER_DIR_GLOBS:
        try:
            dirs = list(root.glob(pattern))
        except OSError:
            continue
        for directory in dirs:
            for name in _DRIVER_FILE_NAMES:
                candidate = directory / name
                try:
                    if not candidate.is_file():
                        continue
                    stamp = candidate.stat().st_mtime
                except OSError:
                    continue
                if latest is None or stamp > latest[1]:
                    latest = (candidate, stamp)
    if latest is None:
        for name in _SYSTEM32_DRIVER_FILES:
            candidate = root / name
            try:
                if not candidate.is_file():
                    continue
                stamp = candidate.stat().st_mtime
            except OSError:
                continue
            if latest is None or stamp > latest[1]:
                latest = (candidate, stamp)
    return latest


def check_and_clean(
    log: Log = None,
    *,
    local_low_dirs: list[Path] | None = None,
    driver_mtime: float | None = None,
    stale_after_s: float | None = None,
) -> dict[str, Any]:
    """发现"旧驱动时代的缓存"就改名，返回一份结构化结果（给日志与诊断用）。

    local_low_dirs / driver_mtime 是给单测注入的；生产调用不传。
    """
    result: dict[str, Any] = {
        "ok": True,
        "driver": "",
        "driver_mtime": 0.0,
        "cleared": [],
        "kept": [],
        "missing": [],
        "errors": [],
        "skipped": "",
        "message": "",
    }

    if driver_mtime is None:
        found = driver_install_mtime()
        if found is None:
            result["skipped"] = "driver_not_found"
            result["message"] = "读不到 NVIDIA 驱动文件，跳过着色器缓存检查"
            return result
        driver_path, driver_mtime = found
        result["driver"] = str(driver_path)
    result["driver_mtime"] = float(driver_mtime)

    dirs = local_low_dirs if local_low_dirs is not None else _local_low_dirs()
    margin = _STALE_MARGIN_S if stale_after_s is None else float(stale_after_s)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for base in dirs:
        for name in CACHE_NAMES:
            path = Path(base) / name
            try:
                if not path.is_file():
                    result["missing"].append(str(path))
                    continue
                cache_mtime = path.stat().st_mtime
            except OSError as exc:
                result["errors"].append(str(path) + ": " + str(exc))
                continue
            if cache_mtime + margin >= driver_mtime:
                result["kept"].append(str(path))
                continue
            stale = path.with_name(name + ".stale-" + stamp)
            try:
                path.rename(stale)
            except OSError as exc:
                result["errors"].append(str(path) + ": " + str(exc))
                continue
            result["cleared"].append(str(stale))
            _log(log, "着色器缓存 " + path.name + " 早于当前显卡驱动 —— 已改名 "
                      + stale.name + "（游戏下次启动会重建）")

    if result["cleared"]:
        result["message"] = ("着色器缓存与当前显卡驱动不匹配，已自动改名为 .stale-*（可回滚）："
                             + "、".join(Path(item).name for item in result["cleared"]))
        _log(log, result["message"])
    elif result["errors"]:
        result["ok"] = False
        result["message"] = "清理着色器缓存失败: " + "; ".join(result["errors"])
    else:
        result["message"] = "着色器缓存与当前显卡驱动一致（或本来就没有缓存）"
    return result
