# SPDX-License-Identifier: AGPL-3.0-only
"""执行更新：要不要做、按什么顺序做（**顺序只写在这里**）。

四类动作各自一条路，差别只在"取什么、交给谁动手"：

* ReShade 底座 —— 下载官方安装器 → 标准 zip 里取 `ReShade64.dll` → 先备份后原子替换；
* 乳摇工具包 —— 下载 release zip → 交给**乳摇自己**的 `import_pack`（保留日志/Presets/角色数据）；
* Poser 安装包 —— 下载 zip → `import_pack`；安装包已在位时直接 `ensure_pack`；
  装完再让**它自己的安装向导**补游戏目录（我们从不直接写 proxy / poser.dll）；
* EndfieldJiggle —— 只下纯 Mod 包，铺进 Mod 库（不碰游戏目录）。

⚠️ 异常口径：拆包前 catch 的是 `(urllib.error.URLError, OSError, zipfile.BadZipFile)`；
`URLError ⊂ OSError`、接口层把 `BadZipFile` 翻译成 `ArchiveError(OSError)`，
所以这里一律 `except OSError` 即可，**判据不变**。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...componentupdate import constants as _kd
from ...config import AppConfig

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
        return {"ok": False, "message": "轻量版不含 ReShade 底座，无法更新它"}
    version = version or "6.8.0"
    target_dir = config.dlss5_path
    target_dll = config.dlss5_dll_path
    if not target_dir.is_dir():
        return {"ok": False, "message": f"DLSS5 目录不存在: {target_dir}"}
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
                            "message": "解包 ReShade 安装器失败：它不是标准 ZIP，且这台机器上没有 7z.exe"}
                extract = tmp_path / "extract"
                result = ports.archives.extract_with_7z(setup, extract)
                if result is None or result.returncode != 0:
                    detail = getattr(result, "stderr", "") or getattr(result, "stdout", "")
                    return {"ok": False, "message": f"解包失败: {detail}"}
                source = extract / "ReShade64.dll"
                if not source.is_file():
                    return {"ok": False, "message": "安装器里没有 ReShade64.dll"}
                payload = source.read_bytes()
            ports.files.write_bytes_with_backup(target_dll, payload)
    except OSError as exc:
        return {"ok": False, "message": f"下载/替换失败: {exc}"}
    _log(log, f"ReShade 底座已更新到 {version}")
    return {
        "ok": True,
        "version": version,
        "target": str(target_dll),
        "note": "如 DLSS5 神经渲染失效，把 .dll.bak-* 备份改回 d3d12.dll 即可回退。",
    }


def update_secondary_motion(ports: _ports.Ports, config: AppConfig, url: str = "",
                            log: Logger = None) -> dict[str, Any]:
    """下载乳摇插件最新 release 并替换工具目录（保留 logs/presets/data/settings）。"""
    if not url:
        report = _check_updates_for_url(ports, config, log)
        url = (report.get("secondary_motion") or {}).get("download_url", "")
    if not url:
        return {"ok": False, "message": "没有拿到可用的下载地址"}
    try:
        with ports.files.temporary("mc-sbm-") as tmp:
            archive = ports.sources.download_file(
                url, Path(tmp) / "SecondaryMotion.zip", log=log, timeout=900)
            result = ports.installers.import_secondary_motion(config, archive, log)
    except OSError as exc:
        return {"ok": False, "message": f"下载失败: {exc}"}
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
            return {"ok": False, "message": f"下载失败: {exc}"}
    else:
        result = ports.installers.ensure_poser_pack(config, log)

    if result.get("ok"):
        injection = ports.installers.ensure_poser_injection(config, log)
        result["install"] = injection
        if not injection.get("ok"):
            result["note"] = injection.get("message") or "安装包已更新，但游戏目录里的文件没装好"
    return result


def update_jiggle_efmi(ports: _ports.Ports, config: AppConfig, url: str = "",
                       log: Logger = None) -> dict[str, Any]:
    """下载 EndfieldJiggle 的**纯 Mod 包**并铺进 Mod 库（不碰游戏目录）。

    与 `update_poser` 的差别：它没有"安装包 → 游戏目录"的第二段，铺完就生效（重启游戏后）。
    """
    if not url:
        # 不给 URL 就交给组件自己：查上游拿纯 Mod 包并**装进 Mod 库**。
        return ports.installers.install_jiggle_to_library(config, log)
    # ⚠️ 文件名要保留资产原名：`import_pack` 是从**文件名**解析版本号的，
    #    写死成 `EndfieldJiggleEFMI.zip` 会让版本号永远读不到（"更新完还说有新版"那类事故）。
    name = url.rsplit("/", 1)[-1].split("?")[0] or "EndfieldJiggleEFMI.zip"
    try:
        with ports.files.temporary("mc-jiggle-") as tmp:
            archive = ports.sources.download_file(url, Path(tmp) / name, log=log, timeout=600)
            result = ports.installers.import_jiggle_pack(config, archive, log)
    except OSError as exc:
        return {"ok": False, "message": f"下载失败: {exc}"}
    if not result.get("ok"):
        return result
    deployed = ports.installers.install_jiggle_to_library(config, log)
    deployed["pack"] = result
    if deployed.get("ok"):
        deployed.setdefault("note", "已装进 Mod 库；「辅助 Mod」页勾选它即可，一键启动会自动铺进游戏。")
    return deployed


def _check_updates_for_url(ports: _ports.Ports, config: AppConfig,
                           log: Logger) -> dict[str, Any]:
    """不给 URL 时取一个下载地址 —— 复用同一份「检查更新」，不另造通道。"""
    from . import check as _check

    return _check.check_updates(ports, config, log)
