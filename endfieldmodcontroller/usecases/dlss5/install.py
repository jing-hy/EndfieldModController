# SPDX-License-Identifier: AGPL-3.0-only
"""安装用例：**要不要装、按什么顺序装**（顺序只写在这一个文件里）。

每个安装器的顺序都是同一条：查离线/上游 → 已是最新就退出 → 下载或取离线包 →
解包挑成员 → 校验 → 原子替换（旧文件备份）→ 记 marker。差别只在"挑什么、怎么校验"。

⚠️ 异常口径：拆包前 catch 的是 `(urllib.error.URLError, OSError, zipfile.BadZipFile)`；
`URLError ⊂ OSError`、接口层把 `BadZipFile` 翻译成 `ArchiveError(OSError)`，
所以这里一律 `except OSError` 即可，**判据不变**（与 `usecases/net` 同一处理）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...config import AppConfig
from ...dlss5 import constants as _kd
from ...messages import msg

from . import catalog as _catalog
from . import plan as _plan
from . import ports as _ports
from . import state as _state

Logger = Callable[[str], None] | None


def _log(log: Logger, message: str) -> None:
    if log:
        log(message)


def install_reshade_base(ports: _ports.Ports, config: AppConfig, *, version: str = "",
                         log: Logger = None, force: bool = False) -> dict[str, Any]:
    target = config.dlss5_dll_path
    # ★ 离线优先（2026-10-12）：连不上 reshade.me / GitHub 的机器用离线依赖包里的安装器，
    #   版本号也从离线索引取 —— 否则下面第一句"查最新版本"就会失败。
    offline = ports.sources.resolve_offline(config, "ReShade")
    if offline is not None:
        latest = offline[1] or version
    else:
        try:
            latest = version or ports.upstream.reshade_latest_version(log)
        except OSError as exc:
            return {"ok": False, "changed": False,
                    "message": msg("dlss5.reshade_version_query_failed", error=exc)}

    current = ports.upstream.file_version(target) if ports.files.is_file(target) else ""
    if ports.files.is_file(target) and (
        (_plan.up_to_date(current, latest) and not force)
        or (offline is not None and _plan.newer_than(current, latest))
    ):
        return {"ok": True, "changed": False, "version": current,
                "message": msg("dlss5.already_latest_no_download",
                               current=current, latest=latest)}

    url = _kd.RESHADE_ASSET_URL.format(version=latest)
    try:
        with ports.files.temporary("mc-reshade-") as tmp:
            if offline is not None:
                setup = Path(offline[0])
                _log(log, f"ReShade 底座：跳过下载，直接用离线依赖包里的 {offline[2]}")
            else:
                setup = ports.sources.fetch_to(
                    url, Path(tmp) / f"ReShade_Setup_{latest}_Addon.exe", log=log, timeout=900)
            try:
                with ports.archives.open_archive(setup) as archive:
                    candidates = ports.archives.members_by_basename(archive, "ReShade64.dll")
                    if not candidates:
                        return {"ok": False, "changed": False,
                                "message": msg("dlss5.reshade_dll_missing_in_setup")}
                    data = ports.archives.read_member(archive, candidates[0])
            except _kd.ArchiveError:
                extracted = ports.archives.extract_with_external_tool(
                    setup, Path(tmp) / "sfx", "ReShade64.dll")
                if not extracted:
                    return {"ok": False, "changed": False,
                            "message": msg("dlss5.reshade_setup_not_zip")}
                data = extracted
            ports.files.write_atomic(target, data, log=log)
    except OSError as exc:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.download_replace_failed", error=exc)}

    ports.files.write_marker(config, "reshade_base", latest, {"source": _kd.RESHADE_HOMEPAGE})
    _log(log, f"ReShade 底座已更新到 {latest}")
    return {"ok": True, "changed": True, "version": latest, "target": str(target),
            "message": msg("dlss5.installed_version", version=latest),
            "note": msg("dlss5.reshade_rollback_note")}


def install_dlss5_feed(ports: _ports.Ports, config: AppConfig, *,
                       log: Logger = None, force: bool = False) -> dict[str, Any]:
    # ★ 离线优先（2026-10-12）：离线包里有 Feeder 的 zip 就不查 release（连不上 GitHub 时
    #   连"查 tag"这一步都会超时），tag 用离线索引里记的版本。
    offline = ports.sources.resolve_offline(config, "DLSS5-Feeder")
    if offline is not None:
        tag = offline[1]
        asset: dict[str, Any] = {"name": offline[2]}
        url = offline[0]
    else:
        try:
            release = ports.upstream.latest_release(_kd.FEEDER_REPO)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "changed": False,
                    "message": msg("dlss5.feeder_release_query_failed", error=exc)}
        tag = str(release.get("tag_name") or "")
        picked = _plan.pick_asset(release, "DLSS5-Feeder", ".zip")
        if not picked:
            return {"ok": False, "changed": False,
                    "message": msg("dlss5.feeder_no_zip")}
        asset = picked
        url = str(asset.get("browser_download_url") or "")

    component = _catalog.BY_KEY["dlss5_feed"]
    state = _state.component_state(ports, config, component)
    installed = str((ports.files.read_marker(config).get("dlss5_feed") or {}).get("version") or "")
    if state["present"] and (
        (installed == tag and not force)
        or (offline is not None and _plan.newer_than(installed, tag))
    ):
        return {"ok": True, "changed": False, "version": installed if offline is not None else tag,
                "message": msg("dlss5.already_latest_tag", tag=installed if offline is not None else tag)}

    written: list[str] = []
    try:
        with ports.files.temporary("mc-feeder-") as tmp:
            if offline is not None:
                archive = Path(offline[0])
                _log(log, f"DLSS5-Feeder：跳过下载，直接用离线依赖包里的 {offline[2]}")
            else:
                archive = ports.sources.fetch_to(
                    url, Path(tmp) / str(asset.get("name") or "feeder.zip"), log=log, timeout=900)
            with ports.archives.open_archive(archive) as bundle:
                for basename, relative in (
                    ("dlss5-feed.addon64", "dlss5-feed.addon64"),
                    ("DLSS5_Feed.fx", "reshade-shaders/Shaders/DLSS5_Feed.fx"),
                ):
                    members = ports.archives.members_by_basename(bundle, basename)
                    if not members:
                        return {"ok": False, "changed": False,
                                "message": msg("dlss5.member_missing_in_archive", name=basename)}
                    ports.files.write_atomic(
                        config.dlss5_path / relative, ports.archives.read_member(bundle, members[0]),
                        log=log)
                    written.append(relative)
    except OSError as exc:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.download_unpack_failed", error=exc)}

    ports.files.write_marker(config, "dlss5_feed", tag,
                             {"asset": str(asset.get("name") or ""), "files": written})
    _log(log, f"DLSS5-Feeder 已更新到 {tag}")
    return {"ok": True, "changed": True, "version": tag, "files": written,
            "message": msg("dlss5.installed_version", version=tag)}


def install_immersse(ports: _ports.Ports, config: AppConfig, *,
                     log: Logger = None, force: bool = False) -> dict[str, Any]:
    # ★ 离线优先（2026-10-12）：iMMERSE 的版本号本来是"最新提交 sha"，离线时拿不到 ⇒
    #   用离线索引里记的 revision（打包时就写好了）。
    offline = ports.sources.resolve_offline(config, "iMMERSE")
    if offline is not None:
        revision = offline[1]
    else:
        try:
            revision = ports.upstream.latest_commit(_kd.IMMERSE_REPO, _kd.IMMERSE_BRANCH)[:12]
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "changed": False,
                    "message": msg("dlss5.immersse_query_failed", error=exc)}
    if not revision:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.immersse_no_commit")}

    component = _catalog.BY_KEY["immersse"]
    state = _state.component_state(ports, config, component)
    installed = str((ports.files.read_marker(config).get("immersse") or {}).get("version") or "")
    if state["present"] and installed == revision and not force:
        return {"ok": True, "changed": False, "version": revision,
                "message": msg("dlss5.already_latest_revision", revision=revision)}

    url = f"https://codeload.github.com/{_kd.IMMERSE_REPO}/zip/refs/heads/{_kd.IMMERSE_BRANCH}"
    shaders_dir = config.dlss5_path / "reshade-shaders" / "Shaders" / "iMMERSE"
    textures_dir = config.dlss5_path / "reshade-shaders" / "Textures" / "iMMERSE"
    written: list[str] = []
    try:
        with ports.files.temporary("mc-immersse-") as tmp:
            if offline is not None:
                archive = Path(offline[0])
                _log(log, f"iMMERSE：跳过下载，直接用离线依赖包里的 {offline[2]}")
            else:
                archive = ports.sources.fetch_to(
                    url, Path(tmp) / f"iMMERSE-{_kd.IMMERSE_BRANCH}.zip", log=log, timeout=900)
            with ports.archives.open_archive(archive) as bundle:
                for name in ports.archives.members(bundle):
                    if name.endswith("/"):
                        continue
                    parts = name.split("/")
                    basename = parts[-1]
                    lowered = name.lower()
                    if basename.lower().startswith("martysmods_") and lowered.endswith(".fx") and "shaders/" in lowered:
                        ports.files.write_atomic(shaders_dir / basename,
                                                 ports.archives.read_member(bundle, name),
                                                 log=None, backup=True)
                        written.append(f"Shaders/iMMERSE/{basename}")
                    elif lowered.endswith(".fxh") and "/shaders/martysmods/" in lowered:
                        ports.files.write_atomic(shaders_dir / "MartysMods" / basename,
                                                 ports.archives.read_member(bundle, name),
                                                 log=None, backup=True)
                        written.append(f"Shaders/iMMERSE/MartysMods/{basename}")
                    elif "/textures/immersse/" in lowered:
                        ports.files.write_atomic(textures_dir / basename,
                                                 ports.archives.read_member(bundle, name),
                                                 log=None, backup=True)
                        written.append(f"Textures/iMMERSE/{basename}")
    except OSError as exc:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.download_unpack_failed", error=exc)}

    if not written:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.no_matching_shader_texture")}
    ports.files.write_marker(config, "immersse", revision, {"files": len(written)})
    _log(log, f"iMMERSE shader 已更新（{revision}，{len(written)} 个文件）")
    return {"ok": True, "changed": True, "version": revision, "files": written,
            "message": msg("dlss5.installed_files", count=len(written), revision=revision)}


def install_dlssnr_variant(ports: _ports.Ports, config: AppConfig, variant: str = "rtx40", *,
                           log: Logger = None, force: bool = False) -> dict[str, Any]:
    """从社区镜像取**按架构重定向的运行库**，放进 `assets\\nvngx\\` 当候选。

    落点是"裸 dll"（不解压成压缩分卷）：`runtime_assets._dlssnr_sources()` 会把它当
    **下载候选**扫到，选中后由 `ensure_dlssnr()` 复制成 `runtime\\dlss5\\nvngx_dlssnr.dll`
    —— 于是"下载链路"和"随包链路"共用同一套选择/落盘逻辑。
    """
    tag = _kd.DLSSNR_VARIANT_TAGS.get(variant)
    if not tag:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.unknown_runtime_variant", variant=variant)}
    want_sm = _kd.DLSSNR_VARIANT_ARCH.get(variant)
    dest = _catalog.variant_target(ports, config, variant)
    marker = ports.files.read_marker(config).get(_catalog.variant_key(variant)) or {}
    if ports.files.is_file(dest) and not force:
        archs = ports.runtime.dll_architectures(dest)
        if _plan.has_architecture(want_sm, archs):
            return {"ok": True, "changed": False, "version": str(marker.get("version") or tag),
                    "message": msg("dlss5.runtime_in_place",
                                   variant=variant, want_sm=want_sm)}
    try:
        release = ports.upstream.release_by_tag(_kd.RHI_REPO, tag)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "changed": False,
                "message": msg("dlss5.mirror_release_query_failed",
                               tag=tag, error=exc)}
    assets = (release or {}).get("assets") or []
    asset = next((item for item in assets
                  if str(item.get("name") or "").lower().endswith(".zip")
                  and "dlssnr" in str(item.get("name") or "").lower()), None)
    if asset is None:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.mirror_no_zip_asset", tag=tag)}
    url = str(asset.get("browser_download_url") or "")
    if not url:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.asset_no_download_url", tag=tag)}

    with ports.files.temporary("mc-dlssnr-") as tmp:
        archive = Path(tmp) / str(asset.get("name") or "dlssnr.zip")
        _log(log, f"下载运行库变体 {variant}（{int(asset.get('size') or 0) / 1048576:.1f} MB）…")
        report = ports.sources.download_with_report(url, archive, log=log, timeout=1800)
        if not report.ok:
            return {"ok": False, "changed": False,
                    "message": msg("dlss5.download_failed", error=report.message)}
        staging = ports.files.staging_path(dest)
        try:
            with ports.archives.open_archive(archive) as bundle:
                member = next(
                    (name for name in ports.archives.members(bundle)
                     if Path(name).name.lower().startswith("nvngx_dlssnr")
                     and name.lower().endswith(".dll")),
                    "",
                )
                if not member:
                    return {"ok": False, "changed": False,
                            "message": msg("dlss5.archive_missing_dlssnr", tag=tag)}
                ports.archives.extract_member(bundle, member, staging)
        except OSError as exc:
            return {"ok": False, "changed": False,
                    "message": msg("dlss5.unpack_failed", error=exc)}
        archs = ports.runtime.dll_architectures(staging)
        if not _plan.has_architecture(want_sm, archs):
            try:
                ports.files.unlink(staging)
            except OSError:
                pass
            return {"ok": False, "changed": False,
                    "message": msg(
                        "dlss5.variant_mismatch", variant=variant,
                        archs=sorted(archs) or msg("dlss5.arch_unreadable"),
                        want_sm=want_sm)}
        ports.files.replace(staging, dest)
    ports.files.write_marker(config, _catalog.variant_key(variant), tag,
                             {"variant": variant, "arch": sorted(archs)})
    # 装完立刻按本机架构重选一次：让"一键启动会自动切到它"这句话当场成立
    try:
        switched = ports.runtime.ensure_dlssnr(config, log=log, force=True)
        note = switched.message if switched.ok else f"落位失败：{switched.message}"
    except Exception as exc:  # noqa: BLE001
        note = f"落位失败：{exc}"
    return {"ok": True, "changed": True, "version": tag,
            "message": msg("dlss5.installed_variant",
                           variant=variant, want_sm=want_sm, note=note)}


#: key → 安装器。运行库变体（`dlssnr_rtx40` 等）走自己的安装器：它要按**本机架构**
#: 去镜像里挑不同的 release tag，不是固定 URL，所以塞不进这张静态表。
INSTALLERS: dict[str, Callable[..., dict[str, Any]]] = {
    "reshade_base": install_reshade_base,
    "dlss5_feed": install_dlss5_feed,
    "immersse": install_immersse,
}


def install(ports: _ports.Ports, config: AppConfig, key: str, *,
            log: Logger = None, force: bool = False) -> dict[str, Any]:
    # Lite 不含 ReShade：这里每一个安装器（底座 / feeder / iMMERSE / 运行库变体）都是
    # ReShade 侧的东西 ⇒ 一律不下载、不解包。
    if ports.environment.is_lite():
        return {"ok": False, "changed": False, "key": key,
                "message": msg("dlss5.lite_no_reshade")}
    if key.startswith("dlssnr_"):
        result = install_dlssnr_variant(ports, config, key[len("dlssnr_"):], log=log, force=force)
        result.setdefault("key", key)
        return result
    installer = INSTALLERS.get(key)
    if installer is None:
        return {"ok": False, "changed": False,
                "message": msg("dlss5.unknown_component", key=key)}
    result = installer(ports, config, log=log, force=force)
    result.setdefault("key", key)
    return result
