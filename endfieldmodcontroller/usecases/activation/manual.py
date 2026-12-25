# SPDX-License-Identifier: AGPL-3.0-only
"""手动 Mod：发现（staging 里不是我们铺的目录）、特征比对、收编进库。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import CONTROLLER_OWNED_NAMES
from .ports import Logger, Ports, log_line


def find_manual_mods(ports: Ports, staging_root: Path) -> list[Path]:
    """staging 目录里**不是控制器生成**的目录，即用户手动放进去的 Mod。

    控制器的产物一律带 `MC_` 前缀，或是 `CONTROLLER_OWNED_NAMES` 里的固定名字。
    """
    if not ports.files.is_dir(staging_root):
        return []
    out: list[Path] = []
    for child in sorted(ports.files.iter_dir(staging_root)):
        if not ports.files.is_dir(child):
            continue
        if child.name in CONTROLLER_OWNED_NAMES or child.name.startswith("MC_"):
            continue
        out.append(child)
    return out


def same_mod(ports: Ports, a: Path, b: Path,
             _ns_cache: dict[Path, set[str]] | None = None) -> bool:
    """两个目录是不是同一个 Mod：先比目录名，再比 namespace 特征。"""
    if a.name == b.name:
        return True
    if _ns_cache is None:
        sig_a = ports.ini.read_namespaces(a)
        return bool(sig_a) and sig_a == ports.ini.read_namespaces(b)
    if a not in _ns_cache:
        _ns_cache[a] = ports.ini.read_namespaces(a)
    sig_a = _ns_cache[a]
    if not sig_a:
        return False
    if b not in _ns_cache:
        _ns_cache[b] = ports.ini.read_namespaces(b)
    return sig_a == _ns_cache[b]


def import_manual_mods(ports: Ports, config: Any, log: Logger | None = None) -> dict[str, Any]:
    """把手工放进 Mods 目录的 Mod 同步进 Mod 库，并在 UI 里标记为已开启。

    用户需求（原话）：「手动放进去的和库里的进行比对，如果库里已有，就在 UI 中显示
    那个开启，库里没有就把它放到库里，然后显示开启」。

    流程：
      1. 扫描 staging 目录里所有**非控制器生成**的目录（= 手动放的 Mod）；
      2. 逐个与库里的 Mod 比对：先按目录名，再按 namespace 特征（容忍改名）；
      3. **库里已有** → 只把它记进 `selected_mods`（UI 即显示为开启）；
      4. **库里没有** → 复制进 `library/<名字>/`，同样记进 `selected_mods`；
      5. 迁移成功的**手动目录会从 staging 移除** —— 否则控制器随后 stage 出的
         `MC_<角色>_<名字>` 会与它构成「同角色成对」，EFMI 同时加载同角色两个 Mod
         会直接崩游戏（这个坑已经踩过两次）。
    """
    staging_root = config.staging_mods_path
    library_root = config.library_path
    manual = find_manual_mods(ports, staging_root)
    result: dict[str, Any] = {
        "ok": True,
        "found": len(manual),
        "imported": [],
        "matched": [],
        "selected_added": [],
        "actions": [],
        "warnings": [],
    }
    if not manual:
        return result

    ports.files.mkdirs(library_root)
    known = [p for p in ports.files.iter_dir(library_root) if ports.files.is_dir(p)]
    ns_cache: dict[Path, set[str]] = {}

    for src in manual:
        target = next((p for p in known if same_mod(ports, src, p, ns_cache)), None)
        if target is None:
            target = library_root / src.name
            if ports.files.exists(target):
                target = library_root / f"{src.name}_imported"
            try:
                ports.files.copy_tree(src, target)
            except OSError as exc:
                result["warnings"].append(f"复制 {src.name} 进库失败: {exc}")
                log_line(log, f"WARN 手动 Mod 入库失败: {src.name} ({exc})")
                continue
            known.append(target)
            result["imported"].append(target.name)
            result["actions"].append(f"收纳手动 Mod「{src.name}」进库")
            log_line(log, f"手动 Mod 已收进库: {src.name} -> {target}")
        else:
            result["matched"].append(target.name)
            log_line(log, f"手动 Mod 已在库中: {src.name} -> {target.name}")

        # 从 staging 移除手动目录，避免与随后的 MC_ staging 形成同角色成对。
        # ⚠️ 但**绝不**碰用户的 Mod 库：如果这个"手动目录"其实在库里（staging 与库重叠的
        # 错误配置），删它就等于删用户的 Mod —— 直接跳过并说明（用户 2026-10-01 硬规则）。
        guard = ports.safety.library_conflict(library_root, src)
        if guard:
            result["warnings"].append(f"保留 {src.name}：{guard}")
            log_line(log, f"WARN 不动 Mod 库，保留 {src.name}（{guard}）")
            continue
        try:
            ports.files.remove_tree(src)
            result["actions"].append(f"从 Mods 移除手动目录「{src.name}」（改由本程序统一 staging）")
        except OSError as exc:
            result["warnings"].append(f"移除手动目录 {src.name} 失败: {exc}")
            log_line(log, f"WARN 移除手动目录失败: {src.name} ({exc})")

    # 重新扫描库，把这些 Mod 标记为选中，让 UI 直接显示为开启
    wanted = {n.lower() for n in (result["imported"] + result["matched"])}
    if wanted:
        try:
            mods = ports.library.scan_library(library_root, staging_root)
        except Exception as exc:  # noqa: BLE001
            mods = []
            result["warnings"].append(f"扫描库失败: {exc}")
        selected = list(config.selected_mods or [])
        for mod in mods:
            if mod.name.lower() in wanted and mod.id not in selected:
                selected.append(mod.id)
                result["selected_added"].append(mod.name)
        if result["selected_added"]:
            config.selected_mods = selected
            try:
                config.save()
            except Exception as exc:  # noqa: BLE001
                result["warnings"].append(f"保存配置失败: {exc}")
            log_line(log, f"已在界面勾选: {', '.join(result['selected_added'])}")

    result["ok"] = not result["warnings"]
    return result
