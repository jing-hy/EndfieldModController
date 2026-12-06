# SPDX-License-Identifier: AGPL-3.0-only
"""SecondaryMotion（乳摇 / 次级运动管理器）集成。

这个第三方工具靠替换游戏目录里的两个 proxy DLL 注入自己的 loader，再由 loader
加载 ``plugin\\sbm.dll``：

    d3dcompiler_47.dll  (proxy, 十几 KB)  +  d3dcompiler_47.dll.bak  (原版)
    vulkan-1.dll        (proxy, 几十 KB)  +  vulkan-1.dll.bak        (原版)
    plugin\\sbm.dll     (插件本体, 由 loader 加载)

本模块只做四件事：报状态、缺了就补齐、一键卸掉、启动它自己的 Manager.exe。
所有写入都是可回滚的（原版一律留 ``.bak``）。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Callable

from .config import AppConfig

PROXY_NAMES = ("d3dcompiler_47.dll", "vulkan-1.dll")
# 正版系统 DLL 都是几 MB，proxy 只有十几~几十 KB
PROXY_MAX_SIZE = 200_000
PLUGIN_NAME = "sbm.dll"
# 插件被"开关"停用时的后缀（Poser 用它把 poser.dll 改名，而不是删除）
DISABLED_SUFFIXES = (".endfieldmodcontroller.disabled", ".mc_disabled")


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def game_dir(config: AppConfig) -> Path | None:
    from . import reshade_integration

    return reshade_integration.detect_game_dir(config)


def _tool_dir(config: AppConfig) -> Path | None:
    return config.secondary_motion_tool_dir


def _is_proxy(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size < PROXY_MAX_SIZE
    except OSError:
        return False

def _baseline_sha256(config: AppConfig | None, name: str) -> str:
    """基线里该文件的原版 sha256（没有基线 / 读不出来 → 空串）。"""
    if config is None:
        return ""
    try:
        from . import game_original

        manifest = game_original.read_manifest(config)
    except Exception:  # noqa: BLE001
        return ""
    for entry in (manifest or {}).get("files") or []:
        if str(entry.get("relative") or "").lower() == name.lower():
            return str(entry.get("sha256") or "").lower()
    return ""
def _sha256_of(path: Path) -> str:
    try:
        from . import fsutil

        return fsutil.sha256_file(path).lower()
    except OSError:
        return ""


def ensure_proxy_backup(game: Path, name: str,
                         log: Callable[[str], None] | None = None,
                         *, config: AppConfig | None = None) -> Path | None:
    """确保 `<game>\\<name>.bak` 里有一份**能证明是游戏原版**的副本，返回它。
    ★ 2026-12-02 重写：判据从「≥200 KB 就是原版」改成「**与 `game_original` 基线的
      sha256 一致**」。现场教训：故障机的 `vulkan-1.dll.bak` 是 1,695,280 B 的
      **System32 版**（与 System32 逐字节相同），照旧判据会被当成真原版放回去，
      游戏照样起不来；而 `.bak` 存在与否、大小多少，都证明不了它是游戏自带那份。
    返回 None 的语义没变：调用方**保留现状、不删 proxy**，并提示走官方校验。
    """
    backup = game / f"{name}.bak"
    expected = _baseline_sha256(config, name)
    if not expected:
        _log(log, f"{name}: 没有可信的原版基线（或基线里没有它）—— "
                  f"不认定 {backup.name} 是原版；要还原请用官方启动器的「校验/修复游戏文件」")
        return None
    try:
        if backup.is_file() and _sha256_of(backup) == expected:
            return backup
    except OSError:
        pass
    target = game / name
    try:
        if target.is_file() and _sha256_of(target) == expected:
            shutil.copy2(target, backup)
            _log(log, f"已备份游戏原版 {name} → {backup.name}（{backup.stat().st_size:,} B）")
            return backup
    except OSError as exc:
        _log(log, f"⚠ 备份 {name} 失败: {exc}")
        return None
    _log(log, f"{name}: 游戏目录里没有与基线一致的原版副本 —— **不拿 System32 / proxy 冒充原版**")
    return None


def _other_plugin_dlls(game: Path) -> list[str]:
    """`plugin\\` 下除 sbm.dll 之外的插件（**含被开关停用的那几份**）。

    存在的意义：两套 loader 都会加载 plugin 下**所有** dll，所以卸载乳摇时若还有
    别的插件在，就**不能**把 proxy 还原成系统原版（那会把对方一起废掉）。

    ⚠️ 2026-10-03 修（用户「mmd 的 Mod 的开关关了之后再点就打不开了」的根因之一）：
    以前只看 `*.dll`，而 Endfield Poser 被开关停用时叫
    `poser.dll.endfieldmodcontroller.disabled` ⇒ 乳摇卸载**看不见它** ⇒ 把
    d3dcompiler_47 / vulkan-1 还原成系统原版 ⇒ **Poser 的底座被顺手拆掉** ——
    之后哪怕把 poser.dll 改回名字，游戏里也永远不加载（还得靠 `poser.ensure_loader` 再补）。
    **停用的插件也算"还在"**，保留 loader 才是安全的。
    """
    found: list[str] = []
    try:
        entries = sorted((game / "plugin").iterdir())
    except OSError:
        return []
    for item in entries:
        try:
            if not item.is_file():
                continue
        except OSError:
            continue
        name = item.name.lower()
        if name.startswith(PLUGIN_NAME.lower()):
            continue                              # 乳摇自己（含它的残渣）
        if name.endswith(".dll"):
            found.append(item.name)
            continue
        for suffix in DISABLED_SUFFIXES:
            if name.endswith(suffix) and name[: -len(suffix)].endswith(".dll"):
                found.append(item.name[: -len(suffix)])   # 报原文件名，日志好读
                break
    return found


def status(config: AppConfig) -> dict[str, Any]:
    """工具 / 注入 / 运行时的当前状态，供 UI 显示。

    `mode` 是 2026-12-02 加的：`extra_library` = 由 XXMI 注入库加载（游戏目录不动），
    `proxy` = 老路子。两种模式下 `injected` 的判据不同（见下）。
    """
    extra_target = _extra_library_target(config)
    root = config.secondary_motion_root
    tool = _tool_dir(config)
    exe = config.secondary_motion_exe
    result: dict[str, Any] = {
        "tool_root": str(root) if root else "",
        "tool_dir": str(tool) if tool else "",
        "manager_exe": str(exe) if exe else "",
        "manager_exists": bool(exe and exe.is_file()),
        "tool_version": _tool_version(root) if root else "",
        "pack_version": _pack_version(tool) if tool else "",
        "game_dir": "",
        "mode": "extra_library" if extra_target is not None else "proxy",
        "dll_path": str(extra_target) if extra_target is not None else "",
        "dll_exists": bool(extra_target and extra_target.is_file()),
        "proxies": {},
        "injected": bool(extra_target and extra_target.is_file()),
        "plugin_exists": False,
        "backup_ok": False,
        # 谁在提供 loader（proxy）："sbm" / "poser" / ""。2026-10-01 起 Endfield Poser
        # 也用同一套 proxy + `plugin\*.dll` 机制，两个插件可能共用同一份 proxy。
        "loader_owner": "",
        "other_plugins": [],
        "runtime": {},
        "log_tail": [],
    }
    game = game_dir(config)
    if game is None:
        return result
    result["game_dir"] = str(game)

    for name in PROXY_NAMES:
        target = game / name
        backup = game / f"{name}.bak"
        installed = _is_proxy(target)
        result["proxies"][name] = {
            "installed": installed,
            "size": target.stat().st_size if target.is_file() else 0,
            "backup": backup.is_file(),
        }
    if extra_target is None:
        result["injected"] = all(item["installed"] for item in result["proxies"].values())
    else:
        # 注入库模式：proxy 与本方式无关，判据只看"要注入的那份 DLL 在不在"
        result["injected"] = bool(result["dll_exists"])
    result["backup_ok"] = all(item["backup"] for item in result["proxies"].values())

    # 谁在提供 loader：Endfield Poser 也用同一套 proxy + `plugin\*.dll` 机制，
    # 两个插件可以共用一份 proxy（谁提供都能把对方的插件 DLL 加载起来）。
    from . import reshade_integration

    kind_fn = getattr(reshade_integration, "loader_kind", None)
    result["loader_owner"] = kind_fn(game / PROXY_NAMES[0]) if callable(kind_fn) else ""
    result["other_plugins"] = _other_plugin_dlls(game)

    plugin = game / "plugin" / PLUGIN_NAME
    result["plugin_exists"] = plugin.is_file()

    # ★ 2026-12-06：注入库模式下插件读的是 sbm.dll 上一级那个数据根（见 _plugin_data_root），
    #   判据必须跟着它走，否则"数据未就绪/未注入"永远报错。
    data_dir = _plugin_data_root(config, game) / "SecondaryMotion"
    # 插件是在**数据根**里读自己的配置的。少了 data\characters.default.json 它会直接
    # `FAIL: initial config invalid -> DISABLED_SAFE` 自我禁用 —— 表现就是"管理器显示
    # 游戏未启动、游戏里也没效果"，而 proxy 与 plugin\sbm.dll 其实都装好了
    # （2026-09-27 实测踩到：只装那两个文件是不够的）。
    result["data_ready"] = (data_dir / "data" / "characters.default.json").is_file()

    data_dir = _plugin_data_root(config, game) / "SecondaryMotion"
    status_file = data_dir / "runtime" / "runtime_status.json"
    if status_file.is_file():
        try:
            # ⚠️ 这些 json 都是**外部程序写的**（插件 / 上游工具包 / 乳摇管理器），
            #    一律按 `utf-8-sig` 读：PowerShell 5.1 的 `-Encoding UTF8` 会写 BOM，
            #    按 `utf-8` 读会抛 UnicodeDecodeError/JSONDecodeError 被吞成"空配置"
            #    （Poser 安装记录就是这么被误判成"缺失"的，2026-10-02 定位）。
            #    utf-8-sig 对无 BOM 文件与 utf-8 完全等价。
            payload = json.loads(status_file.read_text(encoding="utf-8-sig"))
            payload["age_s"] = round(time.time() - status_file.stat().st_mtime, 1)
            result["runtime"] = payload
        except (OSError, ValueError):
            result["runtime"] = {}
    log_file = game / "plugin" / "sbm_log.txt"
    if log_file.is_file():
        try:
            lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
            result["log_tail"] = lines[-6:]
        except OSError:
            pass
    return result


def _version_from_name(name: str) -> str:
    """从 ShakingBreastManager-v2.3.5-ZH-win-x64 这种目录名里抠版本号。"""
    import re

    match = re.search(r"[vV](\d+(?:\.\d+)+)", name or "")
    return match.group(0) if match else ""


def _tool_version(root: Path | None) -> str:
    """版本优先读目录里的 version.txt（内嵌副本靠它记住发布版本号），再退回目录名。"""
    if root is None:
        return ""
    for base in (root, root / "SecondaryMotion"):
        version_file = base / "version.txt"
        if version_file.is_file():
            try:
                text = version_file.read_text(encoding="utf-8", errors="replace").strip()
            except OSError:
                text = ""
            if text:
                return text
    return _version_from_name(root.name)


def _pack_version(tool_dir: Path | None) -> str:
    if tool_dir is None:
        return ""
    exe = tool_dir / "SecondaryMotion.Manager.exe"
    if not exe.is_file():
        return ""
    version_file = tool_dir / "version.txt"
    if version_file.is_file():
        return version_file.read_text(encoding="utf-8", errors="replace").strip()
    return ""


def _assets_root(config: AppConfig | None = None) -> Path:
    """随包分发的资产根目录（`<数据根>/assets`）。

    ⚠️ **不能用 `Path(__file__).resolve().parents[1]`** —— 打包成单文件 exe 之后
    `__file__` 指向 PyInstaller 的临时解压目录（`sys._MEIPASS`），而 `assets` 既没打进
    exe、也不在那个临时目录里，于是 **exe 版永远报「找不到 sbm 注入源」**，表现为
    「自动安装不会装 sbm」（用户 2026-09-29 实测反馈）。源码运行时路径恰好是对的，
    所以这个 bug 一直没暴露。

    `assets` 和 `config.json` / `runtime` / `library` 一样位于**数据根**（exe 所在目录），
    所以优先用 `config.base_dir`，找不到才回退到源码布局。
    """
    if config is not None:
        base = getattr(config, "base_dir", None)
        if base is not None:
            # ⚠️ **即使 `assets` 还不存在也要返回它**（2026-10-01 修）：早先这里加了
            # `is_dir()` 判断，于是在"数据根还没有 assets"（恰恰是最需要靠下载补上、
            # 也最需要往里写数据的那一刻）会退回 `_MEIPASS\assets` —— 调用方（如
            # `sbm_data_sync`）就会把数据写进 PyInstaller 的**临时解压目录**，退出即丢。
            # 真实诊断包日志实测：写到 `…\Temp\_MEI00004bdc2\assets\secondary_motion\data`。
            return Path(base) / "assets"
    return Path(__file__).resolve().parents[1] / "assets"


def _source_candidates(config: AppConfig) -> list[Path]:
    """sbm 部署源的候选列表（按优先级）：**随包 assets 优先**，其次乳摇工具目录。

    为什么改成"逐文件挑选"（2026-09-29 端到端实测）：一开始写的是"选一个源"，
    结果测试环境里**工具目录存在但内容不全**（只有插件本体、没有 data/presets）→
    整个源被判成工具目录、assets 反而没被用上 → `characters.default.json` 补不进去。
    所以改为：每个文件各自在候选列表里找**第一个存在的**，两个源互补。
    """
    candidates: list[Path] = [_assets_root(config) / "secondary_motion"]
    tool = _tool_dir(config)
    if tool is not None:
        candidates.append(tool)
    return [candidate for candidate in candidates if candidate.is_dir()]


def _pick(candidates: list[Path], *relative: str) -> Path | None:
    """在候选源里找第一个存在的文件，例如 `_pick(cands, "plugin", "sbm.dll")`。"""
    for base in candidates:
        path = base.joinpath(*relative)
        if path.is_file():
            return path
    return None


def _same_file(left: Path, right: Path) -> bool:
    """两份文件内容是否一致（先比大小、再比字节；插件本体 ~139 KB，开销可忽略）。"""
    try:
        if left.stat().st_size != right.stat().st_size:
            return False
        return left.read_bytes() == right.read_bytes()
    except OSError:
        return False


def _backup_plugin(path: Path) -> Path | None:
    """给将被替换的插件留一份**只增不删**的备份（名字唯一，绝不覆盖上一次那份）。"""
    from . import fsutil

    try:
        target = fsutil.unique_sibling(path.with_name(path.name + ".bak"))
        shutil.copy2(path, target)
        return target
    except OSError:
        return None


def _extra_library_target(config: AppConfig) -> Path | None:
    """乳摇改走「XXMI 注入库」时 `sbm.dll` 的部署目标；留空 = 仍旧用 proxy 方式。

    这是"切割"的唯一开关（见 `config.secondary_motion_dll`）：只回答"往哪放"，
    不判断文件在不在 —— 文件由 :func:`ensure_extra_library_dll` 负责部署。

    ★ 2026-12-06（上游源码核对）：目标是**固定**在 `<游戏目录>/plugin/sbm.dll`。
    上游 `src/runtime/runtime_paths.h` 的 `RuntimePathsInit()` 把数据根写死成
    "sbm.dll 自身路径**上溯两级** + `SecondaryMotion`"（注释原文：
    `<game root>/plugin/sbm.dll -> <game root>/SecondaryMotion/`）。
    所以 DLL 一旦被铺到游戏目录之外（例如 `<数据根>/sbm/sbm.dll`），插件就会去读
    `<数据根>/SecondaryMotion`，而管理器（settings.json）仍指向游戏目录 —— 两边
    分叉，插件随即 `DISABLED_SAFE`。这里把旧路径统一迁回游戏目录；留空仍是 proxy 模式。
    """
    value = str(getattr(config, "secondary_motion_dll", "") or "").strip()
    if not value:
        return None
    try:
        target = config.resolve_path(value)
    except Exception:  # noqa: BLE001
        return None
    game = game_dir(config)
    if game is None:
        return target
    required = game / "plugin" / PLUGIN_NAME
    try:
        if target.resolve() == required.resolve():
            return target
    except OSError:
        pass
    return required


def _plugin_data_root(config: AppConfig, game: Path) -> Path:
    """插件（`sbm.dll`）**自己去读**的那个数据根（`<root>/SecondaryMotion` 的 `<root>`）。

    ★ 2026-12-06 现场（`plugin/sbm_log.txt`）：注入库模式下 sbm 用**自身 DLL 路径的上一级**
    当数据根 —— `D:/zmdmod/modtest/sbm/sbm.dll` ⇒ 它去找
    `D:/zmdmod/modtest/SecondaryMotion/runtime/config.json`；而本模块一直把数据写到
    **游戏目录**的 `SecondaryMotion/` ⇒ sbm 读不到配置，一启动就
    `FAIL: initial config invalid -> DISABLED_SAFE`（用户看到的就是「乳摇没生效」）。

    proxy 模式（`secondary_motion_dll` 留空）下 sbm 在 `<game>/plugin/sbm.dll`，
    上一级正好是游戏目录 ⇒ 数据根不变。
    """
    target = _extra_library_target(config)
    if target is not None:
        return target.parent.parent
    return game


def _sync_manager_data(config: AppConfig, game: Path, data_root: Path,
                       log: Callable[[str], None] | None = None) -> list[str]:
    """把**管理器那份**（游戏目录 `SecondaryMotion/`）里更重要的用户数据同步到插件数据根。

    为什么需要：注入库模式下插件读的是 `data_root`，而用户在「乳摇管理器」里调参改的是
    游戏目录那份（管理器的 `game_data_dir` 指向游戏目录）。不同步 = 用户怎么调都不生效。
    只复制**目标缺失或源更新**的文件，绝不反向覆盖（插件运行时会写 runtime_status.json，
    那是它自己的状态，不该倒灌回管理器）。
    """
    from_game = game / "SecondaryMotion"
    to_root = data_root / "SecondaryMotion"
    if from_game.resolve() == to_root.resolve() or not from_game.is_dir():
        return []
    preset = "Default"
    cfg_file = from_game / "runtime" / "config.json"
    if cfg_file.is_file():
        try:
            payload = json.loads(cfg_file.read_text(encoding="utf-8-sig"))
            preset = str((payload or {}).get("active_preset") or preset)
        except (OSError, ValueError):
            pass
    relatives = ["data/characters.default.json", "runtime/config.json",
                 f"presets/{preset}.json"]
    synced: list[str] = []
    for relative in relatives:
        src = from_game / relative.replace("/", os.sep)
        dst = to_root / relative.replace("/", os.sep)
        try:
            if not src.is_file():
                continue
            if dst.is_file() and dst.stat().st_mtime >= src.stat().st_mtime:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            synced.append(relative)
        except OSError as exc:
            _log(log, f"WARN 同步乳摇数据 {relative} 失败: {exc}")
    return synced

def ensure_extra_library_dll(config: AppConfig,
                             log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把 `sbm.dll` 部署到注入库那条路径（`<游戏目录>/plugin/sbm.dll`，见 `_extra_library_target`）。

    为什么必须单独一步：XXMI 的 `extra_libraries` 是按**绝对路径**列 DLL 的，而
    `launcher.ensure_injections` 写这份列表**早于** `initialize.ensure_all` ——
    文件不在就列不进去 ⇒ 第一次启动会漏注入。所以部署要在写注入库之前先跑一次。
    """
    target = _extra_library_target(config)
    if target is None:
        return {"ok": True, "skipped": "proxy_mode", "changed": False, "path": "", "message": ""}
    source = _pick(_source_candidates(config), "plugin", PLUGIN_NAME)
    if source is None:
        message = ("找不到 sbm.dll 注入源（assets/secondary_motion 与乳摇工具目录都没有）"
                   "—— 乳摇这次不会生效")
        _log(log, "WARN " + message)
        return {"ok": False, "changed": False, "path": str(target), "message": message}
    if target.is_file() and _same_file(source, target):
        return {"ok": True, "changed": False, "path": str(target), "message": ""}
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file():
            _backup_plugin(target)      # 只增不删：换错了能放回去
        shutil.copy2(source, target)
    except OSError as exc:
        message = f"部署 sbm.dll 到 {target} 失败: {exc}"
        _log(log, "WARN " + message)
        return {"ok": False, "changed": False, "path": str(target), "message": message}
    message = f"乳摇改为经注入库加载：{target}（上游要求 sbm.dll 位于游戏目录 plugin/，数据根随之为游戏目录）"
    _log(log, message)
    return {"ok": True, "changed": True, "path": str(target), "message": message}


def ensure_injection(config: AppConfig, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """补齐乳摇注入。已装的不动，缺失才补。

    两种模式（由 `secondary_motion_dll` 决定，见 :func:`_extra_library_target`）：
      * **注入库模式**（该字段有值）：只部署 `sbm.dll` 到那条路径 —— 游戏目录
        **一个文件都不动**（2026-12-02 用户拍板「切割」）；
      * **proxy 模式**（留空）：两个 loader proxy + `plugin\\sbm.dll`，老路子。
    两种模式都要装插件数据（`SecondaryMotion\\` 下的 characters/presets/config）。
    """
    actions: list[str] = []
    warnings: list[str] = []

    # ⚠️ **这一步必须放在所有提前 return 之前**。它给管理器预写 `settings.json`
    # （记住游戏目录），与"注入源找不找得到"毫无关系；原先挂在函数末尾，于是
    # "找不到 sbm 注入源"那次提前 return 时**根本没写**，用户打开管理器仍然被要求
    # 选文件夹（2026-09-29 实测：从零安装后的工具目录里没有 settings.json）。
    settings_state = ensure_manager_settings(config)
    if settings_state.get("changed"):
        actions.append(str(settings_state.get("message") or "写入乳摇管理器 settings.json"))
    elif not settings_state.get("ok"):
        warnings.append(str(settings_state.get("message")))

    # ★ 2026-12-02 切割：注入库模式只需要随包 `assets` 里的 `sbm.dll`，
    #   **不依赖乳摇工具目录**（管理器没装也能注入）。
    extra_target = _extra_library_target(config)
    # 2026-11-28：**工具目录没有 ⇒ 这次不铺**（管理器 / 数据 / 更新源都不在，铺了也没法用），
    # 但**只跳过、不改动游戏目录里的任何东西** —— 以前这里会调 `remove_injection()` 把已经
    # 铺着的 proxy 拆掉、把 `plugin\sbm.dll` 删掉，而那份 proxy 可能是**上一个人装的**、
    # 或者用户正靠它用 Poser（两者共用同一个 loader）。乳摇是**独立加载**的，
    # 拆不拆只应由用户点「清理游戏目录注入」决定。
    tool_dir = _tool_dir(config)
    if tool_dir is None and extra_target is None:
        message = ("没有找到乳摇工具目录 —— 这次跳过乳摇注入（游戏目录里的文件一个都没动）")
        _log(log, message)
        return {"ok": True, "skipped": "no-tool-dir", "message": message,
                "actions": actions, "warnings": warnings}

    candidates = _source_candidates(config)
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": "未定位到游戏目录", "actions": actions, "warnings": warnings}
    if not candidates:
        return {
            "ok": False,
            "message": "找不到 sbm 注入源（assets/secondary_motion 与乳摇工具目录都不存在）",
            "actions": actions,
            "warnings": warnings,
        }

    # ★ 2026-12-02 用户拍板「切割」：(`secondary_motion_dll` 填了路径时) 乳摇由
    #   **XXMI 注入库**在进程启动时注入 `sbm.dll`，游戏目录里的
    #   `d3dcompiler_47.dll` / `vulkan-1.dll` **一个都不动**。
    #   留空则走老路子（各自 loader proxy），见下面的 2026-11-28 注释。
    if extra_target is not None:
        deployed = ensure_extra_library_dll(config, log=log)
        if deployed.get("changed"):
            actions.append(str(deployed.get("message")))
        elif not deployed.get("ok"):
            warnings.append(str(deployed.get("message")))
        else:
            actions.append(f"乳摇经 XXMI 注入库加载（游戏目录未改动）：{extra_target}")
        for name in PROXY_NAMES:
            if _is_proxy(game / name):
                warnings.append(
                    f"游戏目录里仍有 {name} 的 loader proxy —— 这次不动它"
                    f"（基线可信时可用「备份并净化游戏目录」还原；"
                    f"否则请用官方启动器的「校验 / 修复游戏文件」换回原版）")
    # ⚠️ 2026-11-28（用户口径：「**sbm 本来就是独立加载的，应该保持独立加载**」）：
    #    留空 `secondary_motion_dll` 时乳摇继续用**自己的 loader proxy** 独立加载 ——
    #    不在启动时自动把已铺的 proxy 拆掉（那是改变用户现状；顶替状态下有些人
    #    一直用得正常）。要拆只有用户自己点「清理游戏目录注入」时才拆。
    for name in PROXY_NAMES:
        if extra_target is not None:
            break            # 注入库模式：不铺 proxy（切割的全部意义）
        target = game / name
        source = _pick(candidates, "plugin", name)
        if source is None:
            warnings.append(f"注入源缺少 {name}，跳过")
            continue
        if _is_proxy(target):
            continue
        if target.is_file():
            backup = game / f"{name}.bak"
            if not backup.is_file():
                shutil.copy2(target, backup)
                actions.append(f"备份原版 {name} -> {name}.bak")
        elif (game / f"{name}.bak").is_file():
            # 原版已在 .bak，直接放 proxy
            pass
        try:
            shutil.copy2(source, target)
            actions.append(f"安装注入 {name}")
        except OSError as exc:
            warnings.append(f"写入 {name} 失败: {exc}")

    plugin_target = game / "plugin" / PLUGIN_NAME
    plugin_source = _pick(candidates, "plugin", PLUGIN_NAME)
    # ⚠️⚠️ **不能只"缺了才铺"**（2026-10-05 用户实测暴露的问题）。
    #
    # 原逻辑是 `if not plugin_target.is_file()`，于是**游戏目录里那份一旦存在就永不再更新**
    # —— 用户把乳摇工具包更新到 3.1.2（插件本体 108 KB → 142 KB）之后，游戏里跑的仍然是
    # 旧的 108 KB。两条硬证据：① `plugin\sbm.dll` 大小一直是 108,032；② v3 的迁移标记
    # `SecondaryMotion\data\.jump_defaults_v3` 从未生成（说明新插件从没在游戏里跑过）
    # ⇒ 新版的跳跃 / 惯性系统一律进不去。
    #
    # 现在补一条：**源里那份与游戏目录里那份内容不同 ⇒ 备份旧的、换上**。
    # 源本身仍是"随包 assets 优先、乳摇工具目录其次"（`_source_candidates`），
    # 而随包那份就是照上游 3.2.1 取的，所以两条路都通向同一个新版。
    if extra_target is None and plugin_source is not None and (
        not plugin_target.is_file() or not _same_file(plugin_source, plugin_target)
    ):
        plugin_target.parent.mkdir(parents=True, exist_ok=True)
        replacing = plugin_target.is_file()
        if replacing:
            # 备份**只增不删**（复用全项目统一的不覆盖命名），换错了能放回去。
            backup = _backup_plugin(plugin_target)
            if backup is not None:
                actions.append(f"备份旧插件 {PLUGIN_NAME} -> {backup.name}")
            else:
                warnings.append(f"备份旧 {PLUGIN_NAME} 失败（仍继续替换）")
        try:
            shutil.copy2(plugin_source, plugin_target)
            actions.append(
                f"更新插件 plugin\\{PLUGIN_NAME}（换了新版）" if replacing
                else f"安装插件 plugin\\{PLUGIN_NAME}")
        except OSError as exc:
            warnings.append(f"写入 plugin\\{PLUGIN_NAME} 失败: {exc}")

    # 插件的数据目录也必须保证在位，否则插件启动即自我禁用（见 status() 的注释）。
    # 只补"缺失的关键文件"，不覆盖用户已有的 presets / 调参结果。
    # ★ 2026-12-06：注入库模式下插件读的是 sbm.dll 上一级的数据根，不是游戏目录 ——
    #   先把管理器（游戏目录）那份更新的用户数据同步过去，再把插件要的文件补齐。
    data_root = _plugin_data_root(config, game)
    if extra_target is not None:
        for relative in _sync_manager_data(config, game, data_root, log=log):
            actions.append(f"同步乳摇用户数据 → 插件数据根: {relative}")
    data_dir = data_root / "SecondaryMotion"
    default_chars = data_dir / "data" / "characters.default.json"
    if not default_chars.is_file():
        source_default = _pick(candidates, "data", "characters.default.json")
        if source_default is not None:
            default_chars.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_default, default_chars)
            actions.append("安装插件数据 SecondaryMotion\\data\\characters.default.json")
        else:
            warnings.append("注入源缺少 data\\characters.default.json，插件会因配置无效自我禁用")
    # 预设也要在位：sbm 按 runtime\\config.json 里的 active_preset 去读 presets\\<名字>.json，
    # 缺了同样是"配置无效 → DISABLED_SAFE"（2026-09-29 补齐）。
    preset = data_dir / "presets" / "Default.json"
    if not preset.is_file():
        source_preset = _pick(candidates, "presets", "Default.json")
        if source_preset is not None:
            preset.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_preset, preset)
            actions.append("安装插件预设 SecondaryMotion\\presets\\Default.json")
    runtime_cfg = data_dir / "runtime" / "config.json"
    # **文件在、但 enabled 是 false 也要纠正** —— 用户 2026-09-29 实测：工具目录里
    # 那份从发布包解出来的是 `{"enabled": false}`，只判断"文件是否存在"就会放过它，
    # 管理器与插件都因此不工作。
    runtime_data: dict[str, Any] = {}
    if runtime_cfg.is_file():
        try:
            loaded = json.loads(runtime_cfg.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                runtime_data = loaded
        except (OSError, ValueError):
            runtime_data = {}
    if not runtime_data.get("enabled"):
        runtime_data.update({
            "revision": runtime_data.get("revision") or 1,
            "enabled": True,
            "active_preset": runtime_data.get("active_preset") or "Default",
        })
        try:
            runtime_cfg.parent.mkdir(parents=True, exist_ok=True)
            runtime_cfg.write_text(
                json.dumps(runtime_data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8", newline="\n")
            actions.append("写入插件配置 SecondaryMotion\\runtime\\config.json（enabled=true）")
        except OSError as exc:
            warnings.append(f"写入插件配置失败: {exc}")

    # ③ **乳摇管理器自己用的那份也要有实体文件**（用户 2026-09-29 反馈「sbm 启动管理的
    #    时候还是显示请选择文件」）。原因：工具发布包里只带模板 ——
    #    `data\characters.default.template.json`、`presets\Default.template.json`，
    #    而管理器按 `runtime\config.json` 的 `active_preset` 去读 `presets\<名字>.json`，
    #    读不到就只能让用户手动"选择文件"。这里把模板**实例化**成实体文件：
    #    已存在的一律不动（不覆盖用户调过的参数与预设）。
    tool = _tool_dir(config)
    if tool is not None:
        for relative, template_relative in (
            (("data", "characters.default.json"), ("data", "characters.default.template.json")),
            (("presets", "Default.json"), ("presets", "Default.template.json")),
            (("presets", "User.json"), ("presets", "User.template.json")),
        ):
            target = tool.joinpath(*relative)
            if target.is_file():
                continue
            source = _pick(candidates, *relative)
            if source is None:
                candidate = tool.joinpath(*template_relative)
                source = candidate if candidate.is_file() else None
            if source is None:
                continue
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                actions.append(f"生成乳摇管理器文件 {target.name}（来自 {source.name}）")
            except OSError as exc:
                warnings.append(f"生成 {target.name} 失败: {exc}")
        tool_cfg = tool / "runtime" / "config.json"
        tool_data: dict[str, Any] = {}
        if tool_cfg.is_file():
            try:
                loaded = json.loads(tool_cfg.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    tool_data = loaded
            except (OSError, ValueError):
                tool_data = {}
        if not tool_data.get("enabled"):
            tool_data.update({
                "revision": tool_data.get("revision") or 1,
                "enabled": True,
                "active_preset": tool_data.get("active_preset") or "Default",
            })
            try:
                tool_cfg.parent.mkdir(parents=True, exist_ok=True)
                tool_cfg.write_text(
                    json.dumps(tool_data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
                actions.append("修正乳摇管理器 runtime\\config.json（enabled=true）")
            except OSError as exc:
                warnings.append(f"修正乳摇管理器配置失败: {exc}")

    for action in actions:
        _log(log, action)
    for warning in warnings:
        _log(log, f"WARN {warning}")
    return {
        "ok": not warnings,
        "actions": actions,
        "warnings": warnings,
        "injected": status(config)["injected"],
    }


def remove_injection(config: AppConfig, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """卸掉注入：删除 proxy、把 .bak 还原成正式 DLL、移除 plugin\\sbm.dll。"""
    actions: list[str] = []
    warnings: list[str] = []
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": "未定位到游戏目录", "actions": [], "warnings": []}

    others = _other_plugin_dlls(game)
    for name in PROXY_NAMES:
        target = game / name
        backup = game / f"{name}.bak"
        # 这个文件本来就不在（没注入过）⇒ 没有要还原的东西，直接跳过。
        # 否则会为一个"从未存在"的文件报"没有原版备份"，把 ok 判成 False。
        if not target.is_file() and not backup.is_file():
            continue
        # 2026-10-01：**plugin 里还有别的插件时保留 loader**。两套 loader（sbm / Poser）
        # 都会加载 `plugin\*.dll`，把 proxy 还原成系统原版等于把对方插件一起废掉；
        # 上游 Poser 的卸载向导在同样情形下也是"keeping loader"。
        if others:
            actions.append(f"保留 loader {name}（plugin 里还有其它插件：{', '.join(others)}）")
            continue
        # 2026-10-01 修（⑥）：**先恢复、后删除**，且两步各自独立 try —— 原先挤在
        # 同一个 try 里，`copy2` 失败就会留下"proxy 已删、原版未回"的半状态：
        # 游戏目录缺 d3dcompiler_47/vulkan-1，游戏直接起不来。
        # ⚠️ **缺原版备份时不许删 proxy**（2026-10-04 修；"失败保留原状"是红线）。
        # 原来的写法：`if backup.is_file(): 还原` —— 没有 `.bak` 就跳过还原，
        # 但紧接着的 `if _is_proxy(target): target.unlink()` **照样把 proxy 删了**，
        # 于是游戏目录"proxy 没了、原版也没回来" ⇒ 游戏直接起不来（历史事故）。
        # 现在：先把 `.bak` 补齐（System32 里就有现成的原版），补不到就
        # **保留注入不动**并如实报出来。
        if not backup.is_file():
            if ensure_proxy_backup(game, name, log, config=config) is None:
                warnings.append(
                    f"{name}: 没有原版备份（{backup.name}）且在系统里找不到同名原版 —— "
                    f"**保留注入不动**（删了就没法还原、游戏可能起不来；"
                    f"确实要还原请先手动留一份该文件的副本）"
                )
                continue
        try:
            from . import fsutil

            # ★ 2026-12-04：**内容已经一致就别重写**。
            #   原实现无条件 write_bytes_atomic ⇒ 只要游戏目录里还有 .bak、乳摇开关是关的，
            #   每次「一键启动」都会把 d3dcompiler_47.dll 原样重写一遍：内容不变、mtime 却变。
            #   交接里那条「启动后该文件 mtime 会变（内容不变）」的根因就是它（launch.log 里
            #   "已备份游戏原版 … → .bak" + "还原原版 …" 两行，时间戳与该文件 mtime 精确同秒）。
            payload = backup.read_bytes()
            current = target.read_bytes() if target.is_file() else b""
            if current == payload:
                actions.append(f"{name}: 已是原版内容，跳过写回")
                continue
            fsutil.write_bytes_atomic(target, payload)
            actions.append(f"还原原版 {name}")
        except OSError as exc:
            warnings.append(f"还原 {name} 失败（这次不删注入，保持游戏可用）: {exc}")
            continue
        try:
            if _is_proxy(target):
                target.unlink()
                actions.append(f"移除注入 {name}")
        except OSError as exc:
            warnings.append(f"处理 {name} 失败: {exc}")

    # 直接删掉 plugin\sbm.dll（以及历史遗留的 .mc_disabled 残渣），不留在游戏目录：
    # 工具目录里本来就有 sbm.dll 源文件，ensure_injection 随时能装回来，
    # 而在游戏目录留一份"已停用副本"会让「本体是否干净」永远判定不通过。
    plugin_dir = game / "plugin"
    if plugin_dir.is_dir():
        for candidate in sorted(plugin_dir.glob(f"{PLUGIN_NAME}*")):
            if not candidate.is_file():
                continue
            try:
                candidate.unlink()
                actions.append(f"移除 plugin\\{candidate.name}")
            except OSError as exc:
                warnings.append(f"移除 {candidate.name} 失败: {exc}")

    for action in actions:
        _log(log, action)
    for warning in warnings:
        _log(log, f"WARN {warning}")
    # 注：管理器那份 settings.json 已经在函数开头写过（那里不会因提前 return 被跳过），
    # 这里不再重复调用，避免把同一条 action 记两遍。
    return {"ok": not warnings, "actions": actions, "warnings": warnings}


def ensure_manager_settings(config: AppConfig) -> dict[str, Any]:
    """给乳摇管理器预写 `settings.json`，免掉"每次启动都要选游戏文件夹"。

    依据（反编译 `SecondaryMotion.Manager.dll` 的字符串表，2026-09-29）：
      * 它把用户选的游戏目录记在**自己目录下的 `settings.json`** 里，结构就只有两个字段
        —— 字符串表里能直接看到模板 `{ "game_data_dir": ..., "language": ... }`
        以及日志格式 `manager_dir:` / `settings.game_data_dir:` / `(none)`；
      * 缺这个字段时弹 `Msg_GameFolderRequired`，文案是
        "Select the game folder (the one containing Endfield.exe, e.g. ...\\Endfield Game)"；
      * 它自己的校验是"该目录里要有 `plugins\\`、`Endfield.exe` 或 `UnityPlayer.dll`"。
    用户 2026-09-29 反馈「sbm 还是要选文件夹」，而那个 settings.json 从没被写出来过，
    所以初始化时把检测到的游戏目录写进去。已有的 `settings.json` **保留其它字段**，
    只在缺失/为空时补 `game_data_dir`。
    """
    tool = _tool_dir(config)
    if tool is None:
        return {"ok": False, "message": "未找到乳摇工具目录"}
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": "未定位到游戏目录"}
    settings_path = tool / "settings.json"
    # ⚠️ `game_data_dir` 要的是**游戏目录下的 `SecondaryMotion` 数据目录**，不是游戏根目录！
    # 2026-09-29 实测：写成游戏根目录（`...\Endfield Game`）时管理器仍然弹「请选择游戏文件夹」；
    # 对照"用户手动选过一次"的原始包 `settings.json` 才知道正确值是
    # `<游戏目录>\SecondaryMotion`。（管理器界面上的提示语写的是"选含 Endfield.exe 的那层"，
    # 但它自己落盘时存的是数据目录 —— 别照提示语的语义写。）
    data_dir = game / "SecondaryMotion"
    data: dict[str, Any] = {}
    if settings_path.is_file():
        try:
            loaded = json.loads(settings_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError):
            data = {}
    current = str(data.get("game_data_dir") or "").strip()
    if current and Path(current) == data_dir:
        return {"ok": True, "changed": False, "path": str(settings_path),
                "message": "乳摇管理器的游戏目录已记录"}
    data["game_data_dir"] = str(data_dir)
    data.setdefault("language", "zh-CN")
    try:
        if settings_path.is_file():
            backup = settings_path.with_name(settings_path.name + ".bak")
            if not backup.is_file():
                shutil.copy2(settings_path, backup)
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        settings_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8", newline="\n")
    except OSError as exc:
        return {"ok": False, "message": f"写入 settings.json 失败: {exc}"}
    return {"ok": True, "changed": True, "path": str(settings_path),
            "message": f"已记录乳摇管理器的游戏目录: {game}"}


def launch_manager(config: AppConfig) -> dict[str, Any]:
    """启动它原生的 Manager.exe（保持工具自身界面不变）。

    ★ 2026-12-06（上游源码核对）：管理器只有在 `settings.game_data_dir` **下面存在 `data`
    子目录**时才不弹「选择游戏目录」——`Manager/App.xaml.cs` 的首次运行判据是
    `Directory.Exists(Path.Combine(GameDataDir, "data"))`。而启动前净化会把游戏目录的
    `SecondaryMotion/` 整个搬走（`PLUGIN_DATA_DIRS`），用户在启动页点「启动插件界面」
    就会被要求重新选目录。所以打开管理器前先把插件数据补齐（幂等、不联网）。
    """
    exe = config.secondary_motion_exe
    if exe is None or not exe.is_file():
        return {"ok": False, "message": "未找到 SecondaryMotion.Manager.exe —— 去依赖页装一下乳摇工具（默认装到 <主路径>/runtime/secondary_motion）"}
    try:
        ensure_injection(config)
    except Exception:  # noqa: BLE001 —— 补不齐也照样让用户打开管理器
        pass
    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    try:
        subprocess.Popen([str(exe)], cwd=str(exe.parent), creationflags=creationflags)
    except OSError as exc:
        return {"ok": False, "message": f"启动失败: {exc}"}
    return {"ok": True, "exe": str(exe)}


def import_pack(config: AppConfig, archive: Path, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """用新的发布包（zip）更新工具本体，保留 logs / presets / data / settings.json。

    新包解压后如果顶层只有一层目录，会自动下钻到含 SecondaryMotion.Manager.exe 的那层。
    """
    import tempfile
    import zipfile

    archive = Path(archive)
    if not archive.is_file():
        return {"ok": False, "message": f"压缩包不存在: {archive}"}
    tool = _tool_dir(config)
    if tool is None:
        # 「没装过」也必须能装上：用默认位置 runtime\secondary_motion\SecondaryMotion 就地建出来。
        # （原来这里直接报「请先在设置页配置工具目录」——于是从零安装永远走不通，
        #   用户看到的正是"只显示未找到工具目录"。）
        root = config.secondary_motion_root or (Path(config.runtime_path) / "secondary_motion")
        tool = Path(root) / "SecondaryMotion"
        try:
            tool.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return {"ok": False, "message": f"无法创建工具目录 {tool}: {exc}"}
        # 记进配置，下次直接能找到。**落在数据根里时存相对路径**（`config.store_path`）：
        # 用户以后把程序目录改名/搬走，相对路径天然跟随，不会变成指向旧目录的死路径
        # （2026-10-02 群反馈：旧版这里写的是绝对路径，正是"识别还是旧目录"的来源之一）。
        try:
            if not config.secondary_motion_dir:
                config.secondary_motion_dir = config.store_path(tool.parent)
                config.save()
        except OSError:
            pass
        _log(log, f"未装过，将安装到 {tool}")

    keep = ("logs", "presets", "data", "runtime")
    # ⚠️ `version.txt` **必须留在原地**（2026-10-05）：版本检测优先读它，
    # 而下面那个"把不认识的旧文件移去 `_replaced`"的循环会把它一起搬走
    # ⇒ 检测退回目录名、目录名里又没有版本号 ⇒ **更新完照样报"有新版本"**。
    keep_files = ("settings.json", "default_lang.txt", "version.txt")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = tool.parent / f"_backup_{stamp}"

    try:
        with tempfile.TemporaryDirectory(prefix="mc-sbm-") as tmp:
            tmp_path = Path(tmp)
            with zipfile.ZipFile(archive) as zf:
                zf.extractall(tmp_path)
            # 下钻到含 exe 的目录
            root = tmp_path
            for _ in range(3):
                if (root / "SecondaryMotion.Manager.exe").is_file():
                    break
                children = [c for c in root.iterdir() if c.is_dir()]
                if len(children) == 1:
                    root = children[0]
                else:
                    break
            if not (root / "SecondaryMotion.Manager.exe").is_file():
                return {"ok": False, "message": "压缩包里没找到 SecondaryMotion.Manager.exe"}

            if any(tool.iterdir()):
                shutil.copytree(tool, backup)  # 先整体备份旧版（首次安装是空目录，不用备）
            # 2026-10-01 修（⑥）：不再"就地递归删除"。工具目录只保证"某处有
            # Manager.exe"，用户完全可能把它解压到桌面或游戏目录里 —— 直接 rmtree
            # 会连带删掉同目录里与本工具无关的文件，而 `ignore_errors=True`
            # 又把失败吞了。改成"移动到备份区"：可逆、失败可见。
            removed_dir = backup.with_name(backup.name + "_replaced")
            for child in list(tool.iterdir()):
                if child.name in keep or child.name in keep_files:
                    continue
                try:
                    removed_dir.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(child), str(removed_dir / child.name))
                except OSError as exc:
                    _log(log, f"WARN 无法移走旧文件 {child.name}: {exc}")
            shutil.copytree(root, tool, dirs_exist_ok=True)
    except (OSError, zipfile.BadZipFile) as exc:
        return {"ok": False, "message": f"更新失败: {exc}"}

    # ⚠️⚠️ **必须把新版本号写进 `version.txt`**（2026-10-05 用户实测报的 bug）。
    #
    # 版本检测（本文件的 `_tool_version` 与 `updates._sbm_local_version`）**优先读
    # `version.txt`**、读不到才退回目录名 —— 而全项目**只有读、从来没人写它**
    # ⇒ 目录里一旦留着旧版本号（例如从 v2.3.5 升上来），就**永远**被认成旧版：
    # **每次启动都报"有新版本"，点更新也永远好不了**。用户原话：
    # 「**我启动说依赖要更新，然后更新完启动还是要更新**」。
    #
    # 版本号从**安装包文件名**抠（`ShakingBreastManager-v3.1.2-ZH-win-x64.zip`）；
    # 抠不到就**什么都不写** —— 留着旧值总比写一个错的强，而且日志会说明白。
    version = _version_from_name(archive.name)
    if version:
        for base in {tool, tool.parent}:
            try:
                base.mkdir(parents=True, exist_ok=True)
                (base / "version.txt").write_text(version, encoding="utf-8", newline="")
            except OSError as exc:
                _log(log, f"WARN 写版本号失败 {base / 'version.txt'}: {exc}")
        _log(log, f"SecondaryMotion 版本号已记为 {version}（version.txt）")
    else:
        _log(log, f"WARN 从安装包名里认不出 SecondaryMotion 版本号（{archive.name}）—— "
                  "version.txt 保持原样，下次启动可能仍然提示有新版")
    _log(log, f"SecondaryMotion 已更新，旧版备份在 {backup}")
    return {"ok": True, "backup": str(backup), "tool_dir": str(tool), "archive": str(archive),
            "version": version}
