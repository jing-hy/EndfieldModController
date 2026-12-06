# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃包·环境侧：environment.txt（设备与显卡）与额外证据。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import shutil
import time

from pathlib import Path
from ..config import AppConfig

from . import paths as _paths
from . import snapshot as _snapshot



def _environment_text(config: AppConfig) -> str:
    import platform
    import sys

    lines = [
        f"生成时间   : {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"程序       : EndfieldModController",
        f"Python     : {sys.version.split()[0]} / {platform.platform()}",
    ]
    # 设备型号 / 显卡与驱动（用户 2026-10-01 要求：日志包里要带上，好一眼判断
    # "DLSS5 出不来"到底是机器不支持还是我们配错了）。读注册表，毫秒级、无子进程。
    try:
        from .. import deviceinfo

        lines.extend(line for line in deviceinfo.summary_lines() if line)
    except Exception as exc:  # noqa: BLE001
        lines.append(f"设备信息读取失败: {exc}")
    try:
        from .. import updates

        versions = updates.component_versions(config)
        for key, info in versions.items():
            lines.append(f"组件 {key:<16}: {info.get('version')}  {info.get('path')}")
    except Exception as exc:  # noqa: BLE001
        lines.append(f"组件版本读取失败: {exc}")
    try:
        snap = _snapshot.injection_snapshot(config)
        lines.append(f"游戏目录   : {snap.get('game_dir')}")
        for name, size in (snap.get("files") or {}).items():
            lines.append(f"  {name:<22} {size} B")
        lines.append("XXMI 注入库:")
        for line in (snap.get("extra_libraries") or "").split("\n"):
            lines.append(f"  {line}")
    except Exception as exc:  # noqa: BLE001
        lines.append(f"注入快照失败: {exc}")
    return "\n".join(lines) + "\n"




def _collect_extra_evidence(config: AppConfig, bundle_dir: Path) -> None:
    """崩溃包里那几样"以前总是缺"的判据（2026-10-04 加，用户要求"尽量多塞东西"）。

    * **`ReShade.log` 多候选** —— 它按 `RESHADE_BASE_PATH_OVERRIDE` 落在
      `runtime\\reshade\\`，原来只从 `dlss5_path` 取 ⇒ 反馈者的包里整份丢失
      （issue #13 缺陷三）。这是判断"游戏是自己退出还是被外部结束"的一手材料：
      最后一段是 `Unregistered add-on …` = 走到了正常卸载。
    * **EFMI / 3DMigoto 两侧的 `d3d11_log.txt`** —— 判断"控制器铺的 Mod 到底进没进游戏"。
    * **`game-inventory.txt`** —— proxy 归属 / 原版备份在不在 / plugin 清单。
    * **WER 报告** —— 有记录 = 真崩溃；没有 = 多半是被外部结束（两者归因相反）。
    """
    from .. import diagnostics

    def _copy(src: Path, arcname: str, *, limit: int = 32 * 1024 * 1024) -> None:
        try:
            if not src.is_file() or src.stat().st_size > limit:
                return
            dest = bundle_dir / arcname
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        except OSError:
            return

    for label, source in diagnostics.reshade_log_candidates(config, None):
        _copy(source, f"ReShade-{label}.log")
    for label, source in diagnostics.efmi_log_candidates(config):
        if source.is_file():
            _copy(source, f"loader/{label}-{source.name}")
    try:
        (bundle_dir / "game-inventory.txt").write_text(
            diagnostics.game_dir_inventory_text(config, _paths.diagnostics_game_dir(config)), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    for path in diagnostics.wer_report_paths():
        _copy(path, f"wer/{path.parent.name}-{path.name}", limit=4 * 1024 * 1024)
