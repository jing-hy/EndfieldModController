# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录里被注入了什么：分类、审计、**按类**停用与还原。

第三方加载器（旧版本程序、无关的 mod 安装器）会在 exe 旁边丢一个 proxy DLL，
Windows 于是加载它而不是真正的系统模块；proxy 转发导出**并**静默加载
`<game>/plugin/*.dll` —— 真模块被顶掉、任意代码进入游戏进程，崩溃报告就此不可信。

所以这里的口径是**先分类再动手**：我们的 loader / OptiScaler / 游戏自带 DLSS /
被替换的系统模块，四类各有各的处理方式，一律"改名停车 + 清单记录"，不删。

⚠️ 扫的是 `injection_scan_roots()`：**游戏根 + 含 exe 的子目录**（2026-10-09）。
只看根目录会漏掉"反作弊目录里躺着一整套 ReShade"这类真实误装（13 份诊断包都没报过它）。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ...reshade import constants as _c
from ...messages import msg

from . import detect as _detect
from . import ini_rules as _rules
from . import paths as _paths


def loader_kind(ports, path: Path) -> str:
    """这个 DLL 属于哪套 loader proxy：``"sbm"`` / ``"poser"`` / ``""``（不是 proxy）。

    谁提供 proxy 决定"哪个插件能被加载"，所以状态显示与两个插件之间的协调都要用它。
    """
    try:
        blob = ports.files.read_head(path, 512 * 1024)
    except OSError:
        return ""
    if _c._POSER_PROXY_MARKER in blob:
        return "poser"
    if any(marker in blob for marker in _c._SBM_PROXY_MARKERS):
        return "sbm"
    return ""


def looks_like_loader_proxy(ports, path: Path) -> bool:
    """Return True when *path* is a loader proxy rather than a genuine module.

    The check is marker based on purpose: a real ReShade ``d3d12.dll`` or the
    original Microsoft ``d3dcompiler_47.dll`` must never be reported.
    """
    try:
        blob = ports.files.read_head(path, 512 * 1024)
    except OSError:
        return False
    return any(marker in blob for marker in _c._BOOTSTRAP_MARKERS)


def looks_like_optiscaler(ports, path: Path) -> bool:
    """这个文件是不是 OptiScaler（按内容特征，不看文件名）。"""
    try:
        blob = ports.files.read_head(path, 512 * 1024)
    except OSError:
        return False
    return any(marker in blob for marker in _c._OPTISCALER_MARKERS)


def system_module_differs(ports, name: str, path: Path) -> bool:
    """游戏目录里这个模块与 `System32` 的原版**是不是不同的东西**（被第三方换过）。

    ⚠️ **2026-10-05 升级：大小相同也要比内容。** 原先**只比大小** —— 于是"被换成同大小的
    另一份 dll"这种顶替**完全判不出来**，净化会把它当成"游戏自带"留在游戏目录里；
    而它照样会让进程里出现**同名不同路径的两份模块**（`d3d11.dll` 按 exe 目录优先加载到
    游戏目录那份，ReShade 却用完整路径 hook `System32` 那份）⇒ 图形 hook 打在"另一份"上、
    注入链错位（用户 2026-10-05 那份诊断包里，游戏目录就躺着一份 `dxgi.dll`）。
    现在：**大小不同 ⇒ 不同；大小相同再比 sha256**（1 MB 级文件，代价可忽略）。
    系统里没有这个名字时返回 False（不据此判定，免得误伤游戏自带的同名文件）。
    """
    original = ports.environment.system_module_path(name)
    if original is None:
        return False
    try:
        if ports.files.stat_size(original) != ports.files.stat_size(path):
            return True
    except OSError:
        return False
    return _file_digest(ports, original) != _file_digest(ports, path)


def _file_digest(ports, path: Path) -> str:
    """sha256（读不到返回空串，调用方据此判"算不出来"）。"""
    try:
        return ports.files.sha256(path)
    except OSError:
        return ""


def duplicate_of_system_module(ports, path: Path) -> bool:
    """这份同名模块是不是 `System32` 原版**一模一样的副本**（大小 + sha256 都相同）。

    为什么要单独判它（2026-10-05）：这种副本**不是**第三方注入 —— 净化**不该动它**
    （它可能就是启动器/游戏更新铺的，`verify_files.json` 还认它，搬走会让官方校验失败），
    但它会让进程里出现**同名不同路径的两份模块** ⇒ 注入链的 hook 可能打偏。
    所以口径是：**不搬，但要报**（诊断包里点名 + 建议）。判不出来（读不到 / System32 没这名字）
    一律 False —— 宁可漏报，不可误报。
    """
    original = ports.environment.system_module_path(path.name)
    if original is None:
        return False
    try:
        if ports.files.stat_size(original) != ports.files.stat_size(path):
            return False
    except OSError:
        return False
    left, right = _file_digest(ports, original), _file_digest(ports, path)
    return bool(left) and left == right


def is_third_party_proxy(ports, path: Path) -> str:
    """这个 DLL 是不是"第三方塞进游戏目录的 proxy"？返回血统（``""`` = 不是）。

    三条判据任一命中：
      ① 内容带我们生态的 loader 标记 → ``"sbm"`` / ``"poser"``；
      ② 内容带 **OptiScaler** 特征 → ``"optiscaler"``；
      ③ 名字是系统模块但**与 System32 原版不同** → ``"third-party"``
         （OptiScaler 用 `winhttp.dll` 顶替系统模块就是这一类；用户 2026-10-01 明确
         要求「一键还原游戏本体要**全部移走**」）。
    """
    origin = loader_kind(ports, path)
    if origin:
        return origin
    if looks_like_optiscaler(ports, path):
        return "optiscaler"
    if system_module_differs(ports, path.name, path):
        return "third-party"
    return ""


def optiscaler_present(ports, game_dir: Path | None, *,
                       plugin_dir: Path | None = None) -> dict[str, Any]:
    """游戏目录（含 `plugin\\`）里有没有 OptiScaler —— 给自检与诊断包用。

    返回 ``{"present": bool, "files": [相对路径…], "ini": bool}``。
    判定三路任一命中：① 同名配置/日志文件（`OptiScaler.ini` / `OptiScaler.log`）；
    ② 名单里的 proxy dll 内容带 OptiScaler 特征；③ proxy dll 与 System32 原版**不同**
    且旁边就有 OptiScaler 的 ini/log（避免把游戏自带的同名模块误判进来）。
    """
    result: dict[str, Any] = {"present": False, "files": [], "ini": False}
    if game_dir is None:
        return result
    game_dir = Path(game_dir)
    for name in _c.INJECTOR_DATA_NAMES:
        if ports.files.is_file(game_dir / name):
            result["ini"] = result["ini"] or name.endswith(".ini")
            result["files"].append(name)
    roots = [game_dir]
    if plugin_dir is None:
        plugin_dir = game_dir / _c.PLUGIN_DIR_NAME
    if ports.files.is_dir(Path(plugin_dir)):
        roots.append(Path(plugin_dir))
    for root in roots:
        for name in _c.LOADER_PROXY_MODULES:
            path = root / name
            if not ports.files.is_file(path):
                continue
            if looks_like_optiscaler(ports, path) or (
                result["ini"] and system_module_differs(ports, name, path)
            ):
                relative = f"{root.name}\\{name}" if root != game_dir else name
                if relative not in result["files"]:
                    result["files"].append(relative)
    result["present"] = bool(result["files"])
    return result


def native_dlss_present(ports, game_dir: Path | None) -> dict[str, Any]:
    """游戏是否**自带 DLSS**？

    返回 ``{"present": bool, "files": [命中的文件名…]}``。
    为什么要问这个：`dlss5-feed`（喂帧组件）自己的日志写着 —
    「this game runs NVIDIA Streamline (sl.interposer.dll): it has DLSS of its own …
      This project is for games WITHOUT DLSS — use the game's own DLSS with OptiScaler,
      and remove dlss5-feed.addon64」。也就是说**自带 DLSS 的游戏上它多余**，留着会与游戏
    自己的 DLSS（以及第三方 NGX 注入器）抢同一条 NGX 链路。用户 2026-10-01 要求
    「游戏自带 DLSS 时自动停用喂帧组件」（默认开启、设置页可关）。
    """
    result: dict[str, Any] = {"present": False, "files": []}
    if game_dir is None:
        return result
    game_dir = Path(game_dir)
    for name in _c.NATIVE_DLSS_FILES:
        try:
            if ports.files.is_file(game_dir / name):
                result["files"].append(name)
        except OSError:
            continue
    result["present"] = bool(result["files"])
    return result


def injection_scan_roots(ports, game_dir: Path | None) -> list[Path]:
    """检查注入物时要看的目录：**游戏根 + 已存在的含 exe 子目录**（有界、不递归）。

    顺序稳定（根在最前），调用方据此拼"相对游戏目录"的展示路径。

    为什么需要（2026-10-07 实测）：Windows 解析非 KnownDLL 时**先找"应用程序所在目录"**，
    所以游戏目录下任何一个**含 exe 的子目录**都是有效的劫持位。第三方一键工具
    `dlss5oneclick 0.13.20` 把反作弊的服务程序认成了游戏主程序（它自己的报告里写着
    `wrong exe picked, or a launcher starts a different one`），于是把整套 ReShade
    （`dxgi.dll` 5,592,064 B + `ReShade.ini` + `reshade-shaders\\`）装进了
    `<game>\\AntiCheatExpert\\`；而审计只扫游戏根目录 ⇒ **13 份诊断包一份都没报过它**。
    """
    if game_dir is None:
        return []
    root = Path(game_dir)
    roots = [root]
    for name in _c.GAME_INJECTION_SCAN_DIRS:
        candidate = root / name
        try:
            if ports.files.is_dir(candidate) and candidate not in roots:
                roots.append(candidate)
        except OSError:
            continue
    return roots


def _resolve_game_dir(ports, config: Any, game_dir: Path | None = None) -> Path | None:
    if game_dir is not None:
        return Path(game_dir)
    return _detect.detect_game_dir(ports, config)


def audit_game_dir_injections(ports, config: Any, game_dir: Path | None = None) -> dict[str, Any]:
    """Report foreign injection artifacts that live in the game directory.

    ⚠️ 扫的是 `injection_scan_roots()`：**游戏根 + 含 exe 的子目录**（2026-10-09）。
    只看根目录会漏掉"反作弊目录里躺着一整套 ReShade"这类真实误装（见常量处的注释）。
    """
    target = _resolve_game_dir(ports, config, game_dir)
    if target is None:
        return {"ok": False, "message": msg("common.game_dir_not_found"),
                "suspicious": [], "disabled": []}

    suspicious: list[dict[str, Any]] = []
    disabled: list[dict[str, Any]] = []
    for root in injection_scan_roots(ports, target):
        for name in _c.LOADER_PROXY_MODULES:
            # 子目录里的条目要把目录名带出来 —— 否则用户看到 `dxgi.dll` 会以为说的是根目录。
            label = name if root == target else f"{root.name}/{name}"
            path = root / name
            if ports.files.is_file(path) and looks_like_loader_proxy(ports, path):
                backup = path.with_name(name + ".bak")
                suspicious.append({
                    "kind": "loader_proxy",
                    "name": label,
                    "path": str(path),
                    "size": ports.files.stat_size(path),
                    "backup": str(backup) if ports.files.is_file(backup) else None,
                    "detail": msg("reshade.loader_proxy_detail"),
                })
            parked = path.with_name(name + _c.LOADER_PROXY_DISABLED_SUFFIX)
            if ports.files.is_file(parked):
                backup = path.with_name(name + ".bak")
                disabled.append({
                    "kind": "loader_proxy",
                    "name": label,
                    "disabled": str(parked),
                    "original_present": ports.files.is_file(path),
                    "backup": str(backup) if ports.files.is_file(backup) else None,
                })

    plugin_dir = target / _c.PLUGIN_DIR_NAME
    if ports.files.is_dir(plugin_dir):
        for payload in ports.files.glob(plugin_dir, "*.dll"):
            suspicious.append({
                "kind": "plugin_payload",
                "name": payload.name,
                "path": str(payload),
                "size": ports.files.stat_size(payload),
                "backup": None,
                "detail": msg("reshade.plugin_payload_detail"),
            })
        for parked in ports.files.glob(plugin_dir, "*" + _c.PLUGIN_DISABLED_SUFFIX):
            original = plugin_dir / parked.name[: -len(_c.PLUGIN_DISABLED_SUFFIX)]
            disabled.append({
                "kind": "plugin_payload",
                "name": original.name,
                "disabled": str(parked),
                "original_present": ports.files.is_file(original),
                "backup": None,
            })

    return {
        "ok": not suspicious,
        "game_dir": str(target),
        "suspicious": suspicious,
        "disabled": disabled,
    }


def disable_game_dir_injections(ports, config: Any, game_dir: Path | None = None) -> dict[str, Any]:
    """Park loader proxies (and their ``plugin`` payloads) next to the game.

    The genuine module is restored from ``<name>.bak`` when such a backup
    exists, so the game directory returns to a state the official launcher can
    verify.  Everything is recorded in `runtime/game_dir_injections.json` so
    :func:`restore_game_dir_injections` can undo it.
    """
    target = _resolve_game_dir(ports, config, game_dir)
    if target is None:
        return {"ok": False, "message": msg("common.game_dir_not_found"), "disabled": [],
                "restored": [], "plugins": [], "warnings": []}

    disabled: list[str] = []
    restored: list[str] = []
    plugins: list[str] = []
    warnings: list[str] = []
    entries: list[dict[str, Any]] = []

    for root in injection_scan_roots(ports, target):
        for name in _c.LOADER_PROXY_MODULES:
            label = name if root == target else f"{root.name}/{name}"
            path = root / name
            if not ports.files.is_file(path) or not looks_like_loader_proxy(ports, path):
                continue
            # ⚠️ **不许"先 unlink 旧的 `.disabled` 再 rename"**（2026-10-04 修）：
            # 那个 `.disabled` 里很可能就是**游戏自带的原始 dll**，删掉就永久无主了。
            # 用"只增不删"的唯一名（备份只增不删）。
            parked = ports.files.unique_sibling(path.with_name(name + _c.LOADER_PROXY_DISABLED_SUFFIX))
            try:
                ports.files.rename(path, parked)
                disabled.append(str(parked))
            except OSError as exc:
                warnings.append(f"{label}: 无法重命名代理 DLL: {exc}")
                continue
            restored_from: str | None = None
            backup = path.with_name(name + ".bak")
            if ports.files.is_file(backup):
                try:
                    ports.files.copy(backup, path)
                    restored.append(str(path))
                    restored_from = str(backup)
                except OSError as exc:
                    warnings.append(f"{label}: 恢复原文件失败: {exc}")
            entries.append({
                "name": label,
                "disabled": str(parked),
                "restored_from": restored_from,
            })

    plugin_dir = target / _c.PLUGIN_DIR_NAME
    if ports.files.is_dir(plugin_dir):
        for payload in ports.files.glob(plugin_dir, "*.dll"):
            # 同上：不删旧副本，取唯一名（原来 `parked.unlink()` 会把上一份原件删掉）
            parked = ports.files.unique_sibling(
                payload.with_name(payload.name + _c.PLUGIN_DISABLED_SUFFIX))
            try:
                ports.files.rename(payload, parked)
                plugins.append(str(parked))
            except OSError as exc:
                warnings.append(f"{payload.name}: 无法重命名插件 DLL: {exc}")

    if entries or plugins:
        data = {
            "game_dir": str(target),
            "entries": entries,
            "plugins": plugins,
        }
        manifest_path = _paths.injection_manifest_path(config)
        try:
            # ⚠️ 原子写（2026-10-04）：这份清单是"被停用的注入文件怎么还回去"的唯一依据，
            # 写到一半被杀就成了半截 JSON ⇒ 还原时会当"清单损坏"直接失败。
            ports.files.write_json(manifest_path, data)
        except OSError as exc:
            warnings.append(f"写入清单失败: {exc}")

    return {
        "ok": not warnings,
        "game_dir": str(target),
        "disabled": disabled,
        "restored": restored,
        "plugins": plugins,
        "warnings": warnings,
    }


def restore_game_dir_injections(ports, config: Any) -> dict[str, Any]:
    """Undo :func:`disable_game_dir_injections` using its manifest.

    ⚠️⚠️ **清单里的路径必须先过"在游戏目录内"这一关**（2026-10-04 修的 P1）：
    `parked` / `target` 全部直接来自 manifest 字符串，原来**没有任何校验** ——
    清单被改坏、或从别处拷来的清单，就能让这里 `unlink()`/`rename()` **任意路径的文件**。
    对照 `game_clean.restore()` 早就有 `is_relative_to(game_dir)` 的判断，这里漏了。
    另外"大小相同才删"的保护曾被紧随其后的 `if target.exists(): unlink()` **完全抹掉**
    （死逻辑），现在改成：**大小一致才认为"这是我们自己放的那份"并删掉，否则保留**
    （那是用户/游戏自己写的新文件，删了就是数据丢失）。
    """
    manifest_path = _paths.injection_manifest_path(config)
    if not ports.files.is_file(manifest_path):
        return {"ok": False, "message": msg("reshade.no_injection_manifest"),
                "restored": [], "warnings": []}
    try:
        data = json.loads(ports.files.read_text(manifest_path, encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"ok": False, "message": msg("reshade.manifest_read_failed", error=exc),
                "restored": [], "warnings": []}

    game_dir_raw = str(data.get("game_dir") or "")
    game_dir = Path(game_dir_raw) if game_dir_raw else None

    def _inside(path: Path) -> bool:
        """这个路径落在记录的游戏目录里吗（没有记录游戏目录时不放行）。"""
        if game_dir is None:
            return False
        try:
            return ports.files.resolve(path).is_relative_to(ports.files.resolve(game_dir))
        except (OSError, ValueError):
            return False

    restored: list[str] = []
    warnings: list[str] = []
    for entry in data.get("entries", []):
        if not isinstance(entry, dict):
            continue
        parked = Path(str(entry.get("disabled") or ""))
        if not ports.files.is_file(parked):
            continue
        # ⚠️ 名字推导要**容忍唯一名后缀**（2026-10-04）：`disable_*` 现在用
        # "只增不删"的名字，冲突时会变成 `x.dll.endfieldmodcontroller.disabled-1`
        # —— 直接按固定后缀切片会得到 `x.dll.endfieldmodcontroller.disabled-1`（切错）。
        name = _rules.strip_disable_suffix(parked.name, _c.LOADER_PROXY_DISABLED_SUFFIX)
        target = parked.with_name(name)
        if not (_inside(parked) and _inside(target)):
            warnings.append(f"{name}: 清单里的路径不在游戏目录内，已跳过（{parked}）")
            continue
        restored_from = entry.get("restored_from")
        try:
            if ports.files.is_file(target) and restored_from:
                backup = Path(str(restored_from))
                # 大小一致 ⇒ 这份就是我们（或系统补回的模块）放下的，可以覆盖；
                # 不一致 ⇒ 游戏/用户后来自己写了新内容，**保留它**并如实说明。
                if ports.files.is_file(backup) and (
                        ports.files.stat_size(target) == ports.files.stat_size(backup)):
                    ports.files.unlink(target)
                else:
                    warnings.append(f"{name}: 游戏目录里已有一份同名文件，内容与记录不同，未覆盖")
                    continue
            ports.files.rename(parked, target)
            restored.append(str(target))
        except OSError as exc:
            warnings.append(f"{name}: {exc}")
    for item in data.get("plugins", []):
        parked = Path(str(item))
        if not ports.files.is_file(parked):
            continue
        target = parked.with_name(_rules.strip_disable_suffix(parked.name, _c.PLUGIN_DISABLED_SUFFIX))
        if not (_inside(parked) and _inside(target)):
            warnings.append(f"{target.name}: 清单里的路径不在游戏目录内，已跳过")
            continue
        try:
            if ports.files.exists(target):
                ports.files.unlink(target)
            ports.files.rename(parked, target)
            restored.append(str(target))
        except OSError as exc:
            warnings.append(f"{target.name}: {exc}")

    if not warnings:
        try:
            ports.files.unlink(manifest_path)
        except OSError:
            pass
    return {"ok": not warnings, "restored": restored, "warnings": warnings}
