# SPDX-License-Identifier: AGPL-3.0-only
"""四个内置安装器：**XXMI / XXMI-Libs / EFMI / Poser**（判断 + 调用端口，不碰 IO）。

每个安装器的骨架都一样（这条骨架就是 2026-10-03 / 2026-11-28 两次用户现场定下来的）：

    本地没有 + 不是显式更新 ⇒ 只报 update_available（绝不在一键启动里下）
    本地已就位 + 自动更新关着 ⇒ 一次网络都不发（skip_online_check）
    走到下载 ⇒ 离线包优先 → 查上游 → 取包 → 逐文件原子替换 → 写 marker

⚠️ 写回配置的规则（两档，别混）：
  * `xxmi_launcher`：只在"这字段还是我们自动填的"时做 —— 用户自己指定了外部那份就
    **不许覆盖**（issue #4）；
  * `staging_mods_dir`：**永远对齐到"本次生效那个 EFMI"的 `Mods`**（判据只在
    `usecases/config/staging.py`）。它是 EFMI 的 Mod 根，不是用户偏好 ——
    内置/外部只能二选一，混着用就是"Mod 铺了一处、游戏读另一处"（2026-12-13 现场）。
"""
from __future__ import annotations

from typing import Callable

from ...builtin import constants as _kd
from ...config import AppConfig
from ...messages import msg

from ..config import staging as _uc_staging
from . import catalog as _catalog
from . import plan as _plan
from . import ports as _ports


def ensure_xxmi(
    ports: _ports.Ports,
    config: AppConfig,
    progress: _ports.Progress = None,
    byte_progress: _ports.ByteProgress = None,
    log: Callable[[str], None] | None = None,
    *,
    force: bool = False,
    check_only: bool = False,
) -> _catalog.BuiltinResult:
    # ★ 更新目标 = **用户指向的那份**（`xxmi_launcher` 指到哪就更新哪；留空/内置才用副本）
    root, external = _catalog.xxmi_target_root(ports, config)
    existing = ports.targets.find_xxmi_exe(root)
    marker = ports.files.read_marker(root)
    if progress and check_only:
        progress(0, 3, "XXMI", "checking")
    # ★ 本地根本没有 ⇒ 只报告、不下载（2026-11-28：一键启动会自己下 58 MB 的 XXMI，
    #   界面停在"正在启动…"看着像卡死）。下载归「下载」页，见 `needs_download`。
    if existing is None and not force:
        return _catalog.needs_download(
            ports, config, "XXMI", "XXMI Launcher.exe 不存在", root, progress, 0)
    # 关着自动更新 + 本地就位 ⇒ 不联网（2026-10-03：这是"一键启动 62 秒"的第一层原因）
    if existing is not None:
        skipped = _catalog.skip_online_check(
            ports, config, "XXMI", marker, existing, marker.get("version") or "",
            progress, 0, force=force)
        if skipped is not None:
            return skipped
    url, version, asset_name, digest = _plan.resolve_builtin_asset(
        ports, config, "XXMI", _kd.XXMI_REPO, _kd.XXMI_ASSET_PATTERN)
    installed_ver = str(marker.get("version") or "")
    if existing and (installed_ver == version
                     or _plan.is_offline_downgrade(ports, config, "XXMI", installed_ver, version)):
        if progress:
            progress(1, 3, "XXMI", "up_to_date")
        note = (msg("builtin.offline_older_kept", current=installed_ver, offline=version)
                if installed_ver != version else "already current")
        return _catalog.BuiltinResult("XXMI", "up_to_date", note, installed_ver, str(existing))
    # 走到这里只有两种情形：**本地根本没有**（必须下载，否则没法用），或者用户显式点了
    # 「一键更新全部组件」（`force=True`）/ 开着「自动更新依赖」—— 都要真的下。
    # 「关着开关、本地旧版」那条路已经在 `skip_online_check` 里提前返回了。
    if check_only:
        return _catalog.BuiltinResult("XXMI", "pending_download", asset_name, version, str(root))
    if external:
        ports.launcher.note(config, f"XXMI：更新目标是**你正在用的那份** —— {root}")
        if ports.processes.launcher_running():
            raise RuntimeError(msg("builtin.xxmi_running"))
    ports.launcher.note(config, f"XXMI：最新版 {version}，准备下载 {asset_name}")
    # 用户自己的 `XXMI Launcher Config.json` 先读进内存，解压完原样写回
    saved_user_files = (ports.files.snapshot_files(root, _kd.XXMI_USER_FILES)
                        if external else {})
    ports.archives.install_archive(
        url, asset_name, root, byte_progress, 1, 3, "XXMI",
        expected_sha256=digest, log=lambda m: ports.launcher.note(config, m))
    if saved_user_files:
        kept = ports.files.restore_files(root, saved_user_files)
        if kept:
            ports.launcher.note(config, "已保留你自己的 " + "、".join(kept)
                                + "（更新包里的出厂默认配置没有覆盖它）")
    exe = ports.targets.find_xxmi_exe(root)
    if exe is None:
        raise RuntimeError("XXMI Launcher.exe was not found after extraction")
    # 只往"我们自动填的内置路径"上写回；用户明确指定了外部 XXMI 就**不许覆盖**
    # （issue #4：他改好的 `F:\\XXMI Launcher` 会在内置组件更新后被改回内置，表现为
    #  "设置自己变回去了"，而他要用的正是自己那份）。内置那份照旧装好、依赖页可见，
    #  只是不再劫持 `xxmi_launcher`。
    if _catalog.points_at_builtin(config, config.xxmi_launcher):
        config.xxmi_launcher = config.store_path(exe)
        config.save()
    ports.files.write_marker(root, {"version": version, "asset": asset_name, "source": _kd.XXMI_REPO})
    if progress:
        progress(1, 3, "XXMI", "installed")
    return _catalog.BuiltinResult("XXMI", "installed", "installed", version, str(exe))


def ensure_xxmi_libs(
    ports: _ports.Ports,
    config: AppConfig,
    progress: _ports.Progress = None,
    byte_progress: _ports.ByteProgress = None,
    log: Callable[[str], None] | None = None,
    *,
    force: bool = False,
    check_only: bool = False,
) -> _catalog.BuiltinResult:
    # 跟随用户指向的那份 XXMI（与 `ensure_xxmi` 同一判据）
    root, _external = _catalog.xxmi_target_root(ports, config)
    target = root / "Resources" / "Packages" / "XXMI"
    d3d11 = target / "d3d11.dll"
    marker = ports.files.read_marker(target)
    if progress and check_only:
        progress(0, 3, "XXMI-Libs", "checking")
    # ★ 同一口径（2026-11-28）：启动流程不下载，只报告
    if not ports.files.is_file(d3d11) and not force:
        return _catalog.needs_download(ports, config, "XXMI-Libs",
                                       "Resources/Packages/XXMI/d3d11.dll 不存在",
                                       target, progress, 1)
    if ports.files.is_file(d3d11):
        skipped = _catalog.skip_online_check(
            ports, config, "XXMI-Libs", marker, target, marker.get("version") or "",
            progress, 1, force=force)
        if skipped is not None:
            return skipped
    # ★ 离线优先（2026-10-12）：这条链路原先**整个都要联网**（查 release 拿 zip 名与版本、
    #   再单独下一个 `Manifest.json`），连不上 GitHub 的机器根本走不通。离线包里
    #   同时带着那个 `Manifest.json`，所以两条路都保留。
    manifest_local = None
    manifest_digest = ""
    manifest_url = ""
    offline = ports.offline.resolve_offline(config, "XXMI-Libs")
    if offline is not None:
        archive_url, version, zip_name, zip_digest = offline
        manifest_local = ports.offline.find_asset(config, _kd.XXMI_LIBS_MANIFEST)
        if manifest_local is None:
            raise RuntimeError(msg("builtin.offline_missing_manifest"))
        manifest_entry = ports.offline.entry_for(config, "XXMI-Libs-Manifest") or {}
        want_manifest_sha = str(manifest_entry.get("sha256") or "").lower()
        if want_manifest_sha:
            got_manifest_sha = str(ports.files.sha256_file(manifest_local) or "").lower()
            if got_manifest_sha != want_manifest_sha:
                raise RuntimeError("离线包里的 XXMI-Libs Manifest.json 哈希校验失败（清单与文件不符）")
        ports.launcher.note(config, f"XXMI-Libs：使用离线依赖包里的 {zip_name}（不联网）")
    else:
        release = ports.upstream.release_info(_kd.XXMI_LIBS_REPO)
        version = str(release.get("tag_name") or "")
        zip_name, archive_url, zip_digest = _plan.xxmi_libs_zip(ports, release)
        manifest_url, manifest_digest = _plan.manifest_asset(ports, release)
    # 同版本也要核对随包 Manifest.json 的版本：旧离线包曾把上一代的 Manifest.json 和
    # 新 DLL 拼在一起，XXMI Launcher 启动时报「3dmloader.dll 签名无效 / 软件包已损坏」。
    manifest_ok = False
    try:
        import json as _json

        data = _json.loads(ports.files.read_text(target / _kd.XXMI_LIBS_MANIFEST))
        manifest_ok = (str((data or {}).get("version") or "").lstrip("vV")
                       == str(version or "").lstrip("vV"))
    except Exception:  # noqa: BLE001
        manifest_ok = False
    installed_libs_ver = str(marker.get("version") or "")
    if (ports.files.is_file(d3d11) and manifest_ok
            and (installed_libs_ver == version
                 or (offline is not None and bool(installed_libs_ver)
                     and _plan.version_tuple(installed_libs_ver) > _plan.version_tuple(version)))):
        if progress:
            progress(2, 3, "XXMI-Libs", "up_to_date")
        note = (msg("builtin.offline_older_kept", current=installed_libs_ver, offline=version)
                if installed_libs_ver != version else "already current")
        return _catalog.BuiltinResult("XXMI-Libs", "up_to_date", note,
                                      installed_libs_ver, str(target))
    if check_only:
        return _catalog.BuiltinResult("XXMI-Libs", "pending_download", zip_name, version, str(target))
    ports.archives.install_archive(archive_url, zip_name, target, byte_progress, 2, 3,
                                   "XXMI-Libs", expected_sha256=zip_digest, log=log)
    if manifest_local is not None:
        ports.files.write_bytes_atomic(target / _kd.XXMI_LIBS_MANIFEST,
                                       ports.files.read_bytes(manifest_local))
    else:
        ports.files.write_bytes_atomic(target / _kd.XXMI_LIBS_MANIFEST,
                                       ports.archives.fetch_bytes(
                                           manifest_url, expected_sha256=manifest_digest))
    ports.files.write_marker(target, {"version": version, "asset": zip_name,
                                      "source": _kd.XXMI_LIBS_REPO})
    if progress:
        progress(2, 3, "XXMI-Libs", "installed")
    return _catalog.BuiltinResult("XXMI-Libs", "installed", "installed", version, str(target))


def ensure_efmi(
    ports: _ports.Ports,
    config: AppConfig,
    progress: _ports.Progress = None,
    byte_progress: _ports.ByteProgress = None,
    log: Callable[[str], None] | None = None,
    *,
    force: bool = False,
    check_only: bool = False,
) -> _catalog.BuiltinResult:
    xxmi_root, external = _catalog.xxmi_target_root(ports, config)
    xxmi_exe = ports.targets.find_xxmi_exe(xxmi_root)
    if xxmi_exe is None and not check_only:
        ensure_xxmi(ports, config, progress, byte_progress, log=log, force=force)
        xxmi_root, external = _catalog.xxmi_target_root(ports, config)
    # EFMI 的落点 = **他实际在用的那个目录**（XXMI 配置里的 `importer_folder`）；
    # 拿不准就退回 `<XXMI 根>\\EFMI`（见 `efmi_target_root`）。
    target = _catalog.efmi_target_root(ports, config, xxmi_root, external=external)
    core_ini = target / "Core" / "EFMI" / "main.ini"
    marker = ports.files.read_marker(target)
    if progress and check_only:
        progress(0, 3, "EFMI", "checking")
    # ★ 同一口径（2026-11-28）：启动流程不下载，只报告
    if not ports.files.is_file(core_ini) and not force:
        return _catalog.needs_download(ports, config, "EFMI", "Core/EFMI/main.ini 不存在",
                                       target, progress, 2)
    if ports.files.is_file(core_ini):
        skipped = _catalog.skip_online_check(
            ports, config, "EFMI", marker, target, marker.get("version") or "",
            progress, 2, force=force)
        if skipped is not None:
            return skipped
    url, version, asset_name, digest = _plan.resolve_builtin_asset(
        ports, config, "EFMI", _kd.EFMI_REPO, _kd.EFMI_ASSET_PATTERN)
    installed_efmi_ver = str(marker.get("version") or "")
    if ports.files.is_file(core_ini) and (
        installed_efmi_ver == version
        or _plan.is_offline_downgrade(ports, config, "EFMI", installed_efmi_ver, version)
    ):
        if progress:
            progress(3, 3, "EFMI", "up_to_date")
        note = (msg("builtin.offline_older_kept", current=installed_efmi_ver, offline=version)
                if installed_efmi_ver != version else "already current")
        return _catalog.BuiltinResult("EFMI", "up_to_date", note, installed_efmi_ver, str(target))
    if check_only:
        return _catalog.BuiltinResult("EFMI", "pending_download", asset_name, version, str(target))
    ports.archives.install_archive(url, asset_name, target, byte_progress, 3, 3, "EFMI",
                                   expected_sha256=digest, log=log)
    ports.files.write_marker(target, {"version": version, "asset": asset_name,
                                      "source": _kd.EFMI_REPO})
    # ★ 2026-12-13：**中转目录跟着"生效 EFMI"对齐，方向双向、判据只一处**
    #   （`usecases/config/staging.py`）。这里以前是"只有值是内置默认时才改"，而且
    #   排在 `skip_online_check` 提前返回**之后** —— EFMI 已是最新时永远走不到，
    #   于是"开内置后中转还钉在外部 EFMI 的 Mods"能一路留到启动
    #   （诊断包 capture-20261209-180815）。现在装在哪个 EFMI 上，就对齐到哪个。
    aligned = _uc_staging.align_staging(ports, config)
    if aligned.get("changed"):
        config.save()
        if log:
            log(str(aligned.get("message") or ""))
    if progress:
        progress(3, 3, "EFMI", "installed")
    return _catalog.BuiltinResult("EFMI", "installed", "installed", version, str(target))


def ensure_poser(
    ports: _ports.Ports,
    config: AppConfig,
    progress: _ports.Progress = None,
    byte_progress: _ports.ByteProgress = None,
    log: Callable[[str], None] | None = None,
    *,
    force: bool = False,
    check_only: bool = False,
) -> _catalog.BuiltinResult:
    """下载/更新 Endfield Poser 安装包（**只落到数据目录，绝不碰游戏目录**）。
    包解压到 `<主路径>/runtime/poser`；把 proxy 与 `plugin\\poser.dll` 装进游戏目录
    由**上游自己的安装向导**完成（见 `poser.ensure_injection()`）——这是刻意的：
    向导自带 PE 校验、原子写、失败回滚和安装记录。

    上游目前**只发预发布版**，所以这里必须 `include_prerelease=True`
    （`/releases/latest` 会跳过预发布，用它永远查不到 Poser）。
    """
    # ⚠️ **尊重开关**（2026-10-03 用户实测：「poser 好像关了会自己打开」）。
    # `ensure_all()` 的 steps 里 Poser 是无条件的一项，于是每次一键启动都会把它装回来 ——
    # 用户关掉开关后，下一次启动又被自动打开（他会觉得"开关没用"）。
    # 关掉时直接返回 `skipped`（这是 `ensure_all` 认的成功状态之一）：
    # 既不下载也不安装，也**不动已经装好的那份**（想再开还能开）。
    if not force and not getattr(config, "poser_injection", True):
        return _catalog.BuiltinResult(
            "Poser", "skipped", "用户已关闭「摆姿 / MMD 播放」开关", "", str(config.poser_path)
        )
    root = config.poser_path
    marker = ports.files.read_marker(root)
    present = (ports.files.is_file(root / "plugin" / "poser.dll")
               or ports.files.is_file(root / "poser.dll"))
    # ★ 同一口径（2026-11-28）：启动流程不下载，只报告
    if not present and not force:
        return _catalog.needs_download(ports, config, "Poser", "plugin/poser.dll 不存在",
                                       root, progress, 2)
    # ⚠️ **这条就是"一键启动慢 54 秒"的根**（2026-10-03 用户实测）：上游发了 0.5.2，
    # 而他关着「自动更新依赖」，这里却**照样在启动流程里静默下载整个安装包**
    # （日志：`23:37:05 builtin Poser: start` → `23:37:59 builtin Poser: installed`）。
    # 本地已就位就一个请求都不发；要查新版去依赖页，要真更新用 `force=True`（依赖页那个按钮）。
    if present:
        skipped = _catalog.skip_online_check(
            ports, config, "Poser", marker, root, marker.get("version") or "",
            progress, 2, force=force)
        if skipped is not None:
            return skipped
    url, version, asset_name, digest = _plan.resolve_builtin_asset(
        ports, config, "Poser", _kd.POSER_REPO, _kd.POSER_ASSET_PATTERN,
        include_prerelease=True,
    )
    # 同一版本已经在位 ⇒ 即使 force=True（用户点「一键更新」）也不再重下整个安装包；
    # force 只负责绕开「开关关着 / 启动时不联网」那两道守卫，不等于「同一版本也重装」。
    installed_poser_ver = str(marker.get("version") or "")
    if present and (
        installed_poser_ver.lstrip("vV") == str(version or "").lstrip("vV")
        or _plan.is_offline_downgrade(ports, config, "Poser", installed_poser_ver, version)
    ):
        note = (msg("builtin.offline_older_kept", current=installed_poser_ver, offline=version)
                if installed_poser_ver.lstrip("vV") != str(version or "").lstrip("vV")
                else "already current")
        return _catalog.BuiltinResult("Poser", "up_to_date", note, installed_poser_ver, str(root))
    if check_only:
        return _catalog.BuiltinResult("Poser", "pending_download", asset_name, version, str(root))
    ports.archives.install_archive(url, asset_name, root, byte_progress, 1, 1, "Poser",
                                   expected_sha256=digest, log=log)
    if not (ports.files.is_file(root / "plugin" / "poser.dll")
            or ports.files.is_file(root / "poser.dll")):
        raise RuntimeError(msg("builtin.poser_dll_missing"))
    ports.files.write_marker(root, {
        "version": version, "asset": asset_name, "source": _kd.POSER_REPO,
        "prerelease": True, "license": "AGPL-3.0",
    })
    return _catalog.BuiltinResult("Poser", "installed", "installed", version, str(root))


def ensure_eff(
    ports: _ports.Ports,
    config: AppConfig,
    progress: _ports.Progress = None,
    byte_progress: _ports.ByteProgress = None,
    log: Callable[[str], None] | None = None,
    *,
    force: bool = False,
    check_only: bool = False,
) -> _catalog.BuiltinResult:
    """下载/更新 EFF（Endfield Framework）安装包（只落到数据目录，绝不碰游戏目录）。"""
    if not force and not getattr(config, "eff_injection", True):
        return _catalog.BuiltinResult(
            "EFF", "skipped", "用户已关闭「EFF 资源替换框架」开关", "", str(config.eff_path)
        )
    root = config.eff_path
    marker = ports.files.read_marker(root)
    present = (ports.files.is_file(root / "plugin" / "eff.dll")
               or ports.files.is_file(root / "eff.dll"))
    if not present and not force:
        if ports.offline.resolve_offline(config, "EFF") is None:
            return _catalog.needs_download(ports, config, "EFF", "plugin/eff.dll 不存在",
                                           root, progress, 2)
    if present:
        skipped = _catalog.skip_online_check(
            ports, config, "EFF", marker, root, marker.get("version") or "",
            progress, 2, force=force)
        if skipped is not None:
            return skipped
    url, version, asset_name, digest = _plan.resolve_builtin_asset(
        ports, config, "EFF", _kd.EFF_REPO, _kd.EFF_ASSET_PATTERN,
        include_prerelease=False,
    )
    installed_eff_ver = str(marker.get("version") or "")
    if present and (
        installed_eff_ver.lstrip("vV") == str(version or "").lstrip("vV")
        or _plan.is_offline_downgrade(ports, config, "EFF", installed_eff_ver, version)
    ):
        note = (msg("builtin.offline_older_kept", current=installed_eff_ver, offline=version)
                if installed_eff_ver.lstrip("vV") != str(version or "").lstrip("vV")
                else "already current")
        return _catalog.BuiltinResult("EFF", "up_to_date", note, installed_eff_ver, str(root))
    if check_only:
        return _catalog.BuiltinResult("EFF", "pending_download", asset_name, version, str(root))
    ports.archives.install_archive(url, asset_name, root, byte_progress, 1, 1, "EFF",
                                   expected_sha256=digest, log=log)
    if not (ports.files.is_file(root / "plugin" / "eff.dll")
            or ports.files.is_file(root / "eff.dll")):
        raise RuntimeError(msg("builtin.eff_dll_missing"))
    ports.files.write_marker(root, {
        "version": version, "asset": asset_name, "source": _kd.EFF_REPO,
        "prerelease": False, "license": "AGPL-3.0",
    })
    return _catalog.BuiltinResult("EFF", "installed", "installed", version, str(root))
