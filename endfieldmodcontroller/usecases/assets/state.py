# SPDX-License-Identifier: AGPL-3.0-only
"""资产**状态判据**：依赖页每一项该显示"已就位 / 待展开 / 已停用 / 备用候选 / 内置资产缺失"。

依赖页、自检、一键更新读的是同一份判据 —— 这里改口径，几处一起变，这是有意的。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...assets import constants as _kd

from . import dlssnr as _dlssnr
from . import expand as _expand
from . import ports as _ports
from . import sources as _sources


def asset_report(ports: _ports.Ports, config: Any) -> dict[str, dict[str, Any]]:
    """给依赖页用的状态：内置包是否可用、本地是否已展开、本机在用哪个运行库变体。"""
    # Lite 不含 ReShade：这些资产全是 ReShade / DLSS5 侧的，依赖页不该列它们。
    if ports.environment.is_lite():
        return {}
    report: dict[str, dict[str, Any]] = {}
    try:
        effective = _dlssnr.select_dlssnr_variant(ports, config).effective
    except Exception:  # noqa: BLE001
        effective = ""
    entries = list(_sources.manifest_entries(ports, config))
    for group, root, name, entry in entries:
        install_as = str(entry.get("install_as") or name)
        variant = _dlssnr.variant_from_name(name) if install_as == _kd.DLSSNR_TARGET else ""
        target = Path(config.dlss5_path) / install_as
        parts = list(entry.get("parts") or [])
        parts_ok = all(ports.files.is_file(Path(root) / part) for part in parts)
        expected_size = int(entry.get("size") or 0)
        size_ok = ports.files.is_file(target) and (
            not expected_size or ports.files.size(target) == expected_size)
        # 运行库有多份变体，而 dlss5_dir 里**只有本机在用的那一份**：只有它该判"已就位"，
        # 其余是备用候选（它们在 assets 里躺着，需要时才展开）。
        in_use = (not variant) or variant == effective
        present = bool(size_ok and in_use)
        # ⚠️⚠️ **"已被开关停用" ≠ "还没展开"**（2026-10-07 反馈：依赖页上
        #    `renodx-mfgunlock.addon64` 每次进游戏后都又变回"待展开"）。
        #    机制是个死循环：一键启动的 `ensure_all` 按清单把它展开到根目录，
        #    紧接着 `set_component_addons("mfg", False)`（多帧生成已定案禁用）又把它
        #    搬进 `_disabled\\` —— 而这里的判据**只看根目录**，于是每轮都报"待展开"、
        #    每轮都白展开一次、日志也跟着吵。自检那边（`initialize._check_mfg_unlock`）
        #    **同时看 `parked`**，两处判据必须一致。
        parked_path = Path(config.dlss5_path) / _kd.ADDON_DISABLED_DIR / install_as
        parked_ok = (ports.files.is_file(parked_path)
                     and (not expected_size
                          or ports.files.size(parked_path) == expected_size))
        packed_bytes = int(entry.get("packed_bytes") or 0)
        if variant and not in_use:
            status = "备用候选"
        elif present:
            status = "已就位"
        elif parked_ok:
            # 被开关收进 `_disabled\\` —— 这是**正常状态**（用户/程序主动停用），
            # 不是"没装好"，所以 `needed` 也随之置假，不再每轮白展开一次。
            status = "已停用"
        elif parts_ok:
            status = "待展开"
        else:
            status = "内置资产缺失"
        report[f"{group}:{name}"] = {
            "display": (f"{_kd.ASSET_GROUPS.get(group, group)} · {name}"
                        + (f"（变体 {variant}{'，本机在用' if in_use else ''}）" if variant else "")),
            "source": f"仓库内置 assets/{group}",
            "install_dir": str(config.dlss5_path),
            "present": bool(present),
            "required": bool(in_use),
            # 被停用（`_disabled\\` 里有）也算"处理过了"，不该再报 needed —— 否则
            # 依赖页会一直催着展开，而展开后立刻又被开关搬走（见上面 parked_ok 的说明）。
            "needed": bool(in_use and not present and not parked_ok),
            "status": status,
            "parked": bool(parked_ok),
            "enabled": True,
            "version": f"{expected_size / 1048576:.1f} MB",
            "packed": f"{packed_bytes / 1048576:.2f} MB / {len(parts)} 卷" if packed_bytes else "",
            "asset_dir": str(root),
            "variant": variant,
            "in_use": bool(in_use),
            "arch": [int(item) for item in (entry.get("arch") or []) if str(item).isdigit()],
        }
    # 资产包整体一条：用 missing_asset_groups() 核对缺哪些组（避免单文件 exe 自带 dlss5 掩盖缺失 nvngx）。
    groups = sorted({group for group, _root, _name, _entry in entries})
    missing_groups = _expand.missing_asset_groups(ports, config) if hasattr(_expand, "missing_asset_groups") else []
    bundle_ok = bool(groups) and not missing_groups
    report["bundle"] = {
        # ⚠️ 名字要写全（用户 2026-10-05：「需要写明是**依赖的随包 zip**」）：
        # 依赖页上必须一眼看出它是"依赖组件"，不是给 Mod 压缩包用的入口。
        "display": "依赖的随包资产包（assets-bundle.zip）· 不是 Mod 包",
        "source": "本地 assets\\；缺失时一键启动会自动拉取，也可导入依赖的随包 zip",
        "install_dir": str(ports.roots.project_root() / "assets"),
        "present": bundle_ok,
        "required": True,
        "needed": not bundle_ok,
        "status": ("已展开（" + "、".join(groups) + "）") if bundle_ok else (
            ("缺少：" + "、".join(missing_groups)) if missing_groups else "缺失"),
        "enabled": True,
        "version": "" if not groups else f"{len(groups)} 组",
        "packed": "",
        "asset_dir": str(ports.roots.project_root() / "assets"),
        "variant": "",
        "in_use": True,
        "arch": [],
    }
    return report


def stage_report(ports: _ports.Ports, config: Any) -> dict[str, Any]:
    """资产整体可用性（供"完整性检查"用）。"""
    if ports.environment.is_lite():
        return {"total": 0, "extracted": 0, "problems": []}
    present = extracted = 0
    problems: list[str] = []
    entries = list(_sources.manifest_entries(ports, config))
    for group, root, name, entry in entries:
        install_name = str(entry.get("install_as") or name)
        target = Path(config.dlss5_path) / install_name
        if ports.files.is_file(target) and ports.files.size(target) == int(entry.get("size") or 0):
            extracted += 1
        else:
            missing = [p for p in (entry.get("parts") or []) if not ports.files.is_file(Path(root) / p)]
            if missing:
                problems.append(f"{install_name}: 内置资产缺 {missing}")
        present += 1
    return {"total": present, "extracted": extracted, "problems": problems}
