# SPDX-License-Identifier: AGPL-3.0-only
"""Streamline 运行库：**下载**（只取 9 个 dll）+ **写进游戏目录**（先备份、可一键还原）。

两条动作分开写、各有各的红线：

* `ensure_streamline` 只负责把运行库取到 `runtime\\streamline\\`，
  **绝不在一键启动里无条件下 263 MB**（判据见函数 docstring）；
* `deploy_streamline_libs` 负责写进游戏目录，**必须先备份**（用户原话：
  「备份要接进 mod 管理器，一键还原能直接还原」）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from ...builtin import constants as _kd
from ...config import AppConfig
from ...messages import msg

from . import catalog as _catalog
from . import plan as _plan
from . import ports as _ports

# ⚠️⚠️ **Streamline 不在「一键启动」里自动下载**（2026-10-07 用户现场：启动花了 129 秒）。
#
# 实测时间线（本机）：
#   第一次 00:01:19 启动流程开始 → 00:03:28 完成 = **129 秒**（在下 263 MB 的 SDK）
#   第二次 00:05:26 启动流程开始 → 00:05:38 完成 = **12 秒**（已下好）
#   差的 117 秒全是那次下载，而界面上**看不到任何进度** ⇒ 用户感受是「XXMI 拉不起来、搞了很久」。
#
# 这与用户定过的两条规矩直接冲突：
#   ①「**自动更新依赖**」开关必须真的拦住下载（`skip_online_check` 的语义）；
#   ② 不该在启动流程里**静默**等几十/几百 MB（他 2026-10-03 就抱怨过"卡了十几分钟、日志停在 checking"）。
# ⇒ 所以：**它只在依赖页手动点「一键更新全部组件」时下载**（`force=True`），
#   一键启动遇到"本地没有"只报一条 `update_available`（前端可引导去依赖页），不下载。


def ensure_streamline(
    ports: _ports.Ports,
    config: AppConfig,
    progress: _ports.Progress = None,
    byte_progress: _ports.ByteProgress = None,
    log: Callable[[str], None] | None = None,
    *,
    force: bool = False,
    check_only: bool = False,
) -> _catalog.BuiltinResult:
    """下载 Streamline SDK，**只取 `bin\\x64` 里那几个运行库**（不落地 263 MB 的完整 SDK）。

    产物落 `<数据根>/runtime/streamline/`；真正写进游戏目录由
    `deploy_streamline_libs()` 负责（**先备份、可一键还原**）。

    ⚠️⚠️ **绝不在一键启动里无条件下载 263 MB**（2026-10-07 用户现场：启动花了 129 秒、界面毫无进度）。
    规则：
      * `force=True`（依赖页点「一键更新全部组件」）⇒ 真的下载；
      * **★ 判据命中 ⇒ 也真的下载**（见下面 `manifest_broken` 那段）——
        游戏自带的 Streamline 太旧时，游戏会在启动阶段反复报
        `ota.cpp:329[parseServerManifest] Unexpected line in manifest file`；
        **换成随包的 2.14.1 后该报错消失**（同机实测：旧版那份日志 10 条、换后 0 条）。
        这属于"按判据修故障"，不是"静默下大包"，所以放行。
      * 一键启动（`force=False`）且本地没有、**判据也没命中** ⇒ 返回 `update_available`
        （带远端版本号，前端可引导去依赖页），**一个字节都不下**；
      * 本地已有 ⇒ 照旧走 `skip_online_check`（自动更新关着就一次网络都不发）。
    """
    if ports.launcher.is_lite():
        return _catalog.BuiltinResult(_kd.STREAMLINE_KEY, "skipped",
                                      msg("builtin.streamline_lite_skipped"), "", "")
    key = _kd.STREAMLINE_KEY
    target = Path(config.runtime_path) / "streamline"
    core = target / "nvngx_dlssg.dll"
    marker = ports.files.read_marker(target)
    if progress:
        progress(0, 3, key, "checking")

    # ★ 判据：游戏 `Player.log` 里出现"Streamline 读不懂 server manifest"⇒ 游戏自带的太旧
    repair_reason = ""
    if not force:
        try:
            repair_reason = ports.crashwatch.manifest_broken(config)
        except Exception:  # noqa: BLE001 —— 判据异常不影响主流程
            repair_reason = ""
        if repair_reason:
            # ⚠️ 这里**没有** `_log()` 这个辅助（别的模块有）；日志是调用方传进来的
            #    `log` 回调。这里用调用方那份，保持与文件内其它处一致。
            if log:
                log("游戏自带 Streamline 太旧（" + repair_reason.split("——")[0].strip()
                    + "）⇒ 本次装随包运行库来修")
            force = True

    if ports.files.is_file(core):
        skipped = _catalog.skip_online_check(
            ports, config, key, marker, target, marker.get("version") or "",
            progress, 2, force=force)
        if skipped is not None:
            return skipped
    elif not force:
        # ★ 本地没有 + 不是用户主动要求 ⇒ **只报"可以装"，不下载**（263 MB 不能静默下）
        if progress:
            progress(3, 3, key, "update_available")
        return _catalog.BuiltinResult(
            key, "update_available",
            msg("builtin.streamline_needs_download"),
            "", str(target))
    # ★ 离线优先（2026-10-12）：离线依赖包里放的是"只含 9 个 dll"的小包（≈11 MB，上游 SDK
    #   本体 263 MB 进包会把离线包撑到 600 MB），所以这里既认本地路径、也认扁平结构（见下）。
    offline_entry = ports.offline.entry_for(config, key)
    offline_source = ports.offline.find_asset(config,
                                              str((offline_entry or {}).get("asset") or ""))
    if offline_source is not None:
        url = str(offline_source)
        asset_name = Path(url).name
        version = str((offline_entry or {}).get("version") or "")
        digest = ""
        ports.launcher.note(config, f"Streamline：使用离线依赖包里的 {asset_name}（不联网）")
    else:
        url, version, asset_name, digest = ports.upstream.streamline_asset()
    if ports.files.is_file(core) and marker.get("version") == version:
        if progress:
            progress(3, 3, key, "up_to_date")
        return _catalog.BuiltinResult(key, "up_to_date", "already current", version, str(target))
    if check_only:
        return _catalog.BuiltinResult(key, "pending_download", asset_name, version, str(target))

    with ports.files.temporary("mc-streamline-") as tmp:
        if ports.files.is_file(url):
            # ★ 离线依赖包：一个请求都不发（包里那份是"只含 9 个 dll"的小包）
            archive = Path(url)
            if log:
                log(f"使用离线依赖包：{asset_name}"
                    f"（{ports.files.file_size(archive) / 1048576:.1f} MB，跳过下载）")
        else:
            archive = ports.archives.fetch(
                url,
                Path(tmp) / asset_name,
                chunk_callback=(lambda received, expected: byte_progress(
                    1, 3, key, received, expected)) if byte_progress else None,
                expected_sha256=digest,
                log=log,
            )
        assert isinstance(archive, Path)
        staging = Path(tmp) / "unpacked"
        ports.archives.extract_archive(archive, staging)
        # ★ **只取 `bin\\x64` 下那几个**（SDK 里还有 include/lib/samples，全不要）
        picked = _plan.streamline_members(ports, staging, _kd.STREAMLINE_WANTED)
        if not picked:
            raise RuntimeError(msg("builtin.streamline_no_libs_in_archive",
                                   asset=asset_name))
        for item in picked:
            ports.files.write_bytes_atomic(target / Path(item).name,
                                           ports.files.read_bytes(item))
        names = sorted(Path(item).name for item in picked)
    ports.files.write_marker(target, {
        "version": version, "asset": asset_name, "source": _kd.STREAMLINE_REPO,
        "files": names,
    })
    if progress:
        progress(3, 3, key, "installed")
    return _catalog.BuiltinResult(key, "installed", f"已取 {len(names)} 个运行库", version, str(target))


def deploy_streamline_libs(
    ports: _ports.Ports,
    config: AppConfig,
    *,
    log: Callable[[str], None] | None = None,
    dry_run: bool = False,
) -> dict:
    """把 `runtime\\streamline\\` 里的运行库**写进游戏目录**（2026-10-06 用户拍板的全套替换）。

    **为什么必须备份、而且必须接进管理器**（用户原话：「**备份要接进 mod 管理器，
    一键还原能直接还原**」）：上游 README 明确警告，Streamline 与 NVIDIA 的运行库
    **版本不匹配**会「missing capabilities, startup failures, severe slowdowns, or mislinks」
    —— 也就是说这一步**有可能把帧生成搞坏**，而游戏目录里的原版是**唯一**能退回的东西。
    所以先调 `game_clean.backup_files()`：备份落 `runtime\\game_backup\\<时间戳>\\` 并写清单
    ⇒ 依赖页/还原入口能列出它、点一下就能还原（走的是与净化同一套 `restore()`）。

    幂等：内容与源**完全一致**的文件不动（避免每次启动都重写一遍几 MB 的 DLL）。
    """
    source_dir = Path(config.runtime_path) / "streamline"
    missing = [name for name in _kd.STREAMLINE_WANTED
               if not ports.files.is_file(source_dir / name)]
    if missing:
        return {"ok": False, "deployed": [], "skipped": [], "backup_stamp": "",
                "message": msg("builtin.streamline_missing_libs",
                               names=", ".join(missing[:3]))}

    try:
        game_dir = Path(ports.game.detect_game_dir(config) or "")
    except Exception:  # noqa: BLE001
        game_dir = Path("")
    if not game_dir or not ports.files.is_dir(game_dir):
        return {"ok": False, "deployed": [], "skipped": [], "backup_stamp": "",
                "message": msg("builtin.game_dir_missing")}

    # ① 先算"哪些真的需要换"（内容一致的不动）
    to_replace: list[str] = []
    for name in _kd.STREAMLINE_WANTED:
        source = source_dir / name
        target = game_dir / name
        if ports.files.is_file(target) and ports.files.same_content(source, target):
            continue
        to_replace.append(name)
    if not to_replace:
        return {"ok": True, "deployed": [], "skipped": list(_kd.STREAMLINE_WANTED),
                "backup_stamp": "", "game_dir": str(game_dir),
                "message": msg("builtin.streamline_already_current")}

    if dry_run:
        return {"ok": True, "dry_run": True, "deployed": [], "would_replace": to_replace,
                "skipped": [], "backup_stamp": "", "game_dir": str(game_dir),
                "message": msg("builtin.streamline_would_replace", count=len(to_replace))}

    # ② **先备份原版**（走管理器统一的备份机制 ⇒ 一键还原能还原）
    backup = ports.game.backup_files(
        config, game_dir, to_replace, kind="libs",
        note="Streamline 运行库替换前的游戏原版", log=log)
    backup_stamp = str(backup.get("stamp") or "")

    # ③ 备份真的落盘了才动手（备份语义红线：**确认可还原才覆盖**）
    backed = {str(e.get("relative")) for e in (backup.get("entries") or [])}
    if not backup.get("ok") and not backed:
        return {"ok": False, "deployed": [], "skipped": [], "backup_stamp": backup_stamp,
                "game_dir": str(game_dir),
                "message": msg("builtin.streamline_backup_failed",
                               error=backup.get("message"))}

    deployed: list[str] = []
    errors: list[str] = []
    for name in to_replace:
        target = game_dir / name
        # 原本不存在这个文件（游戏目录里没有）⇒ 没什么可备份的，直接放
        if ports.files.is_file(target) and name not in backed:
            errors.append(f"{name}: 备份里没有它，跳过替换（避免不可还原）")
            continue
        try:
            ports.files.write_bytes_atomic(target, ports.files.read_bytes(source_dir / name))
            deployed.append(name)
            if log:
                log(f"已替换游戏目录运行库 {name}")
        except OSError as exc:
            errors.append(f"{name}: {exc}")

    return {
        "ok": not errors,
        "deployed": deployed,
        "skipped": [n for n in _kd.STREAMLINE_WANTED if n not in to_replace],
        "errors": errors,
        "backup_stamp": backup_stamp,
        "backup_dir": backup.get("backup_dir", ""),
        "game_dir": str(game_dir),
        "message": (msg("builtin.streamline_deployed", count=len(deployed))
                    if deployed else msg("builtin.streamline_nothing_replaced")),
    }