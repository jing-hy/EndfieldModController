# SPDX-License-Identifier: AGPL-3.0-only
"""执行更新：要不要做、按什么顺序做（**顺序只写在这里**）。

四类动作各自一条路，差别只在"取什么、交给谁动手"：

* ReShade 底座 —— 下载官方安装器 → 标准 zip 里取 `ReShade64.dll` → 先备份后原子替换；
* 乳摇工具包 —— 下载 release zip → 交给**乳摇自己**的 `import_pack`（保留日志/Presets/角色数据）；
* Poser 安装包 —— 下载 zip → `import_pack`；安装包已在位时直接 `ensure_pack`；
  装完再让**它自己的安装向导**补游戏目录（我们从不直接写 proxy / poser.dll）。

⚠️ 触摸形变 Mod（EndfieldJiggle）**不在这条链上**（2026-12-12，卡 #40）：它不再由本程序
下载，用户自己拖进 Mod 库，识别与收编在 `usecases/library/touch_mod.py`。

⚠️ 异常口径：拆包前 catch 的是 `(urllib.error.URLError, OSError, zipfile.BadZipFile)`；
`URLError ⊂ OSError`、接口层把 `BadZipFile` 翻译成 `ArchiveError(OSError)`，
所以这里一律 `except OSError` 即可，**判据不变**。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...componentupdate import constants as _kd
from ...config import AppConfig
from ...messages import msg

from . import ports as _ports

Logger = Callable[[str], None] | None


def _log(log: Logger, message: str) -> None:
    if log:
        log(message)


def update_reshade_base(ports: _ports.Ports, config: AppConfig, version: str = "",
                        log: Logger = None) -> dict[str, Any]:
    """下载官方 ReShade Addon 并替换 DLSS5 目录里的 d3d12.dll（旧版备份）。

    ⚠️ 原来开头就是 `_find_7z()`，没有 7z 的机器上直接返回「需要 7z.exe」——
    与 `reshade.download_reshade()` 是同一个错。官方安装器是标准 ZIP，
    `zipfile` 直接能读 ⇒ **标准库优先、7z 只作兜底**（判据不变，只是顺序搬过来）。
    """
    if ports.environment.is_lite():
        return {"ok": False, "message": msg("component.lite_no_reshade_base")}
    version = version or "6.8.0"
    target_dir = config.dlss5_path
    target_dll = config.dlss5_dll_path
    if not ports.files.is_dir(target_dir):
        return {"ok": False, "message": msg("component.dlss5_dir_missing", path=target_dir)}
    url = _kd.RESHADE_SETUP_URL.format(version=version)
    try:
        with ports.files.temporary("mc-reshade-") as tmp:
            tmp_path = Path(tmp)
            setup = ports.sources.download_file(
                url, tmp_path / f"ReShade_Setup_{version}_Addon.exe", log=log, timeout=600)
            payload: bytes | None = ports.archives.read_zip_member(setup, "reshade64.dll")
            if payload is None:
                # 兜底：老版本安装器可能是 7z SFX —— **到这里才需要 7z**。
                if not ports.sources.find_7z():
                    return {"ok": False,
                            "message": msg("component.reshade_setup_unpack_failed")}
                extract = tmp_path / "extract"
                result = ports.archives.extract_with_7z(setup, extract)
                if result is None or result.returncode != 0:
                    detail = getattr(result, "stderr", "") or getattr(result, "stdout", "")
                    return {"ok": False, "message": msg("component.unpack_failed", detail=detail)}
                source = extract / "ReShade64.dll"
                if not ports.files.is_file(source):
                    return {"ok": False, "message": msg("component.reshade_dll_missing_in_setup")}
                payload = ports.files.read_bytes(source)
            ports.files.write_bytes_with_backup(target_dll, payload)
    except OSError as exc:
        return {"ok": False, "message": msg("component.download_replace_failed", error=exc)}
    _log(log, f"ReShade 底座已更新到 {version}")
    return {
        "ok": True,
        "version": version,
        "target": str(target_dll),
        "note": msg("component.reshade_rollback_note"),
    }


def update_secondary_motion(ports: _ports.Ports, config: AppConfig, url: str = "",
                            log: Logger = None) -> dict[str, Any]:
    """下载乳摇插件最新 release 并替换工具目录（保留 logs/presets/data/settings）。"""
    if not url:
        report = _check_updates_for_url(ports, config, log)
        url = (report.get("secondary_motion") or {}).get("download_url", "")
    if not url:
        return {"ok": False, "message": msg("common.no_download_url")}
    try:
        with ports.files.temporary("mc-sbm-") as tmp:
            # 保存名沿用上游资产名（里面有 v3.2.1）：包内版本号就是从文件名抠的，
            # 以前一律写成 SecondaryMotion.zip ⇒ 每次都提示「认不出 SecondaryMotion 版本号」、
            # version.txt 永远写不进去 ⇒ 下次还判成未安装、每次重复更新。
            # 只取 URL 路径最后一段（查询串/锚点先去掉）；不在用例层 import urllib。
            path = url.split("?", 1)[0].split("#", 1)[0].rstrip("/")
            asset_name = Path(path.rsplit("/", 1)[-1]).name
            import re as _re

            if (not asset_name.lower().endswith(".zip")
                    or not _re.search(r"[vV]\d", asset_name)):
                asset_name = "SecondaryMotion.zip"
            archive = ports.sources.download_file(
                url, Path(tmp) / asset_name, log=log, timeout=900)
            result = ports.installers.import_secondary_motion(config, archive, log)
    except OSError as exc:
        return {"ok": False, "message": msg("component.download_failed", error=exc)}
    if result.get("ok"):
        result["note"] = "日志/Presets/角色数据已保留，旧版整体备份在旁边 _backup_* 目录。"
    return result


def update_poser(ports: _ports.Ports, config: AppConfig, url: str = "",
                 log: Logger = None) -> dict[str, Any]:
    """下载 Endfield Poser 安装包并更新到数据目录，再补齐游戏目录里的文件。

    分两步是刻意的：安装包只落在 `runtime\\poser`，**游戏目录一律交给它自己的安装
    向导**（`tools\\deploy.ps1`），我们不直接写 proxy / poser.dll。
    """
    if url:
        try:
            with ports.files.temporary("mc-poser-") as tmp:
                archive = ports.sources.download_file(
                    url, Path(tmp) / "Endfield-Poser.zip", log=log, timeout=900)
                result = ports.installers.import_poser(config, archive, log)
        except OSError as exc:
            return {"ok": False, "message": msg("component.download_failed", error=exc)}
    else:
        result = ports.installers.ensure_poser_pack(config, log)

    if result.get("ok"):
        injection = ports.installers.ensure_poser_injection(config, log)
        result["install"] = injection
        if not injection.get("ok"):
            result["note"] = injection.get("message") or "安装包已更新，但游戏目录里的文件没装好"
    return result


def update_eff(ports: _ports.Ports, config: AppConfig, url: str = "",
               log: Logger = None) -> dict[str, Any]:
    """下载 EFF 安装包并更新到数据目录，再部署到游戏 plugin/ 目录。"""
    if url:
        try:
            with ports.files.temporary("mc-eff-") as tmp:
                archive = ports.sources.download_file(
                    url, Path(tmp) / "EFF_dll.zip", log=log, timeout=900)
                result = ports.installers.import_eff(config, archive, log)
        except OSError as exc:
            return {"ok": False, "message": msg("component.download_failed", error=exc)}
    else:
        result = ports.installers.ensure_eff_pack(config, log)

    if result.get("ok"):
        injection = ports.installers.ensure_eff_injection(config, log)
        result["install"] = injection
        if not injection.get("ok"):
            result["note"] = injection.get("message") or "安装包已更新，但游戏目录里的文件没装好"
    return result


def _check_updates_for_url(ports: _ports.Ports, config: AppConfig,
                           log: Logger) -> dict[str, Any]:
    """不给 URL 时取一个下载地址 —— 复用同一份「检查更新」，不另造通道。"""
    from . import check as _check

    return _check.check_updates(ports, config, log)
