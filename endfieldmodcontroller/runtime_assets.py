# SPDX-License-Identifier: AGPL-3.0-only
"""随仓库分发的二进制资产（DLSS 运行库 + 无上游的 DLSS5 组件）——首次启动自动展开。

两类资产都放在 `assets/` 下、**压缩 + 按需分卷**，由本模块在启动自检时自动
解压回 `dlss5_dir`，让用户拿到仓库/便携包就能开箱即用：

* `assets/nvngx/` —— `nvngx_dlss.dll` / `nvngx_dlssnr.dll`。后者压缩后 103 MB，
  超过 GitHub 单文件 100 MiB 上限，所以切成 `.part1` / `.part2`；
  NVIDIA 官方 SDK 也**没有** `nvngx_dlssnr.dll` 的直链，只能随包。
* `assets/dlss5/` —— DLSS5 底座里**查不到公开上游**的三个 addon
  （Endfield Enhancer 第一人称、ReShade 面板汉化、RenoDX-DLSS5 汉化版）。

有公开上游的组件（ReShade 底座、DLSS5-Feeder、iMMERSE shader、XXMI/EFMI）
不在这里，走 `dlss5_fetcher` 的在线自动安装。

设计要点（都对应用户踩过的坑）：

* **流式**：按分卷顺序喂 `LZMADecompressor`，全程不把 165 MB 读进内存；
* **先校验后落盘**：解压到同目录的 `.mc-tmp`，比对大小与 sha256 通过后
  `os.replace` 原子改名——中途断电/磁盘满不会留下半截的 DLL；
* **幂等**：目标文件大小与清单一致就直接跳过，不重复解压（每次重解 5~15 秒
  会让"一键启动"变慢）；
* **有进度**：解压是慢操作，必须给 UI/日志可见的进度，不能黑着。

资产由 `scripts/pack_nvngx_assets.py` 生成，清单见各目录下的 `manifest.json`。

分层（2026-12 v2 重构 · 卡 #30）：
* 顺序与判断 —— `usecases/assets/`（`expand` 批量展开、`install` 运行库落位、
  `bundle` 资产包获取、`importing` 导入、`repair` 基线修复、`retire` 退役组件；
  规则在 `sources` / `dlssnr` / `baseline` / `state`）；
* 「怎么动手」—— `assets/`（候选根与清单、分卷解压与原子落位、fatbin 探测、
  zip 安全解包与校验、节流戳）；
* 端口与组合根 —— `usecases/assets/ports.py` + `adapters/assets_ports.py`，本文件注入。

为什么这里还是按旧名 re-export：这是 12 个生产模块与 14 个测试文件按名字取用的
**旧入口**，名字漂移会变成运行时 AttributeError。真正的实现在两个子包里。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Iterator

from .adapters.assets_ports import _ENSURE_ALL_LOCK
from .adapters.assets_ports import build_ports as _build_ports
from .assets import archives as _archives
from .assets import digest as _digest
from .assets import packing as _packing
from .assets import probes as _probes
from .assets import roots as _roots
from .assets.constants import (  # noqa: F401
    ADDON_DISABLED_DIR,
    ASSET_GROUPS,
    BUNDLE_PATTERN,
    BUNDLE_STALE_SECONDS,
    CHUNK,
    DLSSNR_MARKER,
    DLSSNR_ORDER,
    DLSSNR_TARGET,
    FEED_BASELINE_SHA256,
    FEED_BASELINE_SIZE,
    FEED_KNOWN_GOOD_SIZES,
    FEED_NAME,
    INVENTORY_HASH_LIMIT,
    MANIFEST_NAME,
    MAX_HASH_BYTES,
    NEW_NR_ENTRY,
    RETIRED_DIR,
    RETIRED_NR_ADDONS,
    RETIRED_NR_GLOB,
    TMP_SUFFIX,
)
from .assets.models import AssetResult, DlssnrChoice, Progress  # noqa: F401
from .usecases.assets import baseline as _baseline
from .usecases.assets import bundle as _bundle
from .usecases.assets import dlssnr as _dlssnr
from .usecases.assets import expand as _expand
from .usecases.assets import importing as _importing
from .usecases.assets import install as _install
from .usecases.assets import repair as _repair
from .usecases.assets import retire as _retire
from .usecases.assets import sources as _sources
from .usecases.assets import state as _state

# 接口层原语（名字沿用拆包前，测试与调用方按旧名取用；由端口转发的见下面各 wrapper）
sha256_file = _digest.sha256_file
dll_architectures = _probes.dll_architectures
variant_from_name = _dlssnr.variant_from_name
variant_for_architectures = _dlssnr.variant_for_architectures
dlssnr_marker_path = _dlssnr.marker_path
_marker_archs = _dlssnr.marker_archs
_baseline_hint = _baseline.baseline_hint
_is_dlssnr_item = _sources.is_dlssnr_entry
_tmp_path = _packing.staging_path
_decompress_parts = _packing.decompress_parts
_install_plain_dll = _packing.copy_plain_dll
_target_lock = _packing.target_lock
_extract_bundle = _archives.extract_bundle
inspect_assets_zip = _archives.inspect_assets_zip
load_manifest = _roots.load_manifest


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


# ── 来源（候选根 / 清单合并 / Lite / 退役条目）—— 组合根在这里注入端口


def asset_roots(config: Any, group: str) -> list[Path]:
    """某组资产的**全部**候选根（按优先级，只留真正带 manifest.json 的）。

    ⚠️ 为什么要"全部"而不是"第一个"（2026-10-06 定案）：清单原先只取**第一个**命中的根，
    而**数据根排在 exe 内嵌之前** ⇒ 用户那句旧的 `<数据根>/assets/` 会一直命中，
    内嵌的新清单**永远轮不到** ⇒ "只换 exe"的升级拿不到任何新增/替换的随包资产。
    实测：某个 addon 的条目不在旧清单里 ⇒ 开着一键启动也永远展不出来。
    ⇒ 现在把全部候选交出去，由 `manifest_entries()` **按条目合并**（数据根优先、缺的从内嵌补）。
    """
    return _build_ports().roots.asset_roots(config, group)


def group_root(config: Any, group: str) -> Path | None:
    """某组资产目录（**优先级最高**的那个候选）—— 落盘/解压目标仍用它。"""
    return _build_ports().roots.group_root(config, group)


def iter_assets(config: Any) -> Iterator[tuple[str, Path, str, dict[str, Any]]]:
    """依次产出 (组名, **该条目所在的**资产目录, 文件名, 清单条目)。

    ★★ **按条目合并多个候选根**（2026-10-06 定案）：合并口径是"优先级高的根先出、
    同名条目取先出现的那个"；⚠️ 每个条目都带上**它自己所在的 root** —— 解压/校验要按
    那个目录去找 `.xz` 分卷，不能拿"第一个命中的根"去凑。判据在 `usecases/assets/sources.py`。
    """
    return _sources.iter_assets(_build_ports(), config)


def manifest_entries(config: Any) -> list[tuple[str, Path, str, dict[str, Any]]]:
    return _sources.manifest_entries(_build_ports(), config)


def missing_asset_groups(config: Any) -> list[str]:
    """哪些资产组**一个可用来源都没有**（数据根 / exe 所在目录 / exe 内嵌 / 仓库，全都没命中）。

    **为什么要这个判据**（2026-10-12，来自一份真实诊断包 `diagnostics-20261012-001019`）：
    只下了单文件 exe 的机器上，`assets\\dlss5\\`（三个 addon + manifest）是**打进 exe 的**，
    而 `assets\\nvngx\\`（约 125 MB 分卷）与 `assets\\dlss5\\shaders|textures` **只在
    `assets-bundle.zip` 里**。于是 `manifest_entries()` 非空 ⇒ 原来那句
    「`if not found` 才去拉资产包」**永远不触发**，缺的那部分谁也补不上。
    ⇒ 判据必须是"**每一组都得有来源**"，缺哪一组就说明资产不完整，要拉一次 `assets-bundle.zip`。
    """
    return _sources.missing_asset_groups(_build_ports(), config)


# ── DLSS5 神经渲染运行库：选型（判断）与落位（动手）


def read_dlssnr_marker(config: Any) -> dict[str, Any]:
    """上次把哪一份落成了目标文件（用来**免去每次启动重扫 165 MB**）。"""
    return _dlssnr.read_marker(_build_ports(), config)


def write_dlssnr_marker(
    config: Any, *, variant: str, sm: int | None, path: Path,
    archs: set[int] | None = None,
) -> None:
    """记下"这份文件是哪一变体、含哪些架构、多大" —— 让下次启动**不必再扫 165 MB**。"""
    return _dlssnr.write_marker(_build_ports(), config, variant=variant, sm=sm,
                                path=path, archs=archs)


def _installed_matches(config: Any, sm: int | None, *, rescan: bool = False) -> bool:
    """目标文件是否已经是"含本机架构"的那一份（判据在 `usecases/assets/dlssnr.py`）。"""
    return _dlssnr.installed_matches(_build_ports(), config, sm, rescan=rescan)


def _sm_text(sm: int | None) -> str:
    return _dlssnr.sm_text(_build_ports(), sm)


def _dlssnr_sources(config: Any) -> dict[str, tuple[str, Path | None, dict[str, Any] | None]]:
    """{变体: (源文件名, 裸文件路径, manifest 条目)}（随包优先，其次下载来的裸 dll）。"""
    return _dlssnr.dlssnr_sources(_build_ports(), config)


def select_dlssnr_variant(config: Any, *, rescan: bool = False) -> DlssnrChoice:
    """决定本机用哪一份运行库，并说明依据（"按 GPU 自动切换"的唯一判据）。

    顺序：① 目标文件已就位且确认含本机架构 → 直接用它（幂等，一键启动走这条最快）；
    ② 否则按 `DLSSNR_ORDER` 挑**在位且含本机架构**的候选（随包优先，其次下载来的裸 dll）；
    ③ 都没有 → `effective` 留空，`reason` 说清缺的是哪一份、该怎么办。
    """
    return _dlssnr.select_dlssnr_variant(_build_ports(), config, rescan=rescan)


def ensure_dlssnr(
    config: Any,
    *,
    log: Callable[[str], None] | None = None,
    progress: Progress = None,
    force: bool = False,
    rescan: bool = False,
) -> AssetResult:
    """把**本机该用的那一份**运行库落到 `runtime\\dlss5\\nvngx_dlssnr.dll`。

    这是"按显卡架构自动切换"的**唯一落点** —— 一键启动、启动自检、完整性修复都只调它，
    所以换卡、被整合包替换、双卡换主卡都能自愈。
    """
    return _install.ensure_dlssnr(_build_ports(), config, log=log, progress=progress,
                                  force=force, rescan=rescan)


# ── 展开 / 资产包 / 导入 / 修复 / 退役


def ensure_file(
    config: Any,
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
    return _packing.ensure_file(config, name, entry, root, group=group, progress=progress,
                                log=log, force=force, verify=verify, install_as=install_as)


def retire_stale_nr_addons(config: Any, *,
                           log: Callable[[str], None] | None = None) -> list[str]:
    """把**已退役**的旧 NR 引擎从 `dlss5` 根目录搬进 `_retired_addons\\`（只搬不删，可还原）。"""
    return _retire.retire_stale_nr_addons(_build_ports(), config, log=log)


def ensure_all(
    config: Any,
    *,
    progress: Progress = None,
    log: Callable[[str], None] | None = None,
    force: bool = False,
    verify: bool = False,
    allow_fetch: bool = True,
) -> list[AssetResult]:
    """展开所有随包资产里缺失的文件（**同一进程内串行**）。已就位的直接跳过。

    本地没有 `assets\\`（典型情况：用户只下了单文件 exe，没下资产包）时，
    会尝试从本仓库 Release 拉一次 `assets-bundle.zip` 再展开。顺序与判断在
    `usecases/assets/expand.py`（那是**唯一一份**编排）。
    """
    return _expand.ensure_all(_build_ports(), config, progress=progress, log=log,
                              force=force, verify=verify, allow_fetch=allow_fetch)


def _ensure_all_locked(
    config: Any,
    *,
    progress: Progress = None,
    log: Callable[[str], None] | None = None,
    force: bool = False,
    verify: bool = False,
    allow_fetch: bool = True,
) -> list[AssetResult]:
    """`ensure_all` 的实现体（兼容名）—— **调用方必须已持有那把锁**。"""
    return _expand._ensure_all_locked(_build_ports(), config, progress=progress, log=log,
                                      force=force, verify=verify,
                                      allow_fetch=allow_fetch)


def fetch_bundle(
    config: Any,
    *,
    log: Callable[[str], None] | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """从本仓库 Release 下载 `assets-bundle.zip` 并解到工作区（得到 `assets\\`）。"""
    return _bundle.fetch_bundle(_build_ports(), config, log=log, force=force)


def import_bundle(
    config: Any,
    archive: Path,
    *,
    log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """**导入"依赖的随包 zip"**（依赖页那个「导入随包 zip…」按钮）。判据见 `usecases/assets/importing.py`。"""
    return _importing.import_bundle(_build_ports(), config, archive, log=log)


# ── 基线 / 库存 / 状态


def baseline_mismatches(config: Any, *, check_hash: bool = False) -> list[dict[str, Any]]:
    """随包组件与「实测可用基线」的差异列表（供启动自检告警）。判据见 `usecases/assets/baseline.py`。"""
    return _baseline.baseline_mismatches(_build_ports(), config, check_hash=check_hash)


def baseline_summary(config: Any, *, check_hash: bool = False) -> dict[str, Any]:
    """给自检 / 界面用的一行式摘要。"""
    return _baseline.baseline_summary(_build_ports(), config, check_hash=check_hash)


def repair_mismatched(
    config: Any,
    mismatches: list[dict[str, Any]],
    *,
    log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """把"与基线不一致的**随包**组件"重新展开（原文件先备份一份）。"""
    return _repair.repair_mismatched(_build_ports(), config, mismatches, log=log)


def runtime_inventory(config: Any, *, with_hash: bool = True) -> list[dict[str, Any]]:
    """**运行时组件清单**：文件名 / 字节 / sha256 / 与随包基线是否一致。"""
    return _baseline.runtime_inventory(_build_ports(), config, with_hash=with_hash)


def inventory_text(config: Any, *, with_hash: bool = True) -> str:
    """把运行时清单渲染成一段可直接塞进崩溃包 / 诊断包的文本。"""
    return _baseline.inventory_text(_build_ports(), config, with_hash=with_hash)


def asset_report(config: Any) -> dict[str, dict[str, Any]]:
    """给依赖页用的状态：内置包是否可用、本地是否已展开、本机在用哪个运行库变体。"""
    return _state.asset_report(_build_ports(), config)


def stage_report(config: Any) -> dict[str, Any]:
    """资产整体可用性（供"完整性检查"用）。"""
    return _state.stage_report(_build_ports(), config)


__all__ = [
    "ADDON_DISABLED_DIR", "ASSET_GROUPS", "AssetResult", "BUNDLE_PATTERN",
    "BUNDLE_STALE_SECONDS", "CHUNK", "DLSSNR_MARKER", "DLSSNR_ORDER", "DLSSNR_TARGET",
    "DlssnrChoice", "FEED_BASELINE_SHA256", "FEED_BASELINE_SIZE", "FEED_KNOWN_GOOD_SIZES",
    "FEED_NAME", "INVENTORY_HASH_LIMIT", "MANIFEST_NAME", "MAX_HASH_BYTES", "NEW_NR_ENTRY",
    "Progress", "RETIRED_DIR", "RETIRED_NR_ADDONS", "RETIRED_NR_GLOB", "TMP_SUFFIX",
    "asset_report", "asset_roots", "baseline_mismatches", "baseline_summary",
    "dll_architectures", "dlssnr_marker_path", "ensure_all", "ensure_dlssnr", "ensure_file",
    "fetch_bundle", "group_root", "import_bundle", "inspect_assets_zip", "inventory_text",
    "iter_assets", "load_manifest", "manifest_entries", "missing_asset_groups",
    "read_dlssnr_marker", "repair_mismatched", "retire_stale_nr_addons", "runtime_inventory",
    "select_dlssnr_variant", "sha256_file", "stage_report", "variant_for_architectures",
    "variant_from_name", "write_dlssnr_marker",
]