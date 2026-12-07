# SPDX-License-Identifier: AGPL-3.0-only
"""把 ReShade 集成文件装进游戏目录 / 再精确撤回来。

**清单是唯一索引**：装了什么、用户原件备份叫什么名字，全写在
`runtime/existing_reshade_files.json`；还原一律照它走（"删一遍再猜"是本项目最忌讳的做法）。

三条刻在实现里的教训：

* **备份名带内容指纹**（2026-10-04）：固定名只建一次，目标后来被更新时就不留新备份，
  还原会得到**更早那份内容**（还原失真）；
* **manifest 丢了不许把我们自己的文件当"用户原件"备份**：判据是文件头带我们的标记；
* **失败时不许删清单**：清单是"原件存在哪个 .bak"的唯一索引，删了就只能手工改名。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...reshade import constants as _c
from . import detect as _detect
from . import paths as _paths
from . import panel as _panel


def manifest_path(config: Any) -> Path:
    return _paths.existing_manifest_path(config)


def _read_manifest(ports, config: Any) -> dict[str, Any]:
    """读集成清单 —— 读不到/坏了返回 `{}`（与 `fsutil.read_json` 同语义）。"""
    return ports.files.read_json(_paths.existing_manifest_path(config))


def backup_name(ports, path: Path) -> Path:
    """给"即将被我们覆盖的文件"取一个备份名 —— **名字里带内容指纹**。

    为什么不再用固定名（原来叫 `<名>.endfieldmodcontroller.bak`）：那份备份**只建一次**
    （`if not candidate.exists()`），于是"目标后来被游戏或用户更新过"时，我们覆盖它
    **不留新备份**，而 `remove_existing_reshade()` 还原回去的是**更早那份内容** ——
    用户以为回到了"我们动手之前"，其实回到了更早的状态（**还原失真**）。
    带 sha256 之后：内容变了就是新备份名（保留历史、不覆盖），内容没变则复用同一份
    （不会每启动一次就多一个垃圾文件）。
    """
    try:
        digest = ports.files.sha256(path)[:12]
    except OSError:
        digest = "unreadable"
    return path.with_name(f"{path.name}.endfieldmodcontroller.{digest}.bak")


def _looks_like_ours(ports, path: Path) -> bool:
    """文件头里有我们的标记吗（`_OUR_MARKER`，只在头 64 KB 里找，开销可忽略）。"""
    try:
        head = ports.files.read_head(path, 1 << 16)
    except OSError:
        return False
    return _c._OUR_MARKER in head


def _install_file(ports, target: Path, source: Path | None, content: str | None = None, *,
                  owned: bool = False,
                  previous_backup: str | None = None) -> dict[str, str | None]:
    """写一个集成文件：该备份的先备份，写不进去就抛（由调用方决定怎么报）。"""
    ports.files.mkdir(target.parent)
    backup: Path | None = None
    if ports.files.is_file(target):
        # ⚠️ manifest 丢失时，**别把我们自己的文件当成"用户原件"备份**（2026-10-04 修）：
        # 那会在还原时把我们的 addon 当原版放回游戏目录（`remove_existing_reshade` 就是
        # 照着 manifest 的 `backup` 复制的）。判据 = 内容里有我们的标记 ⇒ 视为自有文件。
        if not owned and _looks_like_ours(ports, target):
            owned = True
        if owned:
            if previous_backup:
                candidate = Path(previous_backup)
                if ports.files.is_file(candidate):
                    backup = candidate
        else:
            candidate = backup_name(ports, target)
            if not ports.files.exists(candidate):
                ports.files.copy(target, candidate)
            backup = candidate
    if source is not None:
        ports.files.copy(source, target)
    elif content is not None:
        ports.files.write_text(target, content, encoding="utf-8")
    else:  # pragma: no cover - defensive, callers always pass one
        raise ValueError("source or content is required")
    return {"path": str(target), "backup": str(backup) if backup else None}


def deploy_existing_reshade(ports, config: Any, info: dict[str, Any] | None = None, *,
                            controller_dir: Path | None = None) -> dict[str, Any]:
    """按清单安装 ReShade 集成文件（`addon64` / `actions.tsv` / `user_ini_path.txt`）。"""
    info = info or _detect.detect_existing_reshade(ports, config)
    if info is None:
        raise RuntimeError("no existing ReShade installation was detected")
    game_dir = Path(info["game_dir"])
    addon = _panel.built_addon_path(ports)
    if addon is None:
        raise RuntimeError("EndfieldModController ReShade add-on is missing")

    actions_source: Path | None = None
    if controller_dir is not None:
        candidate = controller_dir / "actions.tsv"
        if ports.files.is_file(candidate):
            actions_source = candidate
    if actions_source is None:
        candidate = config.reshade_runtime_path / "actions.tsv"
        if ports.files.is_file(candidate):
            actions_source = candidate
    if actions_source is None:
        raise RuntimeError("actions.tsv is missing; run prepare before launching")

    previous: dict[str, dict[str, str | None]] = {}
    for entry in _read_manifest(ports, config).get("files", []):
        if isinstance(entry, dict) and entry.get("path"):
            previous[str(entry["path"])] = entry

    def install(target: Path, source: Path | None, content: str | None = None) -> dict[str, str | None]:
        old = previous.get(str(target))
        return _install_file(
            ports, target, source, content,
            owned=old is not None,
            previous_backup=(old or {}).get("backup"),
        )

    entries: list[dict[str, str | None]] = []
    entries.append(install(game_dir / _c.ADDON_NAME, addon))
    entries.append(install(game_dir / "actions.tsv", actions_source))
    entries.append(install(game_dir / "user_ini_path.txt", None, str(config.user_ini_path)))

    data = {
        "game_dir": str(game_dir),
        "files": entries,
    }
    path = manifest_path(config)
    ports.files.mkdir(path.parent)
    ports.files.write_json(path, data)
    return {"manifest": str(path), "game_dir": str(game_dir), "files": entries}


def remove_existing_reshade(ports, config: Any) -> dict[str, Any]:
    """把"我们装进游戏目录的那套 ReShade 集成"撤掉，并把用户原件放回去。

    ⚠️ **失败时不许把清单删掉**（2026-10-04 修）：清单是"原件存在哪个 .bak"的唯一索引。
    原来删除目标失败只 `continue`、回拷失败只 `pass`，**随后无条件删清单** ⇒ 之后再也
    没法重试还原、`.endfieldmodcontroller.bak` 变成没人认领的孤儿文件（用户只能手工去
    改名）。现在：只有全部成功才删清单，有失败就把失败项如实返回、清单留着。
    """
    path = manifest_path(config)
    if not ports.files.is_file(path):
        return {"ok": True, "removed": [], "restored": []}
    data = _read_manifest(ports, config)
    removed: list[str] = []
    restored: list[str] = []
    failures: list[str] = []
    for entry in data.get("files", []):
        if not isinstance(entry, dict):
            continue
        target = Path(str(entry.get("path") or ""))
        backup = Path(str(entry.get("backup") or "")) if entry.get("backup") else None
        if ports.files.is_file(target):
            try:
                ports.files.unlink(target)
                removed.append(str(target))
            except OSError as exc:
                failures.append(f"删除 {target.name} 失败: {exc}")
                continue
        if backup is not None and ports.files.is_file(backup):
            try:
                ports.files.copy(backup, target)
                # ⚠️ 备份**不再删掉**：它是唯一一份用户原件。删了之后万一这次复制是坏的，
                # 就再也回不去了（"有备份但还原不回去"是本项目最忌讳的一类问题）。
                restored.append(str(target))
            except OSError as exc:
                failures.append(f"还原 {target.name} 失败: {exc}")
    if not failures:
        try:
            ports.files.unlink(path)
        except OSError:
            pass
    return {"ok": not failures, "removed": removed, "restored": restored,
            "warnings": failures}


def integration_state(ports, config: Any) -> dict[str, Any]:
    """集成现状（自检 / 诊断包用）。"""
    info = _detect.detect_existing_reshade(ports, config)
    if info is None:
        return {"detected": False}
    game_dir = Path(info["game_dir"])
    return {
        "detected": True,
        "game_dir": str(game_dir),
        "addon": ports.files.is_file(game_dir / _c.ADDON_NAME),
        "actions": ports.files.is_file(game_dir / "actions.tsv"),
        "user_ini": ports.files.is_file(game_dir / "user_ini_path.txt"),
        "manifest": ports.files.is_file(manifest_path(config)),
    }


def disable_conflicting_addons(ports, game_dir: Path, *,
                               log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """Physically hide add-ons known to conflict with the EFMI/ReShade mix.

    `ReShade.ini` `DisabledAddons` is not reliably honoured by every
    ReShade build, so the conflicting add-on file is renamed instead.  The
    original file is kept next to the game executable and can be restored by
    renaming it back.
    """
    disabled: list[str] = []
    warnings: list[str] = []
    for name in ("renodx-dlss.addon64", "renodx-dlss.addon"):
        source = game_dir / name
        if not ports.files.is_file(source):
            continue
        target = source.with_name(source.name + ".endfieldmodcontroller.disabled")
        try:
            if ports.files.exists(target):
                ports.files.unlink(target)
            ports.files.rename(source, target)
            disabled.append(f"{source} -> {target}")
            if log is not None:
                log(f"已物理禁用冲突 addon: {source.name} -> {target.name}")
        except OSError as exc:
            warnings.append(f"禁用 {source.name} 失败: {exc}")
    return {"disabled": disabled, "warnings": warnings}


def restore_conflicting_addons(ports, game_dir: Path, *,
                               log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """Restore add-ons renamed by :func:`disable_conflicting_addons`."""
    restored: list[str] = []
    warnings: list[str] = []
    for name in ("renodx-dlss.addon64.endfieldmodcontroller.disabled",
                 "renodx-dlss.addon.endfieldmodcontroller.disabled"):
        source = game_dir / name
        if not ports.files.is_file(source):
            continue
        target_name = name.replace(".endfieldmodcontroller.disabled", "")
        target = game_dir / target_name
        try:
            if ports.files.exists(target):
                ports.files.unlink(target)
            ports.files.rename(source, target)
            restored.append(f"{source} -> {target}")
            if log is not None:
                log(f"已恢复冲突 addon: {target.name}")
        except OSError as exc:
            warnings.append(f"恢复 {target_name} 失败: {exc}")
    return {"restored": restored, "warnings": warnings}
