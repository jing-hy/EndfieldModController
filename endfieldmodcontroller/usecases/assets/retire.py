# SPDX-License-Identifier: AGPL-3.0-only
"""**退役组件**：把已退役的旧 NR 引擎搬出底座目录（只搬不删，可还原）。

为什么必须主动搬走而不是只报出来：ReShade 会加载底座根目录里的**所有** `*.addon64`，
而两个 neural addon 同装时**两个都不工作**（上游原话："Never install two neural
add-ons … it does nothing at all for the whole session"）；且旧版 4.70 在驱动 616.64
及以上会 evaluate 崩在 NVIDIA 自己的 `nvngx_dlssnr.dll`。用户升级后旧文件会留在原地
⇒ 不搬走就等于"升级了还是坏的"。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...assets import constants as _kd

from . import ports as _ports
from . import sources as _sources


def retire_stale_nr_addons(ports: _ports.Ports, config: Any, *,
                           log: _ports.Logger = None) -> list[str]:
    """把**已退役**的旧 NR 引擎从 `dlss5` 根目录搬进 `_retired_addons\\`（只搬不删，可还原）。"""
    # Lite 不含 ReShade：NR 引擎是 ReShade addon，本版本不碰 dlss5 目录。
    if ports.environment.is_lite():
        return []
    base = Path(config.dlss5_path)
    if not ports.files.is_dir(base):
        return []
    moved: list[str] = []
    found: list[Path] = []
    for pattern in (_kd.RETIRED_NR_GLOB, *_kd.RETIRED_NR_ADDONS):
        for path in sorted(ports.files.glob(base, pattern)):
            path = Path(path)
            if ports.files.is_file(path) and path not in found:
                found.append(path)
    for source in found:
        name = source.name

        target_dir = base / _kd.RETIRED_DIR
        try:
            ports.files.mkdir(target_dir)
            dest = target_dir / name
            if ports.files.exists(dest):
                dest = target_dir / f"{name}.{ports.clock.stamp()}"
            ports.files.move(source, dest)
        except OSError as exc:
            _ports.emit(log, f"旧版 NR 引擎 {name} 搬走失败（忽略）：{exc}")
            continue
        moved.append(name)
        _ports.emit(log, "已停用旧版 NR 引擎 " + name + f"（搬到 {_kd.RETIRED_DIR}\\，可还原）——"
                            "旧版在驱动 616.64 及以上会崩在 nvngx_dlssnr.dll，已改用随包的 7.0.0-rc8")
    # ★★ **搬走旧的之后，必须确认"新版那份在清单里到底有没有"**（2026-10-06 定案）。
    #    否则就是实测里那种自相矛盾：先"已停用旧版…已改用 7.0.0-rc8"，
    #    紧接着又照**旧清单**把 `4.7汉化` 展开回来 —— 用户看到的是一句"已改用新的"
    #    加一句"展开 4.7汉化"，而真正该出现的新 addon 永远不会来。
    #    根因是资产清单取自 `<数据根>\\assets\\<组>\\manifest.json`，**换 exe 不会更新它**。
    if moved:
        try:
            entries = {item[2] for item in _sources.iter_assets(ports, config)}
        except Exception:  # noqa: BLE001
            entries = set()
        if _kd.NEW_NR_ENTRY not in entries:
            _ports.emit(log,
                        f"⚠ 已停用旧版 NR 引擎，但清单里**没有**新版（{_kd.NEW_NR_ENTRY}）—— "
                        "这台机器的 `assets\\` 可能是旧的一份（**换 exe 不会更新它**）。"
                        "去「依赖页 → 导入随包 zip…」重新导入 `assets-bundle.zip`，"
                        "之后点一次一键启动即可拿到新版")
    return moved
