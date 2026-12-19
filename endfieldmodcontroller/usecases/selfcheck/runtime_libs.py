# SPDX-License-Identifier: AGPL-3.0-only
r"""运行库：本机 VC++ 运行库的判据，以及游戏目录里那两份 DLSS 运行库。

两条边界：

* VC++ **只报不改** —— 装系统组件要用户自己点（这是产品语义，不是技术限制）；
* 游戏目录的 `nvngx_dlss.dll` 默认**不替换**：历史上有"写进新版 nvngx 游戏就起不来"，
  所以 `deploy_new_nvngx` 默认 False，打开后才在大小不符时替换；**不锁存原版副本**，
  要回滚按官方基线联网取回。
"""
from __future__ import annotations

from typing import Any, Callable

from ...messages import msg
from ...selfcheck.constants import (
    GAME_LIBS,
    GAME_LIBS_OPTIONAL,
    VC_RUNTIME_MIN,
    VC_RUNTIME_URL,
)
from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def vc_runtime_outdated(ports: _ports.Ports, found: dict[str, dict[str, Any]]) -> bool:
    r"""三个运行库都在、但最低的那个低于 `VC_RUNTIME_MIN` ⇒ True。"""
    versions = [ports.registry.version_tuple(v.get("version", ""))
                for v in found.values() if v.get("version")]
    if not versions:
        return False
    return min(versions) < VC_RUNTIME_MIN


def vc_runtime_summary(found: dict[str, dict[str, Any]]) -> str:
    """人能读的一句话：在位版本 / 缺了谁。"""
    missing = [n for n, v in found.items() if v.get("missing")]
    versions = [f"{n} {v.get('version') or '版本读不到'}"
                for n, v in sorted(found.items()) if not v.get("missing")]
    detail = "、".join(versions) or "一个都没找到"
    if missing:
        return msg("selfcheck.vc_runtime.summary_missing", missing="、".join(missing), detail=detail)
    return detail


def check_vc_runtime(ports: _ports.Ports, config: Any, report: Report,
                     log: Callable[[str], None] | None = None) -> None:
    r"""VC++ 运行库在位吗、版本够不够（**只报不改** —— 装系统组件要用户自己点）。"""
    try:
        found = ports.registry.vc_runtime_versions()
    except Exception as exc:  # noqa: BLE001
        report.add("vc_runtime", False, f"读不到 VC++ 运行库信息: {exc}", manual=True)
        return
    missing = [n for n, v in found.items() if v.get("missing")]
    summary = vc_runtime_summary(found)
    if missing:
        report.add(
            "vc_runtime", False,
            f"缺少 VC++ 运行库（{'、'.join(missing)}）—— ReShade 的插件需要它，"
            f"装一次即可（微软官方）：{VC_RUNTIME_URL}",
            manual=True,
        )
        return
    if vc_runtime_outdated(ports, found):
        report.add(
            "vc_runtime", True,
            f"VC++ 运行库 {summary}（比建议下限 "
            f"{'.'.join(str(x) for x in VC_RUNTIME_MIN)} 旧一档；若插件起不来可以先更新它："
            f"{VC_RUNTIME_URL}）",
        )
        return
    # 在位就报版本号 + 更新入口。**刻意不判"旧"**：我没有可靠阈值 —— 反馈者那台是
    # 14.42.34438、开发机是 14.51.36247，谁算"够用"我证明不了；编一个阈值只会把排查带偏
    # （2026-10-05）。把版本号如实摆出来，两台机器一对就知道差在哪。
    report.add("vc_runtime", True,
               f"VC++ 运行库 {summary}"
               f"（ReShade 的插件依赖它；需要更新时用微软官方安装包：{VC_RUNTIME_URL}）")


def check_game_dir_mismatch(ports: _ports.Ports, config: Any, report: Report,
                            log: Callable[[str], None] | None = None) -> Any:
    """检查配置游戏目录与 XXMI 实际启动目录是否一致（两版通用，只读）。"""
    game = ports.files.game_dir(config, prefer_actual=True)
    if game is None:
        report.add("game_dir", False, "未定位到游戏目录", manual=True)
        return None
    # 游戏目录错位必须**说出来**（配置写的那份 ≠ XXMI 实际启动的那份）：它会让所有
    # "游戏目录"结论一起失效，而用户完全看不到（2026-10-04 反馈者现场就是这样）。
    try:
        configured_exe = config.game_exe_path
        if configured_exe is not None and ports.files.is_file(configured_exe):
            configured_dir = configured_exe.parent
            if not ports.files.same_dir(configured_dir, game):
                report.add(
                    "game_dir:mismatch", False,
                    f"游戏目录以 XXMI 实际启动的那份为准：{game}"
                    f"（配置里写的是 {configured_dir}）—— 建议到设置页把游戏目录改成前者",
                    manual=True)
    except Exception:  # noqa: BLE001 - 这条提示失败不该影响运行库部署
        pass
    return game


def check_game_libs(ports: _ports.Ports, config: Any, report: Report,
                    log: Callable[[str], None] | None = None) -> None:
    r"""游戏目录的 DLSS 运行库。

    **DLSS5 的 NR 运行时不在游戏目录**（2026-09-30 更正）：`NVSDK_NGX_D3D12_EvaluateFeature_C`
    住在 `nvngx_dlssnr.dll` 里，而 RenoDX 的 DLSS5 addon 是**从 addon 自己所在目录**加载那份
    签名运行时 —— 即 `<数据根>\runtime\dlss5\nvngx_dlssnr.dll`（addon 内的提示串就写着
    "the nvngx_dlssnr.dll in the addon folder"）。所以游戏目录里的 `nvngx_dlssnr.dll` 属于
    **游戏原版本来就没有**的文件，缺失是正常状态；要不要额外放一份进游戏目录，由
    `GAME_LIBS_OPTIONAL` + `deploy_new_nvngx` 决定。

    ⚠️ 历史包袱：2026-09-27 曾记录"写进新版 nvngx 游戏就起不来"（真正原因是注入链顺序，
    后来改用 Bypass + ReShade 先注入已修复）。但**替换游戏原版的 `nvngx_dlss.dll` 仍有让
    游戏起不来的风险**，所以 `deploy_new_nvngx` 保持默认 **False**：打开后才在大小不符时
    替换。**不在本地锁存原版**（2026-12-12 用户口径）：要回滚就按官方基线联网取回。
    """
    # ⚠️ `prefer_actual=True`（2026-10-04）：这一步**会把 nvngx 运行库写进游戏目录** ——
    #    打在错的那份安装上毫无意义（反馈者那台正是如此：组件被铺到他根本不玩的 D 盘那份，
    #    而 XXMI 实际跑的是 E 盘）。
    game = check_game_dir_mismatch(ports, config, report, log)
    if game is None:
        return
    deploy_new = bool(getattr(config, "deploy_new_nvngx", False))
    for name in GAME_LIBS:
        source = config.dlss5_path / name
        target = game / name
        # nvngx_dlssnr.dll 是 DLSS5 专属、游戏原版**没有**这个文件，
        # 只有显式开启 deploy_new_nvngx 时才考虑放进去；否则"缺失"是正常状态。
        optional = name in GAME_LIBS_OPTIONAL
        if ports.files.is_file(target):
            size = ports.files.stat_size(target)
            if deploy_new and ports.files.is_file(source) and size != ports.files.stat_size(source):
                try:
                    # 2026-12-12（用户口径「官方基线备份完全不在本地备份，还原走网络」）：
                    # **不再把游戏原版锁存成 `<name>.game_original`**。要回滚就按官方基线
                    # 联网取回（`baseline.restore_module` → 官方 CDN + sha256 校验），
                    # 本地留一份既占空间、又可能与新版本对不上。
                    ports.files.copy(source, target)
                    report.add(f"game:{name}", True, "已替换为内置新版（deploy_new_nvngx=True）", fixed=True)
                    report.action(f"替换 {name} 为内置新版")
                except OSError as exc:
                    report.add(f"game:{name}", False, f"替换失败: {exc}", manual=True)
                continue
            report.add(f"game:{name}", True, f"{size} B（保持游戏现有文件不动）")
            continue
        if not ports.files.is_file(source):
            report.add(f"game:{name}", False, f"游戏目录缺该文件，内置副本也没有: {source}", manual=True)
            continue
        if optional and not deploy_new:
            report.add(f"game:{name}", True, "游戏原版不含此文件，按设计保持不部署（DLSS5 专属）")
            continue
        try:
            ports.files.copy(source, target)
            report.add(f"game:{name}", True, "缺失，已从内置副本补齐", fixed=True)
            report.action(f"补齐 {name}")
        except OSError as exc:
            report.add(f"game:{name}", False, f"写入失败: {exc}", manual=True)
