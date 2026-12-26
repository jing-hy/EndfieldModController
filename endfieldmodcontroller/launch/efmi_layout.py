# SPDX-License-Identifier: AGPL-3.0-only
"""EFMI / loader 的位置探测、健全性判定与部署。"""
from __future__ import annotations
import json
import shutil
import time
from pathlib import Path
from typing import Any, Callable

from .. import reshade_integration
from ..config import AppConfig
from ..messages import msg

from . import fs as _fs
from . import state as _state

def _multi_loader_path() -> Path | None:
    root = Path(__file__).resolve().parents[1]
    candidates = [
        root / "dist" / "migoto_loader.exe",
        root / "scripts" / "migoto_multi_loader.exe",
        root / "runtime" / "migoto" / "loader_new.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _legacy_migoto_source() -> Path | None:
    """Locate the known-working Endfield 3DMigoto v1.4.x package.

    The first working installation used a standalone 3DMigoto package whose
    d3dx.ini contains the original ``$costume_mods`` / ShaderOverrideCharacter
    logic.  EFMI v1.3.x from a newer XXMI package parses the mods but does not
    apply the same costume override path, so prefer the legacy framework when
    it is present.
    """
    root = Path(__file__).resolve().parents[1]
    candidates = [
        root / "runtime" / "builtin" / "XXMI" / "EFMI",
        root / "runtime" / "migoto",
    ]
    for candidate in candidates:
        if not (candidate / "d3d11.dll").is_file() or not (candidate / "d3dx.ini").is_file():
            continue
        try:
            text = (candidate / "d3dx.ini").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if "$costume_mods" in text and "[ShaderOverrideCharacter]" in text:
            return candidate
    return None


def _is_legacy_framework_config(d3dx_ini: Path) -> bool:
    try:
        text = d3dx_ini.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    lower = text.lower()
    return (
        "$costume_mods" in text
        and "[shaderoverridecharacter]" in lower
        and not ("core" in lower and "efmi" in lower and "main.ini" in lower)
    )


def _has_efmi_core_config(d3dx_ini: Path) -> bool:
    try:
        text = d3dx_ini.read_text(encoding="utf-8", errors="replace").lower()
    except OSError:
        return False
    return ("core" in text and "efmi" in text and "main.ini" in text) or ("core/efmi/main.ini" in text)


def _bootstrap_path() -> Path | None:
    root = Path(__file__).resolve().parents[1]
    candidates = [
        root / "dist" / "mc_bootstrap.dll",
        root / "scripts" / "mc_bootstrap.dll",
        root / "runtime" / "builtin" / "XXMI" / "EFMI" / "mc_bootstrap.dll",
        root / "runtime" / "migoto" / "mc_bootstrap.dll",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def xxmi_importer_folder(config: AppConfig) -> dict[str, Any]:
    """XXMI 配置里「当前生效那个 importer 的运行目录」——原值 + 解析后的绝对路径。

    ⚠️ 这个字段**决定 XXMI 自己去注入哪个 `d3d11.dll`**：它把
    `<importer_folder>\\d3d11.dll` 当 EFMI loader 注入，并在这个目录里找/写 `d3dx.ini`。
    我们以往只关心"我们往注入库里列哪一份"，没管它 —— 于是出现过
    「XXMI 注入库里的那份／它自己那份」**不是同一个文件**的现场（见
    `ensure_efmi_importer_folder()`），那也是两份 loader 同时进进程的来源。
    """
    launcher = config.xxmi_launcher_path
    state: dict[str, Any] = {
        "raw": "",
        "path": None,
        "config_path": None,
        "active": "EFMI",
        "root": None,
        "in_xxmi_tree": False,
        "has_loader": False,
        "has_d3dx_ini": False,
    }
    if launcher is None:
        return state
    launcher = Path(launcher)
    root = launcher.parent.parent.parent
    state["root"] = root
    try:
        config_path = reshade_integration.xxmi_config_path(launcher)
    except Exception:  # noqa: BLE001
        config_path = None
    if config_path is None or not Path(config_path).is_file():
        return state
    state["config_path"] = Path(config_path)
    try:
        data = _fs._read_json_dict(Path(config_path))
    except (OSError, ValueError):
        return state
    importers = data.get("Importers") if isinstance(data.get("Importers"), dict) else {}
    launcher_block = data.get("Launcher") if isinstance(data.get("Launcher"), dict) else {}
    active = str(launcher_block.get("active_importer") or "EFMI")
    state["active"] = active
    raw_block = importers.get(active)
    if not isinstance(raw_block, dict):
        raw_block = importers.get("EFMI")
    block = raw_block if isinstance(raw_block, dict) else {}
    importer = block.get("Importer") if isinstance(block.get("Importer"), dict) else {}
    raw = str(importer.get("importer_folder") or "")
    state["raw"] = raw
    if not raw.strip():
        # 字段为空 = 用 XXMI 的默认布局（`<XXMI 根>\\<IMPORTER>`）
        folder = root / active
    else:
        folder = Path(raw.strip().replace("/", "\\"))
        if not folder.is_absolute():
            folder = root / folder
    state["path"] = folder
    state["has_loader"] = (folder / "d3d11.dll").is_file()
    state["has_d3dx_ini"] = (folder / "d3dx.ini").is_file()
    try:
        state["in_xxmi_tree"] = folder.resolve().is_relative_to(root.resolve())
    except OSError:
        state["in_xxmi_tree"] = False
    return state


def _efmi_folder_is_sane(folder: Path, root: Path) -> bool:
    """这个目录像不像 EFMI 的运行目录：存在 + 在**这个 XXMI 自己的树内** + 有 `d3d11.dll`。

    不要求 `d3dx.ini` 存在：内置 XXMI 首次运行时 loader 还没被部署到 `EFMI\\`，
    `d3dx.ini` 也是 XXMI 启动那一下才铺的 —— 拿它当硬判据会把正常环境判成坏的
    （2026-10-06 实测栽过一次）。
    """
    try:
        if not folder.is_dir():
            return False
        inside = folder.resolve().is_relative_to(root.resolve())
    except OSError:
        return False
    if inside:
        return (folder / "d3d11.dll").is_file()
    # ★★ 2026-11-28（诊断包 diagnostics-20261128-220053）：XXMI 允许 `importer_folder`
    #   指向 XXMI 树**之外**的独立 EFMI 安装（用户现场 `D:\XXMI` + `D:\EFMI`，字段
    #   `importer_folder=D:/EFMI`）。那种布局**是合法的**，不能再判成"指错了"——
    #   否则每轮启动都去改它，日志反复出现「已尝试把 XXMI 的 EFMI 运行目录改回」。
    #   用结构区分：真 EFMI 根带 `Core/EFMI`，或 `Mods/` + `d3dx.ini` 同时存在；
    #   而「被误指到 Mod 库」那种现场里散落的同名 dll 不会长成这样。
    return _looks_like_efmi_home(folder) and (folder / "d3d11.dll").is_file()


def xxmi_foreign_loader(config: AppConfig) -> Path | None:
    """XXMI **自己会去注入**、但落在这个 XXMI 目录树之外的那份 `d3d11.dll`（没有则 None）。

    用来回答一个要命的问题：「我们往注入库里列的那条，和 XXMI 自己那条，是不是同一个文件？」
    现场（2026-10-07，反馈者 `C:\\Users\\lzh18`）`importer_folder` 被指到 Mod 库
    `C:/Users/lzh18/Downloads/library` ⇒ XXMI 注入 `…\\library\\d3d11.dll`，而注入库那边
    列的是 `…\\XXMI\\EFMI\\d3d11.dll` ⇒ **两份不同的 D3D11 loader 同时进进程**。

    ⚠️ **判据不看"那个文件现在在不在"**：XXMI 会把自带那份**部署到它认的目录里**再注入，
    所以"字段指向树外"本身就已经意味着"会有另一份"。字段为空（= 用 XXMI 默认布局
    `<根>\\<IMPORTER>`）不算。
    """
    state = xxmi_importer_folder(config)
    folder = state.get("path")
    root = state.get("root")
    if folder is None or root is None:
        return None
    if not str(state.get("raw") or "").strip():
        return None                     # 空值 = XXMI 的默认布局，落在树内
    if state.get("in_xxmi_tree"):
        return None
    return Path(folder) / "d3d11.dll"


def ensure_efmi_importer_folder(config: AppConfig, *,
                                log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把 XXMI 的 `importer_folder` 纠正成**真正的 EFMI 运行目录**（不对就自动改）。

    **现场（2026-10-07，反馈者 `C:\\Users\\lzh18`，诊断包 `diagnostics-20261007-124733`）**：
      * 配置里 `Importers.EFMI.Importer.importer_folder = 'C:/Users/lzh18/Downloads/library'`
        —— 被指到了**用户的 Mod 库**（那个目录里有某个 Mod 自带的同名 `d3d11.dll`）；
      * XXMI 于是把 `…\\library\\d3d11.dll` 当 EFMI loader 注入，并在库里找 `d3dx.ini`
        （它自己的日志：`缺少关键文件：d3dx.ini！文件 '…\\library\\d3dx.ini' 不存在！`）；
      * 注入库那边为了"顺序对"又列了 `…\\runtime\\builtin\\XXMI\\EFMI\\d3d11.dll`
        ⇒ 进程里**同时进了两份 d3d11 loader**
        （WER：`LoadedModule[16]=…\\library\\d3d11.dll`、`[61]=…\\XXMI\\EFMI\\d3d11.dll`）；
      * `Player.log` 走到 `GfxDevice: creating device client` 就 `Crash!!!`，
        `exit_code=0xC0000005`、故障模块 `ACE-Base64.dll`，游戏活 24~39 秒
        ⇒ XXMI 等不到窗口，弹「EFMI 加载失败：无法检测到游戏进程 Endfield.exe 的窗口」。
      * **前两次修复都没解决它**：v1.0.10（注入顺序）、v1.0.29（不再列库里那份 loader）
        修的都是"**我们列哪一份**"，而 XXMI 自己那份一直照旧被注入 ——
        从"单份假 loader（`0xC0000135`）"变成"**双份 loader（`0xC0000005`）**"。

    ⇒ 正本清源：**把这个字段改回这个 XXMI 自己的 importer 目录**（内置实测
    `…\\runtime\\builtin\\XXMI\\EFMI`）。它改对之后，`active_efmi_loader()` 解析出来的
    就是同一个文件，XXMI 去重 ⇒ 进程里只有一份 loader。

    **只动 XXMI 自己的配置**（先备份、可回滚），**不碰用户的 Mod 库**（红线：任何情况下不删/
    不移库里的东西）；写绝对路径（XXMI 现在读的就是绝对值，已证明它能吃）。
    """
    state = xxmi_importer_folder(config)
    result: dict[str, Any] = {
        "ok": True,
        "changed": False,
        "message": "",
        "before": state.get("raw") or "",
        "after": state.get("raw") or "",
    }
    config_path = state.get("config_path")
    root = state.get("root")
    folder = state.get("path")
    if config_path is None or root is None or folder is None:
        # 配置还不存在（XXMI 首次运行前）⇒ **不是错误**：`ensure_injections` 会先尝试
        # `bootstrap_xxmi_config()` 把它拉起来，这一轮没有可判的东西而已。
        result["message"] = ""
        return result
    root = Path(root)
    folder = Path(folder)
    target = config.efmi_dir or (root / str(state.get("active") or "EFMI"))
    # ① 已经指向正确目录（或这个目录本身合法）⇒ 什么都不动
    try:
        same_target = folder.resolve() == Path(target).resolve()
    except OSError:
        same_target = False
    if same_target or _efmi_folder_is_sane(folder, root):
        result["after"] = result["before"]
        return result
    # ② 需要纠正 —— 目标目录里必须真有 loader，否则改过去只会更糟
    wanted = Path(target) / "d3d11.dll"
    if not wanted.is_file():
        result["ok"] = False
        result["message"] = (f"XXMI 的 EFMI 目录被指向了 {folder}（不是这个 XXMI 自己的目录），"
                             f"但正确位置 {wanted} 里没有 loader，暂时没法自动改回来")
        _state._append_log(config, "注入自检: " + result["message"])
        if log:
            log(result["message"])
        return result
    new_value = str(Path(target)).replace("\\", "/")
    if new_value == result["before"]:
        result["after"] = new_value
        return result
    try:
        data = _fs._read_json_dict(Path(config_path))
    except (OSError, ValueError) as exc:
        result["ok"] = False
        result["message"] = f"XXMI 配置文件读不出来，没法自动改回 EFMI 目录: {exc}"
        _state._append_log(config, "注入自检: " + result["message"])
        return result
    importers = _fs._ensure_dict_path(data, "Importers")
    active = str(state.get("active") or "EFMI")
    importer = _fs._ensure_dict_path(importers, active if active in importers else "EFMI", "Importer")
    importer["importer_folder"] = new_value
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = Path(config_path).with_name(f"{Path(config_path).name}.mc-before-importer-folder-{stamp}.bak")
    try:
        shutil.copy2(config_path, backup)
        _fs._write_json_atomic(Path(config_path), data, indent=4)
    except OSError as exc:
        result["ok"] = False
        result["message"] = f"写入 XXMI 配置失败（{exc}）—— EFMI 目录仍是 {folder}"
        _state._append_log(config, "注入自检: " + result["message"])
        return result
    result["changed"] = True
    result["after"] = new_value
    result["backup"] = str(backup)
    result["message"] = (
        f"已把 XXMI 的 EFMI 运行目录改回这个 XXMI 自己的那份：'{result['before']}' → '{new_value}'"
        f"（原值指向别处，XXMI 会去那里找 d3dx.ini、并把那里的同名 d3d11.dll 当 loader 注入，"
        f"与我们注入库里的那份撞成两个 loader ⇒ 游戏起不来；原配置已备份到 {backup.name}）"
    )
    _state._append_log(config, "注入自检: " + result["message"])
    if log:
        log(result["message"])
    return result


def _looks_like_efmi_home(folder: Path) -> bool:
    """这个目录像不像一个**真实的 EFMI 运行目录**（而不是 Mod 库里恰好带同名 dll 的目录）。

    ⚠️ 2026-11-28（诊断包 diagnostics-20261128-175808）：XXMI 的 importer_folder 允许
       指向 XXMI 树**之外**的独立 EFMI 安装（用户现场：XXMI 在 D:/XXMI、EFMI 在 D:/EFMI，
       importer_folder=D:/EFMI）。而 active_efmi_loader 里那条"loader 必须位于 XXMI
       目录树内"的判据会把这份**真 loader** 跳过 —— 日志是
       「注入自检: 跳过 D:/EFMI/d3d11.dll —— 它不在这个 XXMI 的目录里」，
       后果是 EFMI 注入缺 d3d11.dll ⇒ 皮肤 Mod 不生效。

       那条判据是当年为挡"importer 被误指到 Mod 库"加的（lzh18 现场，游戏
       STATUS_DLL_NOT_FOUND）。两者用**结构**区分即可：真 EFMI 根带 Core/EFMI，
       或 Mods/ 与 d3dx.ini 同时存在；而 Mod 库里散落的 dll 不会长成这样。
    """
    try:
        if (folder / "Core" / "EFMI").is_dir():
            return True
        return (folder / "Mods").is_dir() and (folder / "d3dx.ini").is_file()
    except OSError:
        return False


def active_efmi_loader(config: AppConfig) -> Path | None:
    """**当前生效那个 XXMI 自己的 EFMI loader（`d3d11.dll`）**在哪。

    为什么非要"它自己那份"（2026-10-04 两个用户现场一起定出来的）：
      * 注入库里**必须**有 `d3d11.dll` —— 否则 XXMI 会把自带那份**补到列表最前面**，
        变成「EFMI 先、ReShade 后」⇒ **顺序反了游戏起不来**（用户实测：改动前能玩 122 秒、
        改动后 25 秒就退）；
      * 但**只能列它自己那份**：列了别的 XXMI 的（用户装外部 XXMI 时列了内置那份），
        XXMI 去重不掉 ⇒ `Inject('d3d11.dll, d3d12.dll, d3d11.dll')` ⇒ 第二次注入必然失败
        ⇒ 「注入额外库 … 失败：DLL 注入失败！」**并中断整个启动**。

    路径取自 XXMI 配置的 `Importers.<active_importer>.Importer.importer_folder`：
      * 绝对路径（外部 XXMI 实测 `E:/ENDFIELD/EFMI`）⇒ 直接用；
      * 相对路径（内置 XXMI 实测 `EFMI/`）⇒ 相对 **XXMI 根**
        （`<XXMI 根>\\Resources\\Bin\\XXMI Launcher.exe` 往上三层）。
    """
    launcher = config.xxmi_launcher_path
    if launcher is None:
        return None
    launcher = Path(launcher)
    root = launcher.parent.parent.parent
    folder_text = ""
    try:
        from .. import reshade_integration

        config_path = reshade_integration.xxmi_config_path(launcher)
        if config_path is not None and config_path.is_file():
            data = json.loads(config_path.read_text(encoding="utf-8"))
            importers = data.get("Importers") or {}
            active = str((data.get("Launcher") or {}).get("active_importer") or "EFMI")
            block = importers.get(active) or importers.get("EFMI") or {}
            folder_text = str((block.get("Importer") or {}).get("importer_folder") or "")
    except Exception:  # noqa: BLE001 - 读不到就退回默认布局
        folder_text = ""
    candidates: list[Path] = []
    if folder_text.strip():
        folder = Path(folder_text.strip().replace("/", "\\"))
        if not folder.is_absolute():
            folder = root / folder
        candidates.append(folder / "d3d11.dll")
    candidates.append(root / "EFMI" / "d3d11.dll")     # 常规布局兜底
    fallback = config.efmi_dll_path                     # 最后退回我们自己探测到的那份
    if fallback is not None:
        candidates.append(Path(fallback))
    # ★★ **必须再验"它到底是不是这个 XXMI 自己的 loader"**（2026-10-06，`C:\Users\lzh18` 现场）。
    #
    #    原先只判 `is_file()` ⇒ 当 XXMI 配置里的 `importer_folder` 被指向**用户的 Mod 库**
    #    （实测 `C:/Users/lzh18/Downloads/library`）时，库里某个 Mod 自带的同名 `d3d11.dll`
    #    就被当成 loader 列进注入库 ⇒ 注入它之后游戏**极早期退出**：
    #    现场日志 `note=auto-postmortem: exit_code=3221225781`（= `0xC0000135 STATUS_DLL_NOT_FOUND`，
    #    那个 dll 自己依赖的东西找不到），`Player.log` 只写到 `Forcing GfxDevice` 就断了。
    #
    #    ⚠️ **第一版判据（"旁边有 d3dx.ini"）实测没挡住**（他 21:17 / 22:26 仍列着库里的那份）
    #    —— Mod 库里也可能有 `d3dx.ini`（很多 Mod 自带），所以那条不够硬。
    #
    #    ⇒ 现在加一条**结构性**判据：**loader 必须位于这个 XXMI 自己的目录树内**
    #      （`root` = XXMI 根）。EFMI 的 loader 只可能出现在 XXMI 的 `EFMI\` 或它的
    #      `Resources\Packages\XXMI\` 下 —— 用户 Mod 库、桌面、任何 XXMI 之外的位置
    #      一律不认。这条与"文件长什么样"无关，挡得住任何同名文件。
    root_resolved = root.resolve()
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            inside = candidate.resolve().is_relative_to(root_resolved)
        except OSError:
            inside = False
        # 树外的**独立 EFMI 安装**是合法布局（importer_folder 可以指到任意位置），
        # 只要它长得像 EFMI 根就认；见 _looks_like_efmi_home 的注释。
        if not inside and not _looks_like_efmi_home(candidate.parent):
            _state._append_log(
                config,
                f"注入自检: 跳过 {candidate} —— 它不在这个 XXMI 的目录里"
                f"（{root_resolved}），不可能是它的 EFMI loader"
                "。多半是 XXMI 设置里的 importer 目录被指到了 Mod 库，"
                "把它改回 …\\XXMI\\EFMI 即可"
            )
            continue
        if (candidate.parent / "d3dx.ini").is_file():
            return candidate
        # ⚠️ **XXMI 的包目录那份是"loader 模板"，要照旧认**（2026-10-06）：
        #    EFMI 还没被 XXMI 部署到 `EFMI\` 的那一刻，XXMI 自己用的就是
        #    `Resources\Packages\XXMI\d3d11.dll`，而它旁边**本来就没有** `d3dx.ini`
        #    （那是安装包目录，不是运行目录）。只认 `d3dx.ini` 会把这条合法回退也堵掉
        #    （实测：`test_efmi_loader_deploy` 立刻变红）。
        _parent_text = str(candidate.parent).replace("\\", "/").lower()
        if "/packages/xxmi" in _parent_text:
            return candidate
        _state._append_log(
            config,
            f"注入自检: 跳过 {candidate} —— 它既不在 EFMI 运行目录（旁边没有 d3dx.ini）、"
            "也不在 XXMI 的包目录，不像 EFMI loader"
            "（多半是 XXMI 配置里的 importer 目录被指到了 Mod 库）"
        )
    return None


def ensure_efmi_loader_deployed(config: AppConfig, *,
                                 log: Callable[[str], None] | None = None) -> str:
    """把 XXMI **包目录**里的 `d3d11.dll` 提前部署到 `EFMI\\d3d11.dll`（返回给人看的一句话）。

    为什么必须提前（2026-10-06 反馈者两次运行对照）：
      * `EFMI\\d3d11.dll` 还不存在时，`active_efmi_loader()` 会**回退到包目录那份**
        `Resources\\Packages\\XXMI\\d3d11.dll`，于是注入库里写到的是**另一条路径**；
      * 而 XXMI 随后**自己会把包目录那份部署到 `EFMI\\d3d11.dll` 并注入它** ⇒
        同一份 DLL、两个路径 ⇒ XXMI **去重不掉** ⇒ 注入请求变成
        `Inject('d3d11.dll, d3d12.dll, d3d11.dll')` ⇒ **第二次注入失败 + 整个启动中断**
        （用户看到「注入额外库 …\\Packages\\XXMI\\d3d11.dll 失败：DLL 注入失败！」）。
    表现是**时好时坏**：EFMI 已部署的那次就正常，所以"自检无缺失却打不开"。

    这里只做"提前一步"：目标已存在就什么都不动；两份都没有就如实返回空串（交给上层照旧）。
    """
    efmi = config.efmi_dir
    if efmi is None:
        return ""
    target = efmi / "d3d11.dll"
    if target.is_file():
        return ""
    source = config.efmi_dll_path
    if source is None or not source.is_file() or source == target:
        return ""
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    except OSError as exc:
        return msg("launch.efmi_loader_deploy_failed", error=exc)
    message = (f"已把 XXMI 包目录里的 d3d11.dll 提前部署到 {target}"
               f"（避免注入库列到另一条路径 ⇒ 重复注入导致启动中断）")
    return message
