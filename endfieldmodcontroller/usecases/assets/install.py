# SPDX-License-Identifier: AGPL-3.0-only
"""**NR 落位**：把本机该用的那一份 DLSS5 运行库落到 `runtime\\dlss5\\nvngx_dlssnr.dll`。

这是"按显卡架构自动切换"的**唯一落点** —— 一键启动、启动自检、完整性修复都只调它，
所以换卡、被整合包替换、双卡换主卡都能自愈。选型判据在 `dlssnr.py`，这里只按结论动手。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...assets import constants as _kd
from ...assets.models import AssetResult

from . import dlssnr as _dlssnr
from . import ports as _ports


def ensure_dlssnr(
    ports: _ports.Ports,
    config: Any,
    *,
    log: _ports.Logger = None,
    progress: Any = None,
    force: bool = False,
    rescan: bool = False,
) -> AssetResult:
    """把**本机该用的那一份**运行库落到 `runtime\\dlss5\\nvngx_dlssnr.dll`。"""
    group = "nvngx"
    choice = _dlssnr.select_dlssnr_variant(ports, config, rescan=rescan)
    target = Path(config.dlss5_path) / _kd.DLSSNR_TARGET
    if not choice.ok:
        status = "missing_source" if choice.sm is None else "missing_source"
        return AssetResult(_kd.DLSSNR_TARGET, status, choice.reason, 0, "", str(target), group)
    if choice.source_kind == "installed" and not force:
        return AssetResult(
            _kd.DLSSNR_TARGET, "present",
            f"已就位（变体 {choice.effective}；{choice.reason}）",
            ports.files.size(target) if ports.files.is_file(target) else 0, "", str(target), group,
        )
    available = _dlssnr.dlssnr_sources(ports, config)
    found = available.get(choice.effective)
    if found is None:
        return AssetResult(_kd.DLSSNR_TARGET, "missing_source",
                           f"变体 {choice.effective} 的源文件已经不在了", 0, "", str(target), group)
    name, plain, entry = found
    if entry is not None:
        root = ports.roots.group_root(config, "nvngx")
        if root is None:
            return AssetResult(_kd.DLSSNR_TARGET, "missing_source",
                               "找不到 assets\\nvngx 目录", 0, "", str(target), group)
        result = ports.packing.ensure_file(
            config, name, entry, root, group=group, progress=progress, log=log,
            force=True, install_as=_kd.DLSSNR_TARGET,
        )
        # ⚠️ `ensure_file` 报的是**源文件名**（如 `nvngx_dlssnr.sf.dll`），但这一项对
        # 调用方与用户来说都叫目标文件 `nvngx_dlssnr.dll` —— 统一过来，否则按名字筛的
        # 地方（`ensure_all` 的结果、依赖页的 key、自检）会筛不到它。
        result.name = _kd.DLSSNR_TARGET
    else:
        result = ports.packing.copy_plain_dll(config, plain, target, log=log)
    if result.ok:
        try:
            archs = ports.probes.dll_architectures(target) if ports.files.is_file(target) else set()
        except Exception:  # noqa: BLE001 - 记不下架构不影响本次切换
            archs = set()
        _dlssnr.write_marker(
            ports, config, variant=choice.effective, sm=choice.sm, path=target, archs=archs,
        )
        result.message = f"{result.message}｜变体 {choice.effective}（{choice.reason}）"
    return result
