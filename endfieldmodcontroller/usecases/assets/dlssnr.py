# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 神经渲染运行库的**选型规则**（本机该用哪一份、凭什么这么判）。

判据只有一处：`deviceinfo.best_rtx_sm()`（卡名 → sm）+ 本文件的 `select_dlssnr_variant()`
（sm → 用哪一份文件）。落位动作在 `install.py`，**不要**在这里写文件。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ...assets import constants as _kd
from ...assets.models import DlssnrChoice

from . import ports as _ports
from . import sources as _sources


def variant_from_name(name: str) -> str:
    """`nvngx_dlssnr.sf.dll` → `sf`；`nvngx_dlssnr.dll.xz.part1` → `official`。

    命名约定（`scripts/pack_nvngx_assets.py` 与依赖页下载都照它）：
    `nvngx_dlssnr.dll`（official，不带后缀）/ `nvngx_dlssnr.<变体>.dll`。
    """
    stem = str(name).lower()
    stem = re.sub(r"\.part\d+$", "", stem)
    if stem.endswith(".xz"):
        stem = stem[:-3]
    if not stem.endswith(".dll"):
        return ""
    stem = stem[: -len(".dll")]
    if stem == "nvngx_dlssnr":
        return "official"
    if stem.startswith("nvngx_dlssnr."):
        return stem.split(".", 1)[1]
    return ""


def variant_for_architectures(archs: set[int]) -> str:
    """按**内含架构**判定一份运行库属于哪个变体（"导入本地 zip"用它认文件）。

    三份变体的内核是包含关系，所以从"最宽"往下判：
      含 sm_75/sm_86 ⇒ `sf`（社区 FP16 路径版，覆盖 20/30/40）
      只多出 sm_89    ⇒ `rtx40`（针对 Ada 重定向的那版）
      只有 sm_120     ⇒ `official`（NVIDIA 官方 Blackwell 版）
    """
    if not archs:
        return ""
    if 75 in archs or 86 in archs:
        return "sf"
    if 89 in archs:
        return "rtx40"
    if 120 in archs:
        return "official"
    return ""


def marker_path(config: Any) -> Path:
    return Path(config.dlss5_path) / _kd.DLSSNR_MARKER


def read_marker(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    """上次把哪一份落成了目标文件（用来**免去每次启动重扫 165 MB**）。"""
    data = ports.files.read_json(marker_path(config))
    return data if isinstance(data, dict) else {}


def write_marker(
    ports: _ports.Ports, config: Any, *, variant: str, sm: int | None, path: Path,
    archs: set[int] | None = None,
) -> None:
    """记下"这份文件是哪一变体、含哪些架构、多大" —— 让下次启动**不必再扫 165 MB**。

    `archs` 是**文件实际内含**的架构集合（不是本机 sm）：同一份 `sf` 同时服务 20/30/40 系，
    换卡后靠它就能判定"还是这一份、不用换"，省掉一次扫描。
    """
    try:
        ports.files.write_json(marker_path(config), {
            "variant": variant,
            "sm": sm,
            "arch": sorted(int(item) for item in (archs or set())),
            "file": Path(path).name,
            "size": ports.files.size(path) if ports.files.is_file(path) else 0,
            "at": ports.clock.now(),
        })
    except (OSError, ValueError):
        pass


def marker_archs(marker: dict[str, Any]) -> set[int]:
    return {int(item) for item in (marker.get("arch") or []) if str(item).isdigit()}


def dlssnr_sources(ports: _ports.Ports, config: Any) -> dict[str, tuple[str, Path | None, dict[str, Any] | None]]:
    """{变体: (源文件名, 裸文件路径, manifest 条目)}。

    * **随包候选**：manifest 里"装成 `nvngx_dlssnr.dll`"的条目（压缩分卷，需解压）；
    * **下载候选**：直接躺在 `assets\\nvngx\\` 的**裸 dll**（如 `nvngx_dlssnr.rtx40.dll`）
      —— 依赖页下载或"导入本地 zip"放进去的，复制即可、不必解压。
    随包的优先级更高（离线可用）。
    """
    out: dict[str, tuple[str, Path | None, dict[str, Any] | None]] = {}
    root = ports.roots.group_root(config, "nvngx")
    for _group, _root, name, entry in _sources.manifest_entries(ports, config):
        if str(entry.get("install_as") or name) != _kd.DLSSNR_TARGET:
            continue
        variant = str(entry.get("variant") or variant_from_name(name))
        if variant:
            out[variant] = (name, None, entry)
    if root is not None:
        for path in ports.files.glob(root, "nvngx_dlssnr*.dll"):
            variant = variant_from_name(Path(path).name)
            if variant and variant not in out:
                out[variant] = (Path(path).name, Path(path), None)
    return out


def installed_matches(ports: _ports.Ports, config: Any, sm: int | None, *, rescan: bool = False) -> bool:
    """目标文件是否已经是"含本机架构"的那一份。

    快路径看 marker（不碰那 165 MB）；marker 丢了/对不上时**扫一次 fatbin**
    （实测 0.1 秒）—— 比"重新解压 165 MB（5~15 秒）"划算得多，而且升级、清缓存、
    被整合包替换过之后都能自愈。`rescan=True` = 无条件真扫（自检用）。
    """
    target = Path(config.dlss5_path) / _kd.DLSSNR_TARGET
    if not ports.files.is_file(target) or sm is None:
        return False
    if not rescan:
        marker = read_marker(ports, config)
        if marker and int(marker.get("size") or 0) == ports.files.size(target):
            # ⚠️⚠️ **只能看 `arch`，绝不能看 `marker["sm"]`**（2026-10-06 定案，两个 40 系对照包）：
            #   marker 里两个字段的语义**完全不同** ——
            #     `sm`   = **这台机器**的代次（`89`）；
            #     `arch` = **这份 dll 真正带的架构**（`official` 那份是 `[120]`）。
            #   旧写法 `int(marker["sm"]) == sm or sm in archs` 里，前半段**恒真**
            #   ⇒ 任何"已就位"的 dll 都被判成"含本机架构" ⇒ **永不换变体** ⇒
            #   40 系机器上会一直跑着只有 sm_120 内核的 `official` ⇒ **feature 建不出来、
            #   DLSS5 打不开**（对照包铁证：能开的 marker 是 `rtx40 / arch=[89,120]`，
            #   开不了的是 `official / arch=[120]`，两者 `sm` 都是 89）。
            if sm in marker_archs(marker):
                return True
    return sm in ports.probes.dll_architectures(target)


def sm_text(ports: _ports.Ports, sm: int | None) -> str:
    return ports.device.sm_label(sm) if sm else "未识别的显卡"


def select_dlssnr_variant(ports: _ports.Ports, config: Any, *, rescan: bool = False) -> DlssnrChoice:
    """决定本机用哪一份运行库，并说明依据（"按 GPU 自动切换"的唯一判据）。

    顺序：
      ① 目标文件已就位、且确认含本机架构 → 直接用它（幂等，一键启动走这条最快）；
      ② 否则按 `DLSSNR_ORDER` 挑**在位且含本机架构**的候选（随包优先，其次下载来的裸 dll）；
      ③ 都没有 → `effective` 留空，`reason` 说清缺的是哪一份、该怎么办。
    """
    target = str(Path(config.dlss5_path) / _kd.DLSSNR_TARGET)
    # 判据唯一入口：`best_rtx_sm()` 从 adapters 现算。**不要**读 `collect()` 的派生字段
    # （`dlss5_sm`）—— 那样打桩或精简的调用方会得到"不支持"的错误结论。
    sm = ports.device.best_sm()
    preferred = ports.device.runtime_variant(sm)
    if sm is None:
        return DlssnrChoice(
            sm=None, variant=preferred, effective="", target=target,
            reason="这台机器没有可用的 NVIDIA RTX 显卡（需要 tensor core，RTX 20 系及以上）",
        )
    available = dlssnr_sources(ports, config)
    if installed_matches(ports, config, sm, rescan=rescan):
        marker = read_marker(ports, config)
        variant = str(marker.get("variant") or preferred)
        return DlssnrChoice(
            sm=sm, variant=preferred, effective=variant,
            source_name=_kd.DLSSNR_TARGET, source_kind="installed", target=target,
            reason=f"{sm_text(ports, sm)} ⇒ 当前已就位的就是含本机架构的那一份（{variant}）",
            candidates=tuple(available),
        )
    # 候选要真扫 fatbin 才能说"含本机架构"（一个 165 MB 文件约 1 秒级，只在这条慢路径上付）
    usable: list[str] = []
    for variant in _kd.DLSSNR_ORDER.get(sm, ()):
        found = available.get(variant)
        if found is None:
            continue
        name, plain, entry = found
        probe = plain
        if probe is None and entry is not None:
            root = ports.roots.group_root(config, "nvngx")
            if root is not None:
                parts = [Path(root) / str(item) for item in (entry.get("parts") or [])]
                if parts and all(ports.files.is_file(item) for item in parts):
                    # 压缩包不能直接扫 —— 只在"已解压到目标之外"时才扫得动，
                    # 所以随包候选的架构由 manifest 的 `arch` 字段声明（打包时写入实测值）。
                    declared = {int(item) for item in (entry.get("arch") or []) if str(item).isdigit()}
                    if declared:
                        if sm in declared:
                            usable.append(variant)
                        continue
                    usable.append(variant)
                    continue
            continue
        if probe is not None and ports.files.is_file(probe):
            archs = ports.probes.dll_architectures(probe)
            if not archs or sm in archs:
                usable.append(variant)
    if not usable:
        return DlssnrChoice(
            sm=sm, variant=preferred, effective="", target=target,
            reason=(f"{sm_text(ports, sm)} 需要变体 `{preferred}`，但**随包/本地都没有含该架构的运行库**"
                    f"（已找到的候选：{'、'.join(available) or '无'}）—— "
                    f"可在依赖页点「一键安装/更新全部组件」，或用「导入本地 zip」导入资产包"),
            candidates=tuple(available),
        )
    chosen = usable[0]
    name, plain, _entry = available[chosen]
    return DlssnrChoice(
        sm=sm, variant=preferred, effective=chosen,
        source_name=name, source_kind="plain" if plain is not None else "packed",
        target=target,
        reason=(f"{sm_text(ports, sm)} ⇒ 用变体 `{chosen}`"
                + (f"（首选 `{preferred}` 不在位，已按候选顺序回落）" if chosen != preferred else "")),
        candidates=tuple(usable),
    )
