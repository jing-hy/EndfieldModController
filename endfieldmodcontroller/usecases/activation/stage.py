# SPDX-License-Identifier: AGPL-3.0-only
"""staging 编排：前置闸 → 扫 → 清 → 复制（未变跳过 / 失败重试不打断 / 手动残留跳过）→
记指纹 → 探针 → 热键 → addon 底座 → 报告。

本模块只负责**顺序**：每一步"要不要做、做哪个"在兄弟模块（guard / cleanup / fingerprint /
active_set / defaults），"怎么动手"在 `staging/*`（经端口）。
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable

from ...mods.text import safe_name
from . import guard
from .active_set import resolve_active_set
from .cleanup import clear_managed_subdirs, empty_selection
from .defaults import apply_default_action_states
from .fingerprint import compose, read_table, unchanged, write_table
from .manual import same_mod
from .models import MANAGED_DIR_NAME
from .ports import Logger, Ports, log_line

if TYPE_CHECKING:            # 跨域类型只在类型检查时引用（运行时零依赖：库域不认识激活域）
    from ..library.models import ModInfo, PatchRecord

# ---------------------------------------------------------------------------
# 「锁 Mod 热键」动作总开关：**唯一来源在 `core.HOTKEY_LOCK_ENABLED`
# （2026-10-02 停用；为什么停用、怎么复活，那段说明写在 core.py 那里）。
# ⚠ 这里**不做值拷贝**（不写 `HOTKEY_LOCK_ENABLED = mc_core.HOTKEY_LOCK_ENABLED`）——
#   拷贝会让"把开关翻回 True"的复活测试失效（改了 core 的常量，这边还是旧值）。
#   所有判断点一律现读 `mc_core.HOTKEY_LOCK_ENABLED`。
#   ⇒ 拆包后仍是"现读"：判断点走 `ports.hotkeys.lock_enabled()`，适配器现读
#     `core.HOTKEY_LOCK_ENABLED`；本文件同样不持有副本。
# ---------------------------------------------------------------------------


def _safe_target(staging_root: Path, mod: ModInfo) -> Path:
    """`MC_<分组>_<名字>` 的产物目录（与 `stage_and_prepare` 里同一个公式）。

    ⚠️ 它**不碰端口**：公式只用纯解析的 `safe_name`，没有 IO。
    """
    return staging_root / f"MC_{safe_name(mod.group)}_{safe_name(mod.name)}"


def _copy_tree_with_retry(
    ports: Ports,
    src: Path,
    dest: Path,
    *,
    ignore_names: tuple[str, ...] = (),
) -> Exception | None:
    """带瞬时占用重试（最多 3 次）的目录复制；成功返回 None，否则返回最后一次异常。"""
    last_exc: Exception | None = None
    for attempt in range(3):
        try:
            ports.files.copy_tree(src, dest, dirs_exist_ok=True, ignore_names=ignore_names)
            return None
        except OSError as exc:
            last_exc = exc
            if attempt < 2:
                ports.files.sleep(0.4 * (attempt + 1))
    return last_exc


def _stage_eff_mods(
    ports: Ports,
    library_root: Path,
    eff_mods_dir: Path | None,
    eff_plan: list[ModInfo],
    *,
    eff_enabled: bool,
    log: Logger | None,
) -> list[str]:
    """把需要 EFF 的 Mod 铺设到 `<游戏目录>/plugin/mods/MC_*`；绝不写入 EFMI 的 Mods。"""
    if not eff_plan or eff_mods_dir is None or not eff_enabled:
        clear_managed_subdirs(ports, eff_mods_dir, library_root)
        if eff_plan and eff_mods_dir is not None and not eff_enabled:
            log_line(log, f"已跳过 {len(eff_plan)} 个 EFF Mod 铺设（EFF 资源替换框架开关未开启）")
        return []
    if not ports.safety.is_library_safe(library_root, eff_mods_dir):
        log_line(log, "WARN EFF Mod 目标目录与 Mod 库存在重叠，已跳过铺设")
        return []
    ports.files.mkdirs(eff_mods_dir)
    planned_names = {f"MC_{safe_name(mod.group)}_{safe_name(mod.name)}" for mod in eff_plan}
    try:
        for child in list(ports.files.iter_dir(eff_mods_dir)):
            if not ports.files.is_dir(child) or not child.name.startswith("MC_"):
                continue
            if not ports.safety.is_library_safe(library_root, child):
                continue
            if child.name not in planned_names:
                ports.files.remove_tree(child, ignore_errors=True)
    except OSError:
        pass
    fingerprints = read_table(ports, eff_mods_dir)
    new_fingerprints: dict[str, str] = {}
    staged: list[str] = []
    skipped = 0
    for mod in eff_plan:
        dest = _safe_target(eff_mods_dir, mod)
        source_fp = ports.files.dir_fingerprint(mod.path)
        recorded = fingerprints.get(dest.name)
        dest_fp = ""
        if ports.files.is_dir(dest) and source_fp and recorded:
            dest_fp = ports.files.dir_fingerprint(dest)
        if unchanged(recorded, source_fp, dest_fp):
            new_fingerprints[dest.name] = compose(source_fp, dest_fp)
            staged.append(str(dest))
            skipped += 1
            continue
        if ports.files.exists(dest):
            try:
                ports.files.remove_tree(dest)
            except OSError as exc:
                log_line(log, f"WARN EFF 旧产物未删干净（将就地覆盖）: {dest.name} ({exc})")
        err = _copy_tree_with_retry(ports, mod.path, dest)
        if err is not None:
            log_line(log, f"WARN EFF Mod 复制失败（跳过）: {mod.name} ({err})")
            continue
        new_fingerprints[dest.name] = compose(source_fp, ports.files.dir_fingerprint(dest))
        staged.append(str(dest))
    write_table(ports, eff_mods_dir, new_fingerprints)
    if skipped:
        log_line(log, f"EFF 跳过 {skipped} 个没变化的 Mod（省去重复复制）")
    copied = len(staged) - skipped
    if copied > 0:
        log_line(log, f"已将 {copied} 个 EFF Mod 铺设到 EFF 目录: {eff_mods_dir}")
    return staged


def stage_and_prepare(
    ports: Ports,
    library_root: Path,
    staging_root: Path,
    runtime_dir: Path,
    selected_ids: Iterable[str] | None = None,
    user_ini_path: Path | None = None,
    all_when_empty: bool = False,
    hotkey_takeover: bool = False,
    allow_same_character: bool = False,
    prefer_internal_dependencies: bool = True,
    eff_mods_dir: Path | None = None,
    eff_enabled: bool = True,
    log: Logger | None = None,
) -> dict[str, Any]:
    """Plan, stage, patch and generate controller files for the selected mods.

    ⚠ 关于「空列表」：``resolve_active_set`` 里空列表的语义是**全部激活**，这在本项目里
    已经造成过三次事故（每次都是"用控制器启动就崩、手动启动正常"，因为 Mods 被悄悄
    重建成全部 Mod）。所以这里默认把**显式传入的空列表**视为"什么都不选"——
    只清空 staging 并生成空的控制器，不再退化成"全部"。确实需要全部激活时，
    显式传 ``all_when_empty=True``。

    ⚠ 关于 ``hotkey_takeover``：**默认 False = 不改写 Mod 自带热键**（2026-10-01 用户
    拍板：「那个控制面板还没做好，在此之前先恢复快捷键」）。改写热键本意是把操作权交给
    控制器面板，但面板 2026-10-02 已改成**直接发 Mod 自己的原键**（见 `vkey_inject.h`），
    锁键会反过来让面板失效 —— 所以动作由模块开关 `HOTKEY_LOCK_ENABLED` 统一停用
    （判据与代码都保留，见文件顶部那段注释）。
    """
    library_root = ports.files.resolve(library_root)
    staging_root = ports.files.resolve(staging_root)
    runtime_dir = ports.files.resolve(runtime_dir)

    # ⚠️ **「不要动用户的 Mod 库」前置闸**（用户 2026-10-01 定的硬规则：
    #    「任何情况（除用户手动点击移出库外）都不要动用户的 mod 库（包括换位置）」）。
    #    staging 与库只要有重叠（相同 / staging 在库内 / 库在 staging 内），
    #    下面那段"无条件清空 staging"就是把库删光 —— 一条外部反馈正是这么丢的 Mod
    #    （「重装的时候还把我 mod 都删完了，还好我备份了」）。
    #    所以这里**直接拒绝执行**，一个文件都不动，并说清怎么改配置。
    conflict = guard.library_conflict(ports, library_root, staging_root)
    if conflict:
        guard.refuse_staging(conflict, library_root)

    if selected_ids is not None and not all_when_empty:
        if not list(selected_ids):
            return empty_selection(ports, library_root, staging_root, runtime_dir, user_ini_path,
                                   eff_mods_dir=eff_mods_dir)

    # First scan only to obtain metadata/identity.
    provisional = ports.library.scan_library(library_root, staging_root)
    active_plan, activation_report = resolve_active_set(
        ports,
        provisional,
        selected_ids,
        allow_same_character=allow_same_character,
        prefer_internal_dependencies=prefer_internal_dependencies,
    )
    eff_plan = [mod for mod in active_plan if getattr(mod, "requires_eff", False)]
    efmi_plan = [mod for mod in active_plan if not getattr(mod, "requires_eff", False)]
    eff_staged_targets = _stage_eff_mods(
        ports, library_root, eff_mods_dir, eff_plan, eff_enabled=eff_enabled, log=log)

    managed_root = staging_root / MANAGED_DIR_NAME
    previous_manifest = managed_root / "active_targets.json"
    manifest_targets: list[str] = []
    if ports.files.is_file(previous_manifest):
        try:
            manifest_targets = [
                str(Path(item)) for item in ports.files.read_json(previous_manifest) or []
            ]
        except Exception:
            manifest_targets = []
    for legacy_name in ("_endfieldmodcontroller_managed", "EndfieldModControllerManaged"):
        legacy = staging_root / legacy_name
        if ports.files.exists(legacy) and ports.safety.is_library_safe(library_root, legacy):
            ports.files.remove_tree(legacy, ignore_errors=True)
    # 只删已不存在/未选中的旧 MC_* 目录，保留仍选中且指纹未变的目录让快路径真正生效。
    planned_names = {f"MC_{safe_name(mod.group)}_{safe_name(mod.name)}" for mod in efmi_plan}
    keep = {"MC_Controller", "DISABLED"}
    previous_targets = (
        {str(ports.files.resolve(Path(item))) for item in manifest_targets}
        if manifest_targets else set()
    )
    kept_manual: list[str] = []
    try:
        for child in list(ports.files.iter_dir(staging_root)):
            if not ports.files.is_dir(child) or child.name in keep:
                continue
            if not ports.safety.is_library_safe(library_root, child):
                continue
            if child.name in ("_endfieldmodcontroller_managed", "EndfieldModControllerManaged", "ModeControllerManaged"):
                ports.files.remove_tree(child, ignore_errors=True)
                continue
            if child.name.startswith("MC_") or (
                previous_targets and str(ports.files.resolve(child)) in previous_targets
            ):
                if child.name not in planned_names:
                    ports.files.remove_tree(child, ignore_errors=True)
                continue
            kept_manual.append(child.name)
    except OSError:
        pass
    # 顺手清掉散落的 ini/tsv（保持目录干净）
    for stray in ("MC_Probe.ini",):
        p = staging_root / stray
        if ports.files.is_file(p):
            try:
                ports.files.unlink(p)
            except OSError:
                pass
    for stale in (staging_root / "MC_Controller",):
        if ports.files.exists(stale):
            ports.files.remove_tree(stale, ignore_errors=True)
    stale_probe = staging_root / "MC_Probe.ini"
    if ports.files.exists(stale_probe):
        ports.files.unlink(stale_probe)
    ports.files.mkdirs(managed_root)

    active_targets: list[str] = []
    # ⚠️⚠️ **必须成对记录 (mod, dest)**（2026-10-04 修一个真实错位 bug）：
    # 原来只 `active_targets.append(str(dest))`，末尾再 `zip(active_plan, active_targets)` 配对。
    # 而复制失败的分支是 `continue`（**不打断启动**，这是用户 2026-10-03 明确要的）——
    # 于是第 k 个 Mod 失败后，第 k+1 个 Mod 会拿到第 k+2 个 Mod 的目录：
    # `staged.name` 与 `path` 从此对不上，actions/source 全部指错目录
    # ⇒ **游戏内面板把 A 的档位写到 B 的变量上**（只影响 staging 产物，不动库，但用户看到的是
    # "点了没反应 / 串档"）。成对追加就不会错位。
    active_pairs: list[tuple[ModInfo, str]] = []
    # 复制不过去的 Mod（失败**不打断启动**，只是如实记下来：
    # 用户 2026-10-03「启动弹出失败弹窗，但 xxmi 成功拉起」—— 那是误报）
    stage_failed: list[dict[str, str]] = []
    # ★★ **"没变就跳过"快路径**：判据与来历见 `fingerprint.py`（那边是同一个开关的说明）。
    fingerprints = read_table(ports, staging_root)
    new_fingerprints: dict[str, str] = {}
    skipped_unchanged: list[str] = []
    # ⚠️ **手动目录残留时绝不再 stage 同角色副本**（2026-11-16 修，用户报「时而能控制
    #    时而不能控制 Mod」「EF 的 mod 文件夹莫名其妙变了」）。
    #    链路：import_manual_mods 收编后会用 rmtree 把手动目录从 Mods 里搬走，但
    #    **游戏正在运行时这些文件被占用** ⇒ 删除失败只记一条 warning，手动目录原地留着；
    #    紧接着本次 stage 又生成一份 MC_<角色>_<名字> ⇒ EFMI 同时加载两个同角色 Mod，
    #    变量与热键互相覆盖 ⇒ 面板操作"时灵时不灵"（真实诊断包里就有两组：
    #    Si_Ink_Mist + MC_祀_Si_Ink_Mist、Tangtang_Lil_Undead + MC_汤汤_…）。
    #    判据：与残留手动目录**同名或同 namespace**（_same_mod）的 Mod 一律跳过——
    #    手动那份已经躺在 Mods 里生效，不需要也不该再补一份副本。
    #    手动目录**不做任何移动/删除**（用户 2026-10-01 红线：宁可留着让他自己删）。
    manual_paths = [staging_root / name for name in kept_manual]
    ns_cache: dict[Path, set[str]] = {}
    skipped_manual_conflict: list[str] = []
    for mod in efmi_plan:
        if manual_paths:
            clash = next((p for p in manual_paths if same_mod(ports, mod.path, p, ns_cache)), None)
            if clash is not None:
                skipped_manual_conflict.append(mod.name)
                log_line(log,
                         f"跳过 stage：{mod.name} 与 Mods 里手动放的「{clash.name}」是同一个 Mod"
                         f"（再生成一份会让 EFMI 同时加载同角色两份，面板会时灵时不灵）")
                continue
        dest = staging_root / f"MC_{safe_name(mod.group)}_{safe_name(mod.name)}"
        source_fp = ports.files.dir_fingerprint(mod.path)
        recorded = fingerprints.get(dest.name)
        # ⚠️ 产物指纹**只在"真有可能跳过"时才算**：它是整棵树的遍历，无条件算就等于
        #    把快路径省下的时间又花回去了（复制路径上本来也不需要用这个数）。
        dest_fp = ""
        if ports.files.is_dir(dest) and source_fp and recorded:
            dest_fp = ports.files.dir_fingerprint(dest)
        if unchanged(recorded, source_fp, dest_fp):
            new_fingerprints[dest.name] = compose(source_fp, dest_fp)
            skipped_unchanged.append(dest.name)
            active_targets.append(str(dest))
            # ⚠️ 与下面"复制成功"那条**用同一种形式**（`str(dest)`）：`active_pairs` 的
            #    第二项会被后续当作**路径**用（生成控制器、写 actions），
            #    一个给目录名一个给完整路径会让两者行为不一致。
            active_pairs.append((mod, str(dest)))
            continue
        if ports.files.exists(dest):
            # ⚠️ 不能用 `ignore_errors=True`：删不掉（文件被占用 / 只读）时它会静默放过，
            # 紧接着 copytree 就撞上残留报 `[WinError 183] 当文件已存在时，无法创建该文件`
            # —— 用户 2026-10-03 实测就是这个（`MC_加载页 _ 壁纸_xxx\\Startscreens` 已存在）。
            # 删干净最好；实在删不掉就交给下面的 `dirs_exist_ok=True` 合并写入，别再抛异常。
            try:
                ports.files.remove_tree(dest)
            except OSError as exc:
                log_line(log, f"WARN staging 旧产物没删干净（将就地覆盖）: {dest.name} ({exc})")
        # ⚠️ **复制单个 Mod 失败绝不能打断整次启动**（用户 2026-10-03：
        #    「启动弹出失败弹窗，**但 xxmi 成功拉起**」—— 报错是 `[WinError 3] 系统找不到指定的路径`，
        #    指个别 dds/ini 复制不过去；而 XXMI 已经在别处拉起来了，用户却看到"启动失败"）。
        #    这类失败多半是瞬时的（杀软正在扫那个文件、EFMI 恰好读了一下目录），所以：
        #    先**重试两次**，仍失败就**记一条警告继续往下走**，让启动流程照常完成。
        err = _copy_tree_with_retry(ports, mod.path, dest, ignore_names=("d3dx.ini", "d3dx_user.ini"))
        if err is not None:
            stage_failed.append({"name": mod.name, "error": str(err)})
            log_line(log, f"WARN staging 复制失败（跳过这个 Mod，不打断启动）: {mod.name} ({err})")
            continue
        try:
            ports.ini.sanitize_copies(dest)
        except OSError:
            pass
        active_targets.append(str(dest))
        active_pairs.append((mod, str(dest)))
        # 记下这次复制后的指纹（源 + 产物），供下次启动判断"要不要重拷"
        new_fingerprints[dest.name] = compose(source_fp, ports.files.dir_fingerprint(dest))
    # 指纹表落盘（**没变就跳过**快路径的依据）。写不进去只是"下次重拷一遍"，不影响正确性。
    write_table(ports, staging_root, new_fingerprints)
    if skipped_unchanged:
        log_line(log, f"staging 跳过 {len(skipped_unchanged)} 个没变化的 Mod（省去重复复制）："
                      + "、".join(sorted(skipped_unchanged)[:6])
                      + ("…" if len(skipped_unchanged) > 6 else ""))
    ports.files.write_json(managed_root / "active_targets.json", active_targets, indent=2)
    # 加载探针（内容与来历见 `staging/probe.py`）：确认「我们生成的 ini 有没有被加载」。
    ports.probe.write(staging_root)

    staged_mods: list[ModInfo] = []
    for mod, target in active_pairs:
        target_path = Path(target)
        meta = ports.library.load_sidecar(mod.path)
        staged = ports.library.make_mod_info(
            target_path, target_path, mod.group, mod.kind, meta, staging_root)
        staged.name = mod.name
        for action in staged.actions:
            action.mod_name = mod.name
        staged_mods.append(staged)

    backup_root = runtime_dir / "backups" / "hotkey_patch"
    patch_records: list[PatchRecord] = []
    if hotkey_takeover and ports.hotkeys.lock_enabled():
        # 只有显式打开接管**且**锁键动作没被停用时才改写 Mod 热键 —— 默认保留原键，
        # 让 readme 里写的快捷键、Mod 自带的控制菜单、以及面板发原键都能用
        # （`HOTKEY_LOCK_ENABLED` 为什么是 False 见文件顶部）。
        for mod in staged_mods:
            if mod.is_dependency:
                continue
            # ⚠️ **自带 UI（游戏内菜单）的 Mod 绝不锁键**（2026-10-03 用户：
            #     「有没有什么判据能判断一个 mod 是不是有 ui，**有 ui 就不锁键**」）。
            # 这类 Mod 自己处理输入（`/` 打开菜单、鼠标左右中键选择、方向键/手柄导航），
            # 锁掉它的键 = 把它的菜单入口废掉。
            if ports.library.looks_like_ui_mod(mod.path, [mod.group or "", mod.name or ""], {}):
                log_line(log, f"跳过锁键：{mod.name} 自带游戏内菜单（它自己管输入）")
                continue
            patch_records.extend(ports.hotkeys.patch(mod.path, backup_root, mod.id))

    controller_dir = staging_root / "MC_Controller"
    if ports.files.exists(controller_dir):
        ports.files.remove_tree(controller_dir, ignore_errors=True)
    ports.files.mkdirs(controller_dir)
    if user_ini_path is None:
        # The EFMI root is the parent of the staging "Mods" directory.  Deriving
        # it from ``runtime_dir`` only works for the legacy layout
        # (<runtime>/EFMI/Mods); with the built-in runtime the real path is
        # <runtime>/builtin/XXMI/EFMI/d3dx_user.ini, so the old rule silently
        # wrote the action queue into a stale file.  AppConfig.user_ini_path
        # applies exactly this same rule - keep the two in sync.
        user_ini_path = staging_root.parent / "d3dx_user.ini"
    else:
        user_ini_path = Path(user_ini_path)
    manifest = ports.controller.generate_controller_mod(
        staged_mods, controller_dir, user_ini_path=user_ini_path, library_root=library_root
    )
    try:
        apply_default_action_states(ports, Path(user_ini_path), manifest)
    except OSError:
        pass
    dependency_report = ports.library.check_dependencies(library_root, provisional)

    # Prepare the ReShade add-on base directory without touching the game dir.
    reshade_dir = runtime_dir / "reshade"
    ports.files.mkdirs(reshade_dir)
    if ports.files.is_file(controller_dir / "actions.tsv"):
        ports.files.copy_file(controller_dir / "actions.tsv", reshade_dir / "actions.tsv")
    ports.files.write_text_atomic(reshade_dir / "user_ini_path.txt", str(user_ini_path),
                                  newline=chr(10))

    return {
        "activation": activation_report.to_dict(),
        "mods": [m.to_dict() for m in staged_mods],
        "patch_count": len(patch_records),
        "actions_manifest": manifest,
        "dependency_report": dependency_report,
        "staging_root": str(staging_root),
        "managed_root": str(managed_root),
        "controller_dir": str(controller_dir),
        "reshade_dir": str(reshade_dir),
        "user_ini_path": str(user_ini_path),
        # 手动放进 Mods（不是我们生成的）的目录 —— 我们**不删**，交给调用方提示/收编
        "kept_manual": kept_manual,
        # 因为 Mods 里已经有一份同名/同 namespace 的手动目录而**主动跳过**的 Mod：
        # 再 stage 一份会让 EFMI 同时加载同角色两份（2026-11-16）。
        "skipped_manual_conflict": skipped_manual_conflict,
        "stage_failed": stage_failed,
        "eff_mods": [m.to_dict() for m in eff_plan],
        "eff_staged_targets": eff_staged_targets,
    }
