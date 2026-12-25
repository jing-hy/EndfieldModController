# SPDX-License-Identifier: AGPL-3.0-only
"""清理：只清**我们自己的产物**（`MC_` 前缀 / manifest 记过的路径），其余一律保留。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import guard
from .models import MANAGED_DIR_NAME
from .ports import Ports


def clear_managed_subdirs(ports: Ports, root: Path | None,
                          library_root: Path | None = None) -> int:
    """清理目标目录下由控制器生成的 `MC_*` 子目录（绝不动用户手动放入的目录与库路径）。"""
    if root is None or not ports.files.is_dir(root):
        return 0
    if library_root is not None and not ports.safety.is_library_safe(library_root, root):
        return 0
    removed = 0
    try:
        for child in list(ports.files.iter_dir(root)):
            if not ports.files.is_dir(child) or not child.name.startswith("MC_"):
                continue
            if library_root is not None and not ports.safety.is_library_safe(library_root, child):
                continue
            ports.files.remove_tree(child, ignore_errors=True)
            removed += 1
    except OSError:
        pass
    return removed


def cleanup_staging(ports: Ports, staging_root: Path,
                    library_root: Path | None = None,
                    eff_mods_dir: Path | None = None) -> list[str]:
    """删掉控制器自己在 staging 里的产物（manifest 记录的 + `MC_*` + probe + EFF `MC_*`）。

    ``library_root`` 传了就走"不要动 Mod 库"护栏：**清单里指向库的路径一律跳过**
    （用户 2026-10-01 硬规则：「任何情况都不要动用户的 mod 库」）。
    """
    staging_root = Path(staging_root)
    removed: list[str] = []
    managed = staging_root / MANAGED_DIR_NAME
    manifest = managed / "active_targets.json"
    if ports.files.is_file(manifest):
        try:
            for target in ports.files.read_json(manifest) or []:
                path = Path(target)
                if not ports.safety.is_library_safe(library_root, path):
                    continue
                if ports.files.exists(path):
                    ports.files.remove_tree(path, ignore_errors=True)
                    removed.append(str(path))
        except Exception:
            pass
    try:
        for child in list(ports.files.iter_dir(staging_root)):
            if (child.name.startswith("MC_") and ports.files.is_dir(child)
                    and ports.safety.is_library_safe(library_root, child)):
                ports.files.remove_tree(child, ignore_errors=True)
                removed.append(str(child))
    except OSError:
        pass
    if eff_mods_dir is not None:
        clear_managed_subdirs(ports, eff_mods_dir, library_root)
    for name in ("MC_Controller", "_endfieldmodcontroller_managed", MANAGED_DIR_NAME):
        path = staging_root / name
        if ports.files.exists(path) and ports.safety.is_library_safe(library_root, path):
            ports.files.remove_tree(path, ignore_errors=True)
            removed.append(str(path))
    probe = staging_root / "MC_Probe.ini"
    if ports.files.is_file(probe):
        ports.files.unlink(probe)
        removed.append(str(probe))
    return removed


def empty_selection(ports: Ports, library_root: Path, staging_root: Path, runtime_dir: Path,
                    user_ini_path: Path | None = None,
                    eff_mods_dir: Path | None = None) -> dict[str, Any]:
    """selected_ids 显式为空时走这个分支：清空 staging，不 stage 任何 Mod。

    不再退化成"全部激活"。同时把上次的 manifest 与控制器产物清掉，避免残留。
    """
    cleared = 0
    keep = {"DISABLED"}
    # 同样先过"不要动 Mod 库"这道闸（这个分支会清空 staging 下**所有**目录）
    conflict = guard.library_conflict(ports, library_root, staging_root)
    if conflict:
        guard.refuse_clearing(conflict)
    # ⚠️ 与 stage_and_prepare 同一条红线（2026-10-01 加固）：**只清我们自己的产物**
    #    （`MC_` 前缀 / manifest 里记过的路径）。用户手动放进 Mods 的目录留着 ——
    #    `staging_mods_dir` 可能就是他自己那份 XXMI 的 Mods，删了就真没了。
    kept_manual: list[str] = []
    manifest_targets: set[str] = set()
    manifest_path = staging_root / MANAGED_DIR_NAME / "active_targets.json"
    if ports.files.is_file(manifest_path):
        try:
            manifest_targets = {
                str(ports.files.resolve(Path(item)))
                for item in ports.files.read_json(manifest_path) or []
            }
        except Exception:
            manifest_targets = set()
    try:
        for child in list(ports.files.iter_dir(staging_root)):
            if ports.files.is_dir(child) and child.name not in keep:
                if not ports.safety.is_library_safe(library_root, child):
                    continue                      # 双保险：绝不删库里的任何东西
                if child.name.startswith("MC_") or (
                    manifest_targets and str(ports.files.resolve(child)) in manifest_targets
                ):
                    ports.files.remove_tree(child, ignore_errors=True)
                    cleared += 1
                else:
                    kept_manual.append(child.name)
            elif ports.files.is_file(child) and child.name.startswith("MC_"):
                try:
                    ports.files.unlink(child)
                    cleared += 1
                except OSError:
                    pass
    except OSError:
        pass
    cleared += clear_managed_subdirs(ports, eff_mods_dir, library_root)
    # **空选择也必须生成一份空控制器**：否则"一键启动"会在
    # `Controller files are missing. Run prepare first.` 处直接失败 —— 而
    # "还没装任何 Mod 就点一键启动"是完全正常的用法
    # （2026-10-01 从零端到端实测暴露：清空测试目录后 launch() 直接抛错）。
    controller_dir = staging_root / "MC_Controller"
    ports.files.mkdirs(controller_dir)
    try:
        ports.controller.generate_controller_mod(
            [],
            controller_dir,
            user_ini_path=Path(user_ini_path) if user_ini_path else staging_root.parent / "d3dx_user.ini",
        )
    except OSError:
        pass
    # 同步清空 runtime/reshade/actions.tsv 并重置 active_targets 与指纹表，防止旧动作残留。
    try:
        reshade_dir = Path(runtime_dir) / "reshade"
        if ports.files.is_dir(reshade_dir) and ports.files.is_file(controller_dir / "actions.tsv"):
            ports.files.copy_file(controller_dir / "actions.tsv", reshade_dir / "actions.tsv")
    except OSError:
        pass
    managed_root = staging_root / MANAGED_DIR_NAME
    try:
        if ports.files.is_file(managed_root / "active_targets.json"):
            ports.files.write_json(managed_root / "active_targets.json", [], indent=2)
        if ports.files.is_file(managed_root / "fingerprints.json"):
            ports.files.write_json(managed_root / "fingerprints.json", {}, indent=2)
    except OSError:
        pass
    return {
        "active": [],
        "report": "empty-selection: 未选择任何 Mod，已清空 staging",
        "patch_count": 0,
        "action_count": 0,
        "cleared": cleared,
        "controller_dir": str(controller_dir),
        # 用户手动放进 Mods 的目录（不是我们生成的）—— 保留原样，交给调用方提示
        "kept_manual": kept_manual,
        "stage_failed": [],
        "eff_mods": [],
        "eff_staged_targets": [],
    }
