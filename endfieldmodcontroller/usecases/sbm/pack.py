# SPDX-License-Identifier: AGPL-3.0-only
"""工具包导入：用新的发布包（zip）更新工具本体，**保留用户数据**并写版本号。

保留：`logs` / `presets` / `data` / `runtime` 四个目录，以及
`settings.json` / `default_lang.txt` / `version.txt` 三个文件。

⚠️ `version.txt` **必须留在原地**、并且更新成功后**必须写上新版本号**：
版本检测优先读它，读不到才退回目录名；目录里一旦留着旧版本号，就**永远**被认成旧版
⇒ 每次启动都报"有新版本"，点更新也永远好不了（用户 2026-10-05 实测）。
版本号从安装包文件名抠；抠不到就什么都不写（留旧值也比写个错的强），并在日志里说明。
"""
from __future__ import annotations

import time
from typing import Any, Callable

from ...messages import msg

from . import ports as _ports

_KEEP_DIRS = ("logs", "presets", "data", "runtime")
_KEEP_FILES = ("settings.json", "default_lang.txt", "version.txt")


def import_pack(ports: _ports.Ports, config: Any, archive: Any,
                log: Callable[[str], None] | None = None) -> dict[str, Any]:
    def _log(message: str) -> None:
        if log:
            log(message)

    archive_path = paths_of(archive)
    if not ports.files.is_file(archive_path):
        return {"ok": False, "message": msg("common.archive_missing", path=archive)}
    tool = ports.layout.tool_dir(config)
    if tool is None:
        # 「没装过」也必须能装上：用默认位置 runtime\\secondary_motion\\SecondaryMotion 就地建出来。
        root = getattr(config, "secondary_motion_root", None) or (
            paths_of(getattr(config, "runtime_path", "")) / "secondary_motion")
        tool = root / "SecondaryMotion"
        try:
            ports.files.mkdir(tool)
        except OSError as exc:
            return {"ok": False, "message": msg("sbm.tool_dir_create_failed",
                                                  path=tool, error=exc)}
        try:
            if not getattr(config, "secondary_motion_dir", ""):
                config.secondary_motion_dir = config.store_path(tool.parent)
                config.save()
        except OSError:
            pass
        _log(f"未装过，将安装到 {tool}")

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = tool.parent / f"_backup_{stamp}"
    try:
        with ports.files.temporary("mc-sbm-") as tmp:
            tmp_path = paths_of(tmp)
            ports.archives.extract(archive_path, tmp_path)
            root = paths_of(ports.archives.descend_to_manager(tmp_path))
            if not ports.files.is_file(root / "SecondaryMotion.Manager.exe"):
                return {"ok": False, "message": msg("sbm.archive_no_manager")}
            if ports.files.list_dir(tool):
                ports.files.copytree(tool, backup)     # 先整体备份旧版（首次安装是空目录，不用备）
            removed_dir = backup.with_name(backup.name + "_replaced")
            for child in ports.files.list_dir(tool):
                if child.name in _KEEP_DIRS or child.name in _KEEP_FILES:
                    continue
                try:
                    ports.files.mkdir(removed_dir)
                    ports.files.move(child, removed_dir / child.name)
                except OSError as exc:
                    _log(f"WARN 无法移走旧文件 {child.name}: {exc}")
            ports.files.copytree(root, tool, dirs_exist_ok=True)
    except Exception as exc:  # noqa: BLE001 —— 解包/搬迁失败一律当成"更新失败"
        return {"ok": False, "message": msg("common.update_failed", error=exc)}

    version = ports.state.version_from_name(archive_path.name)
    if version:
        try:
            ports.state.write_version(tool, version)
        except OSError as exc:
            _log(f"WARN 写版本号失败: {exc}")
        _log(f"SecondaryMotion 版本号已记为 {version}（version.txt）")
    else:
        _log(f"WARN 从安装包名里认不出 SecondaryMotion 版本号（{archive_path.name}）—— "
             "version.txt 保持原样，下次启动可能仍然提示有新版")
    _log(f"SecondaryMotion 已更新，旧版备份在 {backup}")
    return {"ok": True, "backup": str(backup), "tool_dir": str(tool),
            "archive": str(archive_path), "version": version}


def paths_of(value: Any) -> Any:
    """把路径参数**原样**当 `Path` 用（`pathlib` 不是 OS 依赖，用例层可以持有路径对象）。"""
    from pathlib import PureWindowsPath

    if hasattr(value, "joinpath") and hasattr(value, "name"):
        return value
    return PureWindowsPath(str(value))


__all__ = ["import_pack", "paths_of"]
