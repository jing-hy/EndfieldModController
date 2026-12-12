# SPDX-License-Identifier: AGPL-3.0-only
"""**基线修复**：把"与基线不一致的随包组件"重新展开（原文件先备份一份）。

用户 2026-10-02 的现场：配套里有文件偏离了随包基线 ⇒ 游戏每次启动后几十秒崩在
nvgpucomp64，而自检**只提示、不修**，他最后只能自己把整个 runtime\\ 删掉重下才好。
⇒ 我们自己发出去的组件坏掉，必须**自动修**（准则：「能自动处理的故障，不要用提示来交付」）。

**在线组件（dlss5-feed.addon64）不在这里修** —— 它本来就允许被更新成上游最新版。
**备份**：<文件名>.bak-before-baseline-restore（只留第一份 —— 那才是用户当时在用的）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...assets import constants as _kd
from ...messages import msg

from . import dlssnr as _dlssnr
from . import install as _install
from . import ports as _ports
from . import sources as _sources


def repair_mismatched(
    ports: _ports.Ports,
    config: Any,
    mismatches: list[dict[str, Any]],
    *,
    log: _ports.Logger = None,
) -> dict[str, Any]:
    """把"与基线不一致的**随包**组件"重新展开（原文件先备份一份）。"""
    targets = sorted({str(item.get("name")) for item in mismatches
                      if str(item.get("group") or "") != "online"})
    if not targets:
        return {"ok": True, "repaired": [], "failed": [],
                "message": msg("assets.repair_no_targets")}
    entries = {
        name: (group, root, entry)
        for group, root, name, entry in _sources.manifest_entries(ports, config)
    }
    target_root = Path(config.dlss5_path)
    repaired: list[str] = []
    failed: list[str] = []
    # DLSS5 运行库要**按本机架构重新选一份**，而不是"把源文件展开成同名文件" ——
    # 它的正确形态取决于这台机器是哪一代卡（见 dlssnr.select_dlssnr_variant）。
    dlssnr_targets = [name for name in targets if _dlssnr.variant_from_name(name)]
    targets = [name for name in targets if not _dlssnr.variant_from_name(name)]
    if dlssnr_targets:
        try:
            outcome = _install.ensure_dlssnr(ports, config, log=log, force=True, rescan=True)
        except Exception as exc:  # noqa: BLE001
            failed.append(f"{_kd.DLSSNR_TARGET}（按显卡架构重选失败：{exc}）")
        else:
            if outcome.ok:
                repaired.append(f"{_kd.DLSSNR_TARGET}（已按本机架构重选：{outcome.message}）")
            else:
                failed.append(f"{_kd.DLSSNR_TARGET}（{outcome.message}）")
    for name in targets:
        dest = target_root / name
        found = entries.get(name)
        if found is None:
            failed.append(f"{name}（随包资产里没有这一项，只能手动处理）")
            continue
        group, root, entry = found
        if ports.files.is_file(dest):
            backup = dest.with_name(dest.name + ".bak-before-baseline-restore")
            try:
                if not ports.files.exists(backup):
                    ports.files.copy2(dest, backup)
            except OSError as exc:
                failed.append(f"{name}（备份失败：{exc}，为安全起见没有覆盖它）")
                continue
        try:
            result = ports.packing.ensure_file(config, name, entry, root, group=group,
                                              force=True, log=log)
        except Exception as exc:  # noqa: BLE001
            failed.append(f"{name}（重新展开失败：{exc}）")
            continue
        status = str(getattr(result, "status", "") or "")
        if status in ("present", "extracted"):
            repaired.append(name)
            _ports.emit(log, f"随包组件已按基线重新展开: {name}")
        else:
            failed.append(f"{name}（{getattr(result, 'message', '') or status or '未知'}）")
    parts: list[str] = []
    if repaired:
        parts.append("已按随包基线重新展开 " + "、".join(repaired))
    if failed:
        parts.append("以下项需要手动处理：" + "；".join(failed))
    return {
        "ok": not failed,
        "repaired": repaired,
        "failed": failed,
        "message": "；".join(parts) or msg("assets.repair_nothing_to_do"),
    }