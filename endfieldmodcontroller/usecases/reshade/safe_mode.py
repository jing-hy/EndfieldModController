# SPDX-License-Identifier: AGPL-3.0-only
"""反作弊安全模式与代理切换：**先记原状，再动手，能一字不差地还回去**。

三条不可退让的还原纪律（每一条都对应一次真实事故）：

* 代理**改名不删**，且用"只增不删"的唯一名（`.disabled` 里很可能就是游戏自带的原件）；
* 清单**原子写**，判据是"能解析且条目非空"而不是"文件在不在"（否则界面说开着、点还原空转）；
* 备份丢了就**不许报成功**（"假还原"会让用户永久失去全局注入且再也查不出原因）。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ...messages import msg

from . import deploy as _deploy
from . import ini_rules as _rules
from . import paths as _paths


def read_safe_mode_manifest(ports, config: Any) -> dict[str, Any]:
    return ports.files.read_json(_paths.safe_mode_manifest_path(config))


def write_safe_mode_manifest(ports, config: Any, data: dict[str, Any]) -> None:
    """**原子写**（2026-10-04 修）：这份清单是"安全模式改过哪些文件"的唯一还原依据，
    原来直接 `write_text` —— 写到一半被杀/断电就留下半截 JSON，`read_*` 只能返回 {}，
    而 `safe_mode_active()` 只看文件在不在 ⇒ 界面说"安全模式开着"，点还原却什么都不做。"""
    ports.files.write_json(_paths.safe_mode_manifest_path(config), data)


def read_d3d12_swap_manifest(ports, config: Any) -> dict[str, Any]:
    return ports.files.read_json(_paths.d3d12_swap_manifest_path(config))


def write_d3d12_swap_manifest(ports, config: Any, data: dict[str, Any]) -> None:
    """**原子写**（2026-10-04 修，理由同 `write_safe_mode_manifest`）。"""
    ports.files.write_json(_paths.d3d12_swap_manifest_path(config), data)


def safe_mode_active(ports, config: Any) -> bool:
    """安全模式是不是真的生效中 —— **判据是"清单能解析且条目非空"**（2026-10-04 修）。

    原来只看 `manifest.is_file()`：文件存在但内容半截（写坏）/ 是空 `{}` 时同样返回 True，
    于是 `enable_d3d12_proxy_mode` 会去调 `restore_anti_cheat_safe_mode`，而那边一条条目
    都拿不到、空转一遍再把清单删掉 —— 用户看到"还原了"但文件其实没动。
    """
    data = read_safe_mode_manifest(ports, config)
    if not data:
        return False
    for key in ("disabled_proxies", "restored", "moved", "apps", "entries"):
        value = data.get(key)
        if value:
            return True
    # 认不出的清单结构：保守认为"生效中"（宁可让用户看到还原按钮，也别隐瞒状态）
    return bool(data)


def looks_like_reshade_dll(ports, path: Path) -> bool:
    """这份 dll 的内容像 ReShade 吗（按内容特征，不看文件名）。"""
    try:
        data = ports.files.read_bytes(path)
    except OSError:
        return False
    return b"ReShade" in data or b"reshade" in data or b"crosire" in data


def _game_reshade_dll_candidates(ports, config: Any, info: dict[str, Any] | None = None) -> list[Path]:
    from . import detect as _detect

    info = info or _detect.detect_existing_reshade(ports, config)
    if info is None:
        return []
    game_dir = Path(info["game_dir"])
    preferred = [game_dir / "dxgi.dll", game_dir / "d3d12.dll"]
    existing = [Path(item) for item in info.get("proxies", [])]
    result: list[Path] = []
    for path in preferred + existing:
        if ports.files.is_file(path) and path not in result:
            result.append(path)
    return result


def adopt_game_reshade_dll(ports, config: Any, info: dict[str, Any] | None = None) -> dict[str, Any]:
    """Copy the game-directory ReShade DLL into runtime/reshade for XXMI injection.

    The existing game-directory ReShade is known to match the installed game and
    supports the same add-on API as the EndfieldModController add-on, so it is safer
    than downloading a different ReShade version.
    """
    candidates = _game_reshade_dll_candidates(ports, config, info)
    source = next((path for path in candidates if looks_like_reshade_dll(ports, path)), None)
    if source is None:
        raise RuntimeError("no ReShade DLL was found in the game directory")
    target = config.reshade_runtime_path / "ReShade64.dll"
    ports.files.mkdir(target.parent)
    backup: Path | None = None
    if ports.files.is_file(target):
        candidate = _deploy.backup_name(ports, target)
        if not ports.files.exists(candidate):
            ports.files.copy(target, candidate)
        backup = candidate
    ports.files.copy(source, target)
    data = read_safe_mode_manifest(ports, config)
    data["adopted_reshade_dll"] = str(target)
    data["adopted_from"] = str(source)
    data["reshade_dll_backup"] = str(backup) if backup else None
    write_safe_mode_manifest(ports, config, data)
    return {
        "source": str(source),
        "target": str(target),
        "backup": str(backup) if backup else None,
    }


def disable_game_reshade_proxies(ports, config: Any, info: dict[str, Any] | None = None) -> dict[str, Any]:
    """把游戏目录里的 ReShade proxy 改名停用（**改名不删**，可还原）。

    ⚠️⚠️ 两处修正（2026-10-04，都属于**备份名互相覆盖 / 还原信息丢失**）：
      ① 原来若 `<proxy>.endfieldmodcontroller.disabled` 已存在就**先 unlink 再 rename** ——
         那个 `.disabled` 里很可能就是**游戏自带的原始 dll**（不是我们放的），
         删掉就永久无主了。现在改用"只增不删"的唯一名；
      ② 原来 `data["disabled_proxies"] = entries` **整份覆盖**，上一次的条目连同
         "怎么还回去"的信息一起丢失 ⇒ `restore_game_reshade_proxies()` 再也找不到它们。
         现在**追加合并**（按 disabled 路径去重）。
    """
    from . import detect as _detect

    info = info or _detect.detect_existing_reshade(ports, config)
    if info is None:
        return {"ok": True, "disabled": []}
    game_dir = Path(info["game_dir"])
    entries: list[dict[str, str]] = []
    for proxy in [Path(item) for item in info.get("proxies", [])]:
        if not ports.files.is_file(proxy):
            continue
        disabled = ports.files.unique_sibling(
            proxy.with_name(proxy.name + ".endfieldmodcontroller.disabled"))
        ports.files.rename(proxy, disabled)
        entries.append({"original": str(proxy), "disabled": str(disabled)})
    data = read_safe_mode_manifest(ports, config)
    data["game_dir"] = str(game_dir)
    known = {str(item.get("disabled")) for item in (data.get("disabled_proxies") or [])
             if isinstance(item, dict)}
    merged = [item for item in (data.get("disabled_proxies") or []) if isinstance(item, dict)]
    merged.extend(item for item in entries if item["disabled"] not in known)
    data["disabled_proxies"] = merged
    write_safe_mode_manifest(ports, config, data)
    return {"ok": True, "game_dir": str(game_dir), "disabled": entries}


def restore_game_reshade_proxies(ports, config: Any) -> dict[str, Any]:
    data = read_safe_mode_manifest(ports, config)
    restored: list[str] = []
    errors: list[str] = []
    for entry in data.get("disabled_proxies", []):
        if not isinstance(entry, dict):
            continue
        original = Path(str(entry.get("original") or ""))
        disabled = Path(str(entry.get("disabled") or ""))
        if ports.files.is_file(disabled) and not ports.files.exists(original):
            try:
                ports.files.rename(disabled, original)
                restored.append(str(original))
            except OSError as exc:
                errors.append(f"{disabled}: {exc}")
    return {"ok": not errors, "restored": restored, "errors": errors}


def clear_safe_mode_manifest(ports, config: Any) -> None:
    try:
        ports.files.unlink(_paths.safe_mode_manifest_path(config))
    except OSError:
        pass


def swap_dxgi_to_d3d12(ports, config: Any, info: dict[str, Any] | None = None) -> dict[str, Any]:
    """Rename only ``dxgi.dll`` away, leaving a ReShade ``d3d12.dll`` proxy in place.

    Endfield dynamically loads ``d3d12.dll`` even in its DX11 path, so this is a
    common workaround when the anti-cheat rejects the ``dxgi.dll`` module name.
    """
    from . import detect as _detect

    info = info or _detect.detect_existing_reshade(ports, config)
    if info is None:
        raise RuntimeError("no existing ReShade installation was detected")
    game_dir = Path(info["game_dir"])
    dxgi = game_dir / "dxgi.dll"
    d3d12 = game_dir / "d3d12.dll"
    old_data = read_d3d12_swap_manifest(ports, config)

    disabled: Path | None = None
    if ports.files.is_file(dxgi):
        disabled = ports.files.unique_sibling(dxgi.with_name("dxgi.dll.endfieldmodcontroller.disabled"))
        ports.files.rename(dxgi, disabled)
    elif old_data.get("disabled_dxgi"):
        candidate = Path(str(old_data["disabled_dxgi"]))
        if ports.files.is_file(candidate):
            disabled = candidate

    marker = game_dir / "dxgi.dll.dlss5oneclick"
    disabled_marker: Path | None = None
    if ports.files.is_file(marker):
        disabled_marker = ports.files.unique_sibling(marker.with_name("dxgi.dll.dlss5oneclick.endfieldmodcontroller.disabled"))
        ports.files.rename(marker, disabled_marker)
    elif old_data.get("disabled_marker"):
        candidate = Path(str(old_data["disabled_marker"]))
        if ports.files.is_file(candidate):
            disabled_marker = candidate

    created_d3d12 = bool(old_data.get("created_d3d12"))
    if not ports.files.is_file(d3d12):
        source = disabled
        if source is None:
            source = next((Path(item) for item in info.get("proxies", [])
                           if Path(item).name == "dxgi.dll"), None)
        if source is None or not ports.files.is_file(source):
            raise RuntimeError("no ReShade DLL is available to use as d3d12.dll")
        ports.files.copy(source, d3d12)
        created_d3d12 = True
    data = {
        "game_dir": str(game_dir),
        "disabled_dxgi": str(disabled) if disabled else None,
        "disabled_marker": str(disabled_marker) if disabled_marker else None,
        "created_d3d12": created_d3d12,
    }
    write_d3d12_swap_manifest(ports, config, data)
    return {
        "game_dir": str(game_dir),
        "disabled_dxgi": data["disabled_dxgi"],
        "disabled_marker": data["disabled_marker"],
        "d3d12": str(d3d12),
        "created_d3d12": created_d3d12,
    }


def restore_dxgi_from_d3d12(ports, config: Any) -> dict[str, Any]:
    data = read_d3d12_swap_manifest(ports, config)
    actions: list[str] = []
    errors: list[str] = []
    game_dir = Path(str(data.get("game_dir") or ""))
    disabled = Path(str(data.get("disabled_dxgi"))) if data.get("disabled_dxgi") else None
    if disabled is not None and ports.files.is_file(disabled):
        original = game_dir / "dxgi.dll"
        if not ports.files.exists(original):
            try:
                ports.files.rename(disabled, original)
                actions.append(str(original))
            except OSError as exc:
                errors.append(f"{disabled}: {exc}")
    disabled_marker = Path(str(data.get("disabled_marker"))) if data.get("disabled_marker") else None
    if disabled_marker is not None and ports.files.is_file(disabled_marker):
        original_marker = game_dir / "dxgi.dll.dlss5oneclick"
        if not ports.files.exists(original_marker):
            try:
                ports.files.rename(disabled_marker, original_marker)
                actions.append(str(original_marker))
            except OSError as exc:
                errors.append(f"{disabled_marker}: {exc}")
    if data.get("created_d3d12"):
        d3d12 = game_dir / "d3d12.dll"
        if ports.files.is_file(d3d12):
            try:
                ports.files.unlink(d3d12)
                actions.append(f"removed {d3d12}")
            except OSError as exc:
                errors.append(f"{d3d12}: {exc}")
    if not errors:
        try:
            ports.files.unlink(_paths.d3d12_swap_manifest_path(config))
        except OSError:
            pass
    return {"ok": not errors, "actions": actions, "errors": errors}


def disable_global_reshade_for_game(ports, config: Any) -> dict[str, Any]:
    """Remove Endfield.exe from ReShade's global injection list, reversibly.

    A global ReShade install (``C:/ProgramData/ReShade/ReShadeApps.ini``)
    loads ReShade before 3DMigoto and conflicts with it, even if the game
    directory has no dxgi.dll/d3d12.dll proxy.

    ⚠️ 全库零调用（2026-10-04 审计 U10）：真正生效的是 `launcher` 里那段裸 cmd，
    收敛成一套要维护者点头。这里保留原行为不动。
    """
    path = ports.layout.global_reshade_apps_path()
    if not ports.files.is_file(path):
        return {"ok": True, "path": str(path), "changed": False, "removed": []}
    try:
        text = ports.files.read_text(path, encoding="utf-8-sig")
    except OSError as exc:
        return {"ok": False, "path": str(path), "message": str(exc)}
    apps = _rules.parse_apps(text)
    game_exe = config.game_exe_path
    game_names = {"endfield.exe"}
    if game_exe is not None:
        game_names.add(game_exe.name.lower())
    removed = [app for app in apps if Path(app).name.lower() in game_names]
    kept = [app for app in apps if Path(app).name.lower() not in game_names]
    if not removed and apps == kept:
        return {"ok": True, "path": str(path), "changed": False, "removed": []}
    backup = path.with_name(path.name + ".endfieldmodcontroller.bak")
    if not ports.files.exists(backup):
        ports.files.copy(path, backup)
    if not kept:
        # An empty Apps= is treated by ReShade as "all applications" by some
        # global installs, so use an explicit non-matching path instead.
        kept = [str(ports.environment.program_data_dir() / "ReShade" / "disabled.exe")]
    ports.files.write_text(path, _rules.render_apps(kept), encoding="utf-8-sig")

    manifest = {
        "path": str(path),
        "backup": str(backup),
        "original_apps": apps,
        "kept_apps": kept,
        "removed_apps": removed,
    }
    manifest_path = _paths.global_reshade_manifest_path(config)
    ports.files.mkdir(manifest_path.parent)
    ports.files.write_json(manifest_path, manifest)
    return {"ok": True, "path": str(path), "changed": True, "removed": removed,
            "kept": kept, "backup": str(backup)}


def restore_global_reshade_apps(ports, config: Any) -> dict[str, Any]:
    """把 `%ProgramData%\\ReShade\\ReShadeApps.ini` 还原成我们动手之前的样子。

    ⚠️⚠️ **备份丢了就不许报成功**（2026-10-04 修的"假还原"）：原来 `backup` 不存在时
    **什么都不做**，却返回 `ok=True, restored=[target]` 并把清单删掉 —— 界面上显示
    "已还原"，实际 `Apps=` 里根本没把 Endfield.exe 加回去，用户**永久**失去全局注入
    且再也查不出原因。现在：缺备份 → `ok=False` + 说清该怎么手工补，并且**保留清单**。
    """
    manifest_path = _paths.global_reshade_manifest_path(config)
    if not ports.files.is_file(manifest_path):
        return {"ok": True, "restored": []}
    try:
        manifest = json.loads(ports.files.read_text(manifest_path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"ok": False, "message": "global_reshade_apps.json is invalid"}
    backup = Path(str(manifest.get("backup") or ""))
    target = Path(str(manifest.get("path") or ""))
    if not target.parts:
        return {"ok": False, "restored": [],
                "message": msg("reshade.manifest_no_target")}
    if not ports.files.is_file(backup):
        original_apps = manifest.get("original_apps")
        if isinstance(original_apps, list) and original_apps:
            try:
                if ports.files.is_file(target):
                    safe_bak = ports.files.unique_sibling(target.with_name(target.name + ".pre-restore.bak"))
                    ports.files.copy(target, safe_bak)
                ports.files.write_text(target, _rules.render_apps([str(a) for a in original_apps]), encoding="utf-8-sig")
            except OSError as exc:
                return {"ok": False, "restored": [],
                        "message": msg("reshade.restore_target_failed", target=target, error=exc)}
            try:
                ports.files.unlink(manifest_path)
            except OSError:
                pass
            return {"ok": True, "restored": [str(target)]}
        return {
            "ok": False, "restored": [],
            "message": msg("reshade.backup_missing_manual",
                           backup=backup, target=target),
        }
    try:
        ports.files.copy(backup, target)
    except OSError as exc:
        return {"ok": False, "restored": [],
                "message": msg("reshade.restore_target_failed", target=target, error=exc)}
    try:
        ports.files.unlink(manifest_path)
    except OSError:
        pass
    return {"ok": True, "restored": [str(target)]}
