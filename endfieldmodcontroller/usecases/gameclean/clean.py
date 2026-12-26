# SPDX-License-Identifier: AGPL-3.0-only
"""净化：**先审计、再备份、才移走**，并如实说清"补回了什么、缺了什么"。

本模块只有"顺序与失败怎么算"，判据在 `rules.py`、扫描在 `scan.py`：

```text
audit()                             ← 只读，列出"原版不会有"的东西
  ↓
写 in_progress 清单（动第一个文件之前！）
  ↓
逐条 move_finding：① 复制进备份区 → ② 确认备份在 → ③ 才移除原位
  ↓
proxy 被移走 ⇒ 按可信基线把原版补回（补不回就如实记"缺系统模块"）
  ↓
**最后**才搬游戏目录里遗留的 .bak（它们是"补回原版"的来源）
  ↓
写 complete 清单
```

三条不可让步的语义（都来自事故）：

1. **只移动、不删除**：备份区在游戏目录之外（`runtime\\game_backup\\<时间戳>\\files\\`），
   按完整相对路径落盘，`restore()` 才能原样搬回；
2. **先备份后移走**：反过来一旦中途失败，那份文件既不在游戏目录、也不在备份区，**不可还原**；
3. **动第一个文件之前先写清单**：`list_backups()` 只认带清单的目录 ⇒ 中途断电时真实的备份
   会躺在 `files\\` 里却没人看得见（`restore()` 会说"没有找到任何游戏目录备份"）。
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from ...gameclean.constants import MANIFEST_NAME, NGX_CONFLICT_KIND
from ...messages import msg
from . import paths as _paths
from . import rules as _rules
from . import scan as _scan
from .models import Finding
from .ports import Logger, Ports

#: 一种"再扫一遍"的协作者（门面注入自己的 `audit`，打桩才生效）。
ScanFn = Callable[..., dict[str, Any]]


def _log(log: Logger, message: str) -> None:
    if log:
        log(message)


def move_finding(ports: Ports, finding: Finding, files_dir: Path, log: Logger,
                  entries: list[dict[str, Any]], moved: list[dict[str, Any]],
                  errors: list[str],
                  failed: list[dict[str, Any]] | None = None) -> bool:
    """把一条 finding **复制进备份区**、再从原位移走（只移动、不删除）。

    ① 和 ② 的顺序不能反：**先确认备份区里已经有完整一份，才允许动原位** —— 反过来
    （先移走再备份）一旦中途失败，那份文件就既不在游戏目录、也不在备份区，**不可还原**。

    备份区在**游戏目录之外**（`runtime\\game_backup\\<时间戳>\\files\\`），清单里的相对路径
    就是还原时唯一的落点依据：`restore()` 按 `files/<相对路径>` 原样搬回游戏目录，
    所以子目录下的条目（如 `AntiCheatExpert/dxgi.dll`）同样完全可还原。
    """
    source = Path(finding.absolute)
    dest = Path(files_dir) / finding.relative
    try:
        ports.files.copy_tree(source, dest)          # ① 先复制一份到备份区
        if ports.files.is_dir(source):
            ports.files.remove_tree(source)           # ② 确认备份成功后才移除原位
        else:
            ports.files.unlink(source)
    except OSError as exc:
        errors.append(f"{finding.relative}: {exc}")
        # 结构化留一份（2026-11-29）：调用方要拿它去查"到底是哪个进程锁着这个文件"，
        # 只从错误字符串里正则抠路径太脆（文件名里可能带冒号/引号）。
        if failed is not None:
            failed.append({"relative": finding.relative, "error": str(exc)})
        _log(log, f"⚠ 处理 {finding.relative} 失败: {exc}")
        return False
    entries.append({**finding.to_dict(), "backup_relative": finding.relative})
    moved.append(finding.to_dict())
    _log(log, f"备份并移走 [{finding.category}] {finding.relative}")
    return True


def restore_system_module(ports: Ports, config: Any, game_dir: Path, relative: str,
                           log: Logger) -> dict[str, Any] | None:
    """proxy 移走后，把**游戏原版**放回游戏目录（只认可信基线）。

    ★ 2026-12-11（用户要求）：本地不再保存任何官方文件副本，唯一来源是**官方 CDN**。
      基线只记指纹（sha256/size），`restore_module` 下载后逐字节校验；
      下载失败就**什么都不补**，并明确告诉用户走官方启动器校验/修复。
    """
    try:
        # ★ 2026-12-06：传**完整相对路径**（CefView/x.dll 之类）。原来只传文件名，
        #   restore_module 会按名字匹配到根目录那条、把文件放到错的位置。
        restored = ports.baseline.restore_module(config, relative, log=log)
    except Exception as exc:  # noqa: BLE001
        restored = {"ok": False, "message": msg("gameclean.baseline_read_failed", error=exc)}
    if restored.get("ok"):
        return {"name": relative, "source": "official_cdn",
                "sha256": restored.get("sha256") or ""}
    _log(log, f"⚠ {relative}: 没有可信的游戏原版基线 —— **不补任何文件**"
              f"（System32 版不是游戏原版）。{restored.get('message') or ''}")
    return None


def backup_and_clean(
    ports: Ports,
    config: Any,
    *,
    log: Logger = None,
    dry_run: bool = False,
    include_plugin_data: bool = True,
    include_user_data: bool = False,
    preserve_enabled_plugins: bool = False,
    restore_modules: bool = True,
    scan: ScanFn | None = None,
) -> dict[str, Any]:
    """先整体备份，再把游戏目录净化成原版状态（只移动，不删除）。

    `scan` 由组合根注入（门面把自己的 `audit` 传进来）：测试按门面属性打桩时，
    这里必须真的走到被替换的那一份。
    """
    run_scan = scan or (lambda cfg, log=None: _scan.audit(
        ports, cfg, log=log, include_user_data=include_user_data))
    report = run_scan(config, log=log)
    if not report.get("game_dir"):
        return {"ok": False,
                "message": report.get("message", msg("common.game_dir_not_found")),
                "moved": [], "backup_dir": ""}
    game_dir = Path(report["game_dir"])
    findings = [Finding.from_dict(item) for item in report["findings"]]
    if not include_plugin_data:
        findings = [f for f in findings if f.category != "plugin_data"]
    if preserve_enabled_plugins and not include_user_data:
        poser_on = bool(getattr(config, "poser_injection", False))
        sbm_on = bool(getattr(config, "secondary_motion_injection", False))
        eff_on = bool(getattr(config, "eff_injection", False))
        findings = [
            f for f in findings
            if not _rules.is_enabled_plugin_generated(
                f.category,
                f.relative,
                poser_enabled=poser_on,
                sbm_enabled=sbm_on,
                eff_enabled=eff_on,
            )
        ]
    if not findings:
        return {"ok": True, "message": msg("gameclean.already_clean"),
                "moved": [], "backup_dir": "", "game_dir": str(game_dir)}

    stamp = ports.environment.now_stamp()
    # ⚠️ 同一秒内连做两次备份不能互相覆盖（第一次的"净化前"状态才是有价值的那份）。
    # 判据收敛到 `fsutil.unique_sibling`（2026-10-04）：项目里"取一个不覆盖的名字"
    # 曾有 4 份各写各的，这里是其中一份。
    root = ports.files.unique_sibling(_paths.backup_root(config) / stamp)
    stamp = root.name
    files_dir = _paths.files_dir(root)
    if dry_run:
        return {
            "ok": True, "dry_run": True, "game_dir": str(game_dir), "backup_dir": str(root),
            "moved": [f.to_dict() for f in findings],
            "message": msg("gameclean.dry_run_plan", count=len(findings)),
        }

    entries: list[dict[str, Any]] = []
    moved: list[dict[str, Any]] = []
    restored_modules: list[dict[str, Any]] = []
    # 补回的并不是游戏原本那一份时（只能从 System32 取），必须让用户看见 ——
    # 只写一行日志的结果是"还原成功"但游戏还是起不来（2026-11-29 现场）。
    system_module_notes: list[str] = []
    # ★ 2026-12-04：本地基线副本已废弃 ⇒ proxy 被移走后**补不回原版**。
    #   这些模块名要往上传：游戏目录缺了系统模块，一键启动必须**中止**（否则必崩）。
    system_module_missing: list[str] = []
    errors: list[str] = []
    failed: list[dict[str, Any]] = []

    # ⚠️⚠️ **先落一份"计划清单"，再动第一个文件**（2026-10-04 修，备份语义）。
    #
    # 原顺序是"逐个搬完 → 最后才写清单"，而 `list_backups()` 只认**带清单**的目录
    # ⇒ 中途断电/进程被杀/写清单失败时，真实的备份就躺在 `files\\` 里**却没人看得见**：
    # `restore()` 会说"没有找到任何游戏目录备份"，而游戏目录已经被切掉一半。
    # 现在：动第一份之前先写 `status="in_progress"` 的清单（哪怕 entries 还是空的），
    # 全部搬完再原子地改成 `status="complete"` —— 任何时刻都能被 `list_backups` 看见。
    manifest_path = _paths.manifest_path(root)
    try:
        ports.files.mkdir(root)
        ports.files.write_json(manifest_path, {
            "stamp": stamp,
            "kind": "clean",
            "status": "in_progress",
            "created_at": int(time.time()),
            "game_dir": str(game_dir),
            "entries": [],
            "restored_modules": [],
            "errors": [],
        })
    except OSError as exc:
        errors.append(f"写清单失败: {exc}")

    # ⚠️ **备份文件（`injector_backup`）要最后搬**（2026-10-09）：它们是"把系统原版放回
    #    游戏目录"的来源（`<name>.bak`）。先搬走它们，`restore_system_module` 就只能退而
    #    从 System32 取 —— 能跑，但用的不是**游戏原本那份**。所以顺序是：
    #    ① 搬走注入物 → ② 用 .bak 把系统原版放回 → ③ 再把 .bak 搬进外部备份区。
    backup_findings = [f for f in findings if f.category == "injector_backup"]
    main_findings = [f for f in findings if f.category != "injector_backup"]

    for finding in main_findings:
        move_finding(ports, finding, files_dir, log, entries, moved, errors, failed)

    # proxy 移走后必须把系统模块补回去，否则游戏会缺 d3dcompiler_47/vulkan-1
    # ⚠️ 2026-11-29 修：**只对真的移走了的那几条**做补回。原来不管移动成没成功都试，
    #    移动失败（WinError 5 = 被进程映射）时还会多报一条
    #    "已移走但无法补回系统原版"——自相矛盾，把真正的占用原因盖住，
    #    用户看到的就成了"还原一直报错"却不知道是谁占着。
    moved_relatives = {str(item.get("relative") or "") for item in moved}
    # ★ 2026-12-04：**同一个文件只还原一次**。审计对同一个 dll 可能判出多条
    #   `loader_proxy`（内容标记一条、尺寸不符再一条）⇒ 原实现会把它还原两遍，
    #   `restored_modules` 里出现重复项（实测「还原游戏本体」后就是两条一样的结果）。
    restored_names: set[str] = set()
    for finding in main_findings:
        if finding.category != "loader_proxy":
            continue
        if finding.relative not in moved_relatives:
            continue
        # ★ 2026-12-06：按**完整相对路径**还原。原来只传文件名 ⇒ CefView 下的文件会被
        #   放回游戏根目录（位置错），而按名字找不到基线时又把它报成"缺系统模块"，
        #   启动链据此中止 → 前端补回 → 又移走，一键启动卡死在循环里。
        relative = finding.relative
        if relative.lower() in restored_names:
            continue
        restored_names.add(relative.lower())
        # restore_modules=False（一键启动前自动净化）时不在后端同步阻塞下载官方原版，
        # 而是直接记进 system_module_missing，交给前端跳「下载」页展示进度并自动跳回续跑。
        module = (
            restore_system_module(ports, config, game_dir, relative, log)
            if restore_modules
            else None
        )
        if module:
            restored_modules.append(module)
            if module.get("source") == "system32":
                # 历史分支：旧实现会从 System32 取一份补回。现在只认基线，正常走不到这里，
                # 但保留判据 —— 万一将来有实现报 `source="system32"`，提示语必须跟着出现。
                system_module_notes.append(
                    f"{relative}: 补回的是 System32 版本，不是游戏原版 —— 游戏目录里原本那份已经没有备份了。"
                    f"请用官方启动器的「校验 / 修复游戏文件」把它换回来，否则游戏仍会在启动约 30 秒后"
                    f"以 STATUS_DLL_NOT_FOUND 退出。"
                )
        elif not dry_run and (_scan.baseline_entry(ports, config, relative) is not None
                              or _rules.may_be_game_bundled(relative)):
            # 2026-10-01 修（⑤c）：proxy 已移走却补不回系统模块 → 游戏目录会缺
            # d3dcompiler_47/vulkan-1（游戏可能起不来），不能只写一行日志还报 ok=True。
            # 2026-12-02：没有可信基线 ⇒ **不补任何文件**（System32 版不是游戏原版）。
            # ⚠️ 这**不算净化失败**（ok 的语义是"这次搬移完成"），但必须让用户看见 ——
            #    记进 `errors` 会让「依赖清空 / 强力修复」整条流程中止，那是过度严格。
            system_module_missing.append(relative)
            system_module_notes.append(
                f"{relative}: 已移走，但本地没有可信的原版副本可补 —— 游戏目录现在缺这个模块。"
                f"打开设置页 →「获取官方基线」→ 点「还原游戏本体」，会把它从官方 CDN 补回来；"
                f"也可以直接用官方启动器的「校验 / 修复游戏文件」。")
        elif not dry_run:
            # ★ 2026-12-06：这个位置原版本来就没有（基线没记录过、也不在游戏自带位置），
            #   移走它不算"缺系统模块"——官方清单里也没有它（例如根目录的 vulkan-1.dll）。
            #   原来一律记 missing，于是重启后启动链当场中止，前端又去官方补，补不回来 → 死循环。
            system_module_notes.append(
                f"{relative}: 原版本来就没有这个文件，已备份移走；不需要从官方补回。")

    # ③ **最后**把游戏目录里遗留的备份文件也搬进外部备份区（用户 2026-10-09：
    #    「在终末地本体清空之后，不要留备份在终末地的文件夹，全部处理到外面」）。
    #    只移动、不删除，照样写进同一份清单 ⇒ `restore()` 会把它们原样搬回，**完全可还原**。
    #    这一步也让"以前用过还原、备份文件留在游戏目录"的老用户，在下次净化时自动被搬到外部。
    for finding in backup_findings:
        move_finding(ports, finding, files_dir, log, entries, moved, errors, failed)

    # 手动还原且 plugin/ 已经彻底搬空时，移除空目录，确保游戏内完全无遗留。
    if include_user_data:
        plugin_dir = game_dir / ports.layout.plugin_dir_name()
        if ports.files.is_dir(plugin_dir) and not ports.files.has_entries(plugin_dir):
            try:
                ports.files.remove_tree(plugin_dir)
            except OSError:
                pass

    manifest = {
        "stamp": stamp,
        # ⚠️ `kind` 是**区分备份用途**的唯一判据（2026-10-04 加）：`restore()` 默认要挑
        # "净化备份（clean）"，不能挑到 `quarantine_injector` 留下的 `ngx-conflict-*`
        # —— 那份里是 OptiScaler 的文件，把它"还原"回游戏目录正是我们要避免的事。
        # 旧备份没有这个字段，`list_backups` 会按目录名/清单内容推断（见那边）。
        "kind": "clean",
        # `complete` = 所有项都已搬完（`restore()` 对 `in_progress` 的清单也照样能用，
        # 它只用 `entries`；这个字段是给 `list_backups` 标"这份可能不完整"用的）。
        "status": "complete",
        "created_at": int(time.time()),
        "game_dir": str(game_dir),
        "entries": entries,
        "restored_modules": restored_modules,
        "errors": errors,
    }
    try:
        # 原子写（2026-10-04）：清单是还原的唯一索引，半截 JSON 等于没有索引。
        ports.files.write_json(manifest_path, manifest)
    except OSError as exc:
        errors.append(f"写清单失败: {exc}")

    return {
        "ok": not errors,
        "game_dir": str(game_dir),
        "backup_dir": str(root),
        "moved": moved,
        "restored_modules": restored_modules,
        "errors": errors,
        # 被占用而没搬走的条目（相对路径 + 错误原文）：调用方据此查持锁进程并点名。
        "failed": failed,
        "system_module_notes": system_module_notes,
        # 缺了哪些系统模块（需要「还原游戏本体」从官方补回；启动链据此中止）
        "system_module_missing": system_module_missing,
        "message": (msg("gameclean.moved_to_backup", count=len(moved), backup_dir=root)
                    + "".join(chr(10) + chr(10) + note for note in system_module_notes)),
    }


def quarantine_injector(
    ports: Ports,
    config: Any,
    *,
    log: Logger = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """把「会截获 NGX 的第三方注入器」（目前已知 = OptiScaler）**备份移走**。

    **为什么是自动处理、而不是弹一句提示**：用户 2026-10-01 原话 ——
    「**不是提示的问题，正常用户不会看日志，需要自动检测处理**」。
    背景：装了 OptiScaler 的机器上，它会把进程里**所有** NGX 调用截走（连游戏自带的
    DLSS 一起），于是 ReShade 的 DLSS5 addon hook 不到
    `NVSDK_NGX_D3D12_EvaluateFeature_C`；而 OptiScaler 自己的 `[DlssNr] Enabled` 默认又是
    `false`（只做超分）→ 面板表现为 `成功NR帧 ≈ 0` + `最新NR NGX结果 0xBAD00001`，
    用户看到的就是"DLSS5 没启动、NR 也是 0"，而日志里那几行他根本不会去看。

    语义与「一键还原游戏本体」一致：**先备份 → 再移走 → proxy 补回系统原版**，
    随时能从 `runtime\\game_backup\\ngx-conflict-<时间戳>\\files\\` 放回去。
    只动"确定是注入器"的文件（OptiScaler 的配置/日志，以及被顶替/带 OptiScaler 特征的 proxy），
    **不碰 Mod 库、不碰游戏本体资源、不碰我们自己的注入**。
    """
    # ⚠️ `prefer_actual=True`（2026-10-04）：这一步**会真的移走文件**，打在错的那份安装上
    #    既没用、又会在另一个安装上留下"被我们动过"的痕迹。以"用户实际在玩的那份"为准。
    game_dir = ports.layout.game_dir(config, prefer_actual=True)
    if game_dir is None:
        return {"ok": False, "changed": False, "moved": [],
                "message": msg("common.game_dir_not_found")}
    try:
        info = ports.layout.optiscaler_present(game_dir)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "changed": False, "moved": [],
                "message": msg("gameclean.detect_failed", error=exc)}
    if not info.get("present"):
        return {"ok": True, "changed": False, "moved": [],
                "message": msg("gameclean.ngx_injector_absent")}

    proxy_names = {name.lower() for name in ports.layout.loader_proxy_modules()}
    plan: list[Path] = []
    for relative in info.get("files") or []:
        path = game_dir / str(relative).replace("\\", "/")
        if ports.files.is_file(path):
            plan.append(path)
    if not plan:
        return {"ok": True, "changed": False, "moved": [],
                "message": msg("gameclean.ngx_injector_gone")}

    stamp = ports.environment.now_stamp()
    # ⚠️ 目录名与清单里的 `stamp` **必须一致**（见下面写清单处），且同秒两次调用不能互相覆盖
    # —— 两条都由 `fsutil.unique_sibling` + `"stamp": root.name` 保证（2026-10-04 修）。
    root = ports.files.unique_sibling(_paths.backup_root(config) / f"ngx-conflict-{stamp}")
    files_dir = _paths.files_dir(root)
    moved: list[dict[str, Any]] = []
    restored: list[dict[str, Any]] = []
    errors: list[str] = []
    for path in plan:
        # ⚠️ **用相对游戏目录的路径**（2026-10-04 修）：原来只取 `path.name`，而
        # `optiscaler_present()` 报的文件可能是 `plugin\\xxx.dll` ⇒ 还原时会被放回
        # **游戏目录根**而不是原位置（位置错 = 第三方注入器回不去、或顶掉别的文件）。
        try:
            relative = path.relative_to(game_dir).as_posix()
        except ValueError:
            relative = path.name
        try:
            size = ports.files.stat_size(path)
            digest = ports.files.sha256(path)
        except OSError as exc:
            errors.append(f"{relative}: {exc}")
            continue
        if not dry_run:
            try:
                ports.files.copy_tree(path, files_dir / relative)   # ① 先备份
                ports.files.unlink(path)                            # ② 确认备份后才移走
            except OSError as exc:
                errors.append(f"{relative}: {exc}")
                _log(log, f"⚠ 移走 {relative} 失败: {exc}")
                continue
        moved.append({"relative": relative, "size": size, "sha256": digest})
        _log(log, f"已备份并移走第三方 NGX 注入器文件: {relative}（{size:,} B）")
        # proxy 被移走后要把系统原版补回，否则游戏可能找不到这个模块
        if path.name.lower() in proxy_names and not dry_run:
            module = restore_system_module(ports, config, game_dir, relative, log)
            if module:
                restored.append(module)

    if not dry_run and moved:
        try:
            ports.files.mkdir(root)
            ports.files.write_text(_paths.manifest_path(root), json.dumps({
                # ⚠️ 用**目录名**（不是时间戳的原值）：`fsutil.unique_sibling` 可能给它
                # 加上 `-1` 后缀，清单里必须跟着变，否则"按 stamp 还原"取错份。
                "stamp": root.name,
                "kind": NGX_CONFLICT_KIND,
                "created_at": int(time.time()),
                "reason": msg("gameclean.ngx_conflict_reason"),
                "game_dir": str(game_dir),
                "entries": moved,
                "restored_modules": restored,
                "errors": errors,
            }, ensure_ascii=False, indent=2) + "\n", newline="\n")
        except OSError as exc:
            errors.append(f"写清单失败: {exc}")

    names = "、".join(item["relative"] for item in moved)
    return {
        "ok": not errors,
        "changed": bool(moved),
        "moved": moved,
        "restored": restored,
        "errors": errors,
        "backup_dir": str(root) if moved and not dry_run else "",
        "message": (msg("gameclean.ngx_injector_moved", names=names, backup_dir=root)
                    if moved else msg("gameclean.ngx_injector_nothing")),
    }
