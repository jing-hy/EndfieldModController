# SPDX-License-Identifier: AGPL-3.0-only
"""运行时快照：把"决定注入成不成立"的那批文件与进程各写一行日志。

⚠️ 这里只决定**看哪些东西**；文件事实由 `files` 端口给，进程事实由 `processes` 端口给。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .events import log_event, log_exception, log_ini_section
from .ports import Ports


def is_reshade_artifact(path: Any) -> bool:
    """这个路径是否属于 ReShade / DLSS5 链路（Lite 的诊断包与快照不采这些）。

    轻量版运行期没有这条链路，采进来的只会是别的工具留下的噪音；判断按"路径段 + 文件名"
    做，宁可多跳过一个 ReShade 文件，也不把通用诊断（Player.log / 崩溃栈 / EFMI）挡掉。
    """
    text = str(path).replace("\\", "/").lower()
    parts = [part for part in text.split("/") if part]
    name = parts[-1] if parts else ""
    if "reshade" in parts or "reshade" in name or "dlss5" in parts or "renodx" in name:
        return True
    if name in {"d3d12.dll", "dxgi.dll", "panel_info.txt", "actions.tsv", "user_ini_path.txt"}:
        return True
    return name.endswith((".addon", ".addon64", ".addon.log"))


def log_runtime_snapshot(ports: Ports, config: Any, game_dir: Path | None = None) -> None:
    """Log the files that commonly decide whether injection works."""
    lite = ports.observe.is_lite()
    try:
        runtime = ports.paths.runtime_path(config)
        loader_dir = ports.paths.loader_dir(config)
        addon_name = ports.observe.addon_name()
        log_event(ports, config, "运行时快照开始", category="snapshot")
        candidate_files = [
            runtime / "launch.log",
            loader_dir / "loader.exe",
            loader_dir / "migoto_loader2.exe",
            loader_dir / "loader_debug.log",
            loader_dir / "mc_bootstrap.dll",
            loader_dir / "mc_bootstrap.log",
            loader_dir / "d3d11.dll",
            loader_dir / "d3dcompiler_47.dll",
            loader_dir / "d3dx.ini",
            loader_dir / "d3dx_user.ini",
            loader_dir / "inject_order.txt",
            loader_dir / "actions.tsv",
            loader_dir / "user_ini_path.txt",
            loader_dir / "ReShade.ini",
            loader_dir / "endfieldmodcontroller.addon.log",
            loader_dir / "Addons" / "endfieldmodcontroller.addon",
            loader_dir / "Addons" / addon_name,
            runtime / "reshade" / "ReShade64.dll",
            runtime / "reshade" / "actions.tsv",
            runtime / "reshade" / "Addons" / "endfieldmodcontroller.addon",
            # ⚠ 统一面板**真正生效**的位置 = ReShade 的 base 目录（d3d12.dll 所在处）：
            #   诊断包必须带上它，才能回答"面板到底装了没有、ReShade 加载了没有"。
            Path(config.dlss5_path) / addon_name,
            Path(config.dlss5_path) / "actions.tsv",
            Path(config.dlss5_path) / "user_ini_path.txt",
            Path(config.dlss5_path) / "modecontroller.addon.log",
        ]
        if game_dir is not None:
            candidate_files.extend([
                Path(game_dir) / "Endfield.exe",
                Path(game_dir) / "d3d12.dll",
                Path(game_dir) / "dxgi.dll",
                Path(game_dir) / "d3d11.dll",
                Path(game_dir) / "ReShade.ini",
                Path(game_dir) / "ReShade.log",
                Path(game_dir) / "actions.tsv",
                Path(game_dir) / "user_ini_path.txt",
                Path(game_dir) / "endfieldmodcontroller.addon",
                Path(game_dir) / "endfieldmodcontroller.addon64",
                Path(game_dir) / "endfieldmodcontroller.addon.log",
                Path(game_dir) / "终末地EE.addon64",
                Path(game_dir) / "renodx-dlss.addon64",
                Path(game_dir) / "renodx-dlss.addon64.endfieldmodcontroller.disabled",
            ])
        if lite:
            # 轻量版不含 ReShade：快照只列通用文件，不把 ReShade/DLSS5 的痕迹写进日志。
            candidate_files = [p for p in candidate_files if not is_reshade_artifact(p)]
        seen: set[str] = set()
        for path in candidate_files:
            key = str(path).lower()
            if key in seen:
                continue
            seen.add(key)
            if ports.files.exists(path):
                log_event(ports, config, "文件快照", category="snapshot", path=path,
                          info=ports.files.file_info(path))
        if game_dir is not None:
            try:
                audit = ports.observe.audit_game_dir_injections(config, Path(game_dir))
            except Exception as exc:  # noqa: BLE001
                log_event(ports, config, "游戏目录注入审计失败", level="WARN",
                          category="snapshot", error=str(exc))
            else:
                for item in audit.get("suspicious", []):
                    log_event(
                        ports,
                        config,
                        "游戏目录存在第三方注入 DLL（会污染所有崩溃报告）",
                        level="WARN",
                        category="snapshot",
                        kind=item.get("kind"),
                        path=item.get("path"),
                        size=item.get("size"),
                        backup=item.get("backup"),
                    )
                for item in audit.get("disabled", []):
                    log_event(
                        ports,
                        config,
                        "游戏目录注入 DLL 已禁用",
                        category="snapshot",
                        kind=item.get("kind"),
                        disabled=item.get("disabled"),
                        original_present=item.get("original_present"),
                        backup=item.get("backup"),
                    )
        if not lite:
            # ReShade 的 ini / user_ini 都是 ReShade 链路的东西 —— 轻量版不采。
            game_ini = Path(game_dir) / "ReShade.ini" if game_dir is not None else None
            if game_ini is not None and ports.files.is_file(game_ini):
                log_ini_section(ports, config, game_ini, "ADDON")
            if ports.files.is_file(loader_dir / "ReShade.ini"):
                log_ini_section(ports, config, loader_dir / "ReShade.ini", "ADDON")
            game_user_ini = Path(game_dir) / "user_ini_path.txt" if game_dir is not None else None
            if game_user_ini is not None and ports.files.is_file(game_user_ini):
                log_event(ports, config, "游戏目录 user_ini_path.txt", category="snapshot",
                          value=ports.files.read_text(game_user_ini, 512).strip())
            if ports.files.is_file(loader_dir / "user_ini_path.txt"):
                log_event(ports, config, "loader user_ini_path.txt", category="snapshot",
                          value=ports.files.read_text(loader_dir / "user_ini_path.txt", 512).strip())
        if ports.files.is_file(loader_dir / "inject_order.txt"):
            log_event(ports, config, "inject_order.txt", category="snapshot",
                      value=ports.files.read_text(loader_dir / "inject_order.txt", 512).strip())
        for image in ("Endfield.exe", "migoto_loader2.exe", "loader.exe", "XXMI Launcher.exe"):
            rows = ports.processes.tasklist_rows(image)
            if rows:
                log_event(ports, config, "进程", category="snapshot", image=image,
                          lines=" | ".join(rows[:5]))
        log_event(ports, config, "运行时快照完成", category="snapshot")
    except Exception as exc:  # noqa: BLE001
        log_exception(ports, config, "生成运行时快照失败", exc, category="snapshot")
