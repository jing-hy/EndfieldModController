# SPDX-License-Identifier: AGPL-3.0-only
"""**导入依赖的随包 zip**（依赖页那个「导入随包 zip…」按钮）。

⚠️ 这里只收**依赖组件**，**不收 Mod 压缩包**（Mod 走 Mod 库那条路）—— 界面上也这么写，
免得用户把皮肤包拖进依赖页。接受两种形态，自动识别：

① **完整资产包**（assets-bundle.zip）—— 里面是 assets/<组>/manifest.json + 分卷。
   解包复用接口层的 extract_bundle（只接受 assets/ 下的条目、拒绝 .. 穿越），
   而且**导入前先逐条校验**（接口层的 inspect_assets_zip）：manifest 要能解析、它列出的
   每个文件的**全部分卷都得在包里** —— 少了任何一卷就**拒绝导入**并列出缺什么，
   而不是"看起来导入了、之后解压到处报错"；
② **单份组件 zip**（例如社区镜像的 nvngx_dlssnr_310.8.SF-v2.zip，里面是裸
   nvngx_dlssnr.dll）—— 按**文件内容**（fatbin 记录）判定它属于哪个变体，落到
   assets\\nvngx\\nvngx_dlssnr.<变体>.dll，随后的选择逻辑就会自动用它。

失败时一律**带上这个 zip 的路径与目标位置**（用户准则：凡是让用户自己动手的提示，
都要给全他能用的地址）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...assets import constants as _kd
from ...messages import msg

from . import dlssnr as _dlssnr
from . import ports as _ports


def import_bundle(
    ports: _ports.Ports,
    config: Any,
    archive: Path,
    *,
    log: _ports.Logger = None,
) -> dict[str, Any]:
    """导入"依赖的随包 zip"（实现说明见模块 docstring）。"""
    path = Path(archive)
    if not ports.files.is_file(path):
        return {"ok": False, "message": msg("assets.import_file_not_found", path=path)}
    try:
        names = ports.archives.names(path)
    except OSError as exc:
        return {"ok": False, "message": msg("assets.import_zip_unreadable",
                                              error=exc, path=path)}
    if not names:
        return {"ok": False, "message": msg("assets.import_zip_empty", path=path)}

    def _has_assets(name: str) -> bool:
        parts = [part for part in str(name).replace("\\", "/").split("/") if part not in ("", ".")]
        return "assets" in parts

    def _asset_groups() -> set[str]:
        groups: set[str] = set()
        for name in names:
            parts = [part for part in str(name).replace("\\", "/").split("/") if part not in ("", ".")]
            if len(parts) >= 2 and parts[0] == "assets":
                groups.add(parts[1])
        return groups

    # Lite 不含 ReShade：**只拒绝含 ReShade 组的包**（完整版那个），而不是整份跳过 ——
    # 轻量版的 assets-bundle-lite.zip 里还有 assets/rabbitfx（EFMI 的前置）要能导进来。
    if ports.environment.is_lite():
        reshade_groups = sorted(_asset_groups() & {"dlss5", "nvngx", "addon"})
        if reshade_groups:
            return {"ok": False, "kind": "rejected", "skipped": "lite", "groups": [],
                    "message": msg("assets.import_lite_bundle_rejected",
                                   groups="、".join("assets/" + name for name in reshade_groups))}

    asset_entries = [name for name in names if _has_assets(name)]
    runtime_entries = [
        name for name in names
        if Path(name).name.lower().startswith("nvngx_dlssnr") and str(name).lower().endswith(".dll")
    ]

    if ports.environment.is_lite() and runtime_entries and not asset_entries:
        # 裸的 DLSS 神经渲染运行库是 ReShade/DLSS5 侧的东西（依赖它的只有那几个 addon）。
        # 组包（上面）走白名单，单文件这里直接拒 —— 别让"拖个 dll 进来"绕过组过滤。
        return {"ok": False, "kind": "rejected", "skipped": "lite",
                "message": msg("assets.import_lite_runtime_rejected")}

    project_root = ports.roots.project_root()
    assets_dir = Path(project_root) / "assets"
    if asset_entries:
        # **导入前逐条校验**（用户 2026-10-05：「而且也要检查」）：缺分卷的包**直接拒绝**，
        # 否则会出现"导入看着成功、之后解压到处报错"这种最难查的状态。
        try:
            report = ports.archives.inspect(path)
        except OSError as exc:
            return {"ok": False, "message": msg("assets.import_zip_corrupt",
                                                 error=exc, path=path)}
        if report.get("kind") != "bundle":
            return {"ok": False, "message": msg(
                "assets.import_no_manifest", path=path, assets_dir=assets_dir)}
        if not report.get("ok"):
            problems = report.get("problems") or []
            detail = "\n".join("· " + str(item) for item in problems[:12])
            more = f"\n…另有 {len(problems) - 12} 条" if len(problems) > 12 else ""
            return {"ok": False, "message": msg(
                "assets.import_incomplete", detail=detail, more=more, path=path)}
        try:
            written = ports.archives.extract_bundle(path, project_root)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg(
                "assets.import_extract_failed", error=exc, path=path, assets_dir=assets_dir)}
        if not written:
            return {"ok": False, "message": msg(
                "assets.import_no_assets_content", path=path, assets_dir=assets_dir)}
        # 落地后再确认一次：manifest 真的解到了该去的位置（防"解了但没解对地方"）
        landed = sorted(
            Path(item).parent.name for item in ports.files.glob(assets_dir, f"*/{_kd.MANIFEST_NAME}")
            if ports.files.is_file(item)
        )
        if not landed:
            return {"ok": False, "message": msg(
                "assets.import_manifest_not_landed", assets_dir=assets_dir, path=path)}
        _ports.emit(log, f"已导入依赖的随包资产：{path.name}（{written} 个文件，组：{'、'.join(landed)}）")
        return {
            "ok": True, "kind": "bundle", "files": written, "groups": landed,
            "message": msg("assets.import_bundle_ok", count=written,
                           groups="、".join(landed), name=path.name),
        }

    if runtime_entries:
        member = runtime_entries[0]
        dest_dir = ports.roots.group_root(config, "nvngx") or (assets_dir / "nvngx")
        try:
            ports.files.mkdir(dest_dir)
        except OSError as exc:
            return {"ok": False, "message": msg(
                "assets.import_mkdir_failed", error=exc, path=path, dest_dir=dest_dir)}
        # ⚠️ 临时文件**必须放在目标目录里**（同一卷）：放到别处（例如 runtime\\_update）
        # 再 os.replace 会报 `WinError 17 系统无法将文件移到不同的磁盘驱动器` ——
        # 用户的资产目录完全可以配在另一个盘上。
        staging = ports.files.import_staging_path(dest_dir)
        try:
            ports.archives.copy_member(path, member, staging)
        except Exception as exc:  # noqa: BLE001
            try:
                ports.files.unlink(staging)
            except OSError:
                pass
            return {"ok": False, "message": msg("assets.import_runtime_read_failed",
                                                 error=exc, path=path)}
        archs = ports.probes.dll_architectures(staging)
        variant = _dlssnr.variant_for_architectures(archs)
        if not variant:
            try:
                ports.files.unlink(staging)
            except OSError:
                pass
            return {"ok": False, "message": msg(
                "assets.import_runtime_unknown_arch", path=path,
                archs=sorted(archs) or msg("assets.import_arch_unreadable"))}
        dest = Path(dest_dir) / f"nvngx_dlssnr.{variant}.dll"
        try:
            if ports.files.is_file(dest) and ports.files.size(dest) == ports.files.size(staging):
                ports.files.unlink(staging)
            else:
                ports.files.replace(staging, dest)
        except OSError as exc:
            try:
                ports.files.unlink(staging)
            except OSError:
                pass
            return {"ok": False, "message": msg(
                "assets.import_write_failed", error=exc, path=path, dest_dir=dest_dir)}
        _ports.emit(log, f"已导入运行库变体 `{variant}`（内含 {sorted(archs)}）→ {dest_dir}")
        deploy_note = msg("assets.import_runtime_next_step")
        try:
            from . import install as _install

            switched = _install.ensure_dlssnr(ports, config, log=log, force=True)
            if switched.ok:
                deploy_note = switched.message
        except Exception:  # noqa: BLE001 - 本地落位失败不影响导入成功结论
            pass
        return {
            "ok": True, "kind": "runtime", "variant": variant,
            "arch": sorted(archs), "files": 1,
            "message": msg("assets.import_runtime_ok", variant=variant,
                           archs=", ".join("sm_" + str(item) for item in sorted(archs)),
                           deploy_note=deploy_note),
        }

    return {"ok": False, "message": msg("assets.import_not_asset_bundle", path=path)}