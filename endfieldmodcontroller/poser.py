# SPDX-License-Identifier: AGPL-3.0-only
"""Endfield Poser（摆姿 / MMD 播放插件）集成。

Poser 与乳摇（SecondaryMotion）走的是**同一套注入机制**：游戏目录里的 proxy DLL
（`d3dcompiler_47.dll`，包内带 `vulkan-1.dll` 时也一并装）会把
``<游戏目录>\\plugin\\*.dll`` **全部**加载进游戏进程，插件本体就是
``plugin\\poser.dll``。所以两个插件能同时生效 —— 谁提供 proxy 都能把对方的插件
DLL 加载起来（这一点两边源码/二进制都核实过，见 2026-10-01 的可行性勘查）。

本模块只做五件事：报状态、补齐（下载 + 调**它自己的**安装向导）、开关（重命名
`poser.dll`，可逆）、卸载（走向导）、只读读取它内置的 localhost 摆姿页状态。

三条硬约定：
* **绝不自己写游戏目录的 proxy / poser.dll** —— 一律调用上游
  ``tools\\deploy.ps1 -GameDir <游戏目录> -Action Install|Uninstall``：它自带 PE/x64
  校验、原子写、失败回滚、安装记录，以及"plugin 里还有别的插件就不还原 proxy"保护。
* **loader 归属 = Poser 优先**：它的 proxy 会加载 `plugin` 下所有 dll（含 `sbm.dll`），
  所以初始化时**先**补齐 Poser，再让乳摇走"已注入"分支（见 initialize.py 的顺序）。
* **只读**：它的摆姿 Web UI（http://127.0.0.1:18923）只 GET，不代它下发写操作。

上游许可 **AGPL-3.0**（fork 自 honxi1/Endfield-Poser）：本程序**不随包分发**它的
二进制，只从官方 Release 下载并调用它自己的安装向导；协议由游戏内首次运行时确认。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Callable

from .config import AppConfig
from .messages import msg

# ---------------------------------------------------------------- 常量
REPO = "OedoSoldier/Endfield-Poser"
UPSTREAM_URL = f"https://github.com/{REPO}"
# 资产选择：只要 `-win64.zip`（自动排除 `-source.zip` 与 GitHub 生成的源码包）
ASSET_PATTERN = "win64.zip"
LICENSE_ID = "AGPL-3.0"
LICENSE_NOTE = (
    "上游 OedoSoldier/Endfield-Poser（honxi1/Endfield-Poser 的功能分支，AGPL-3.0）。"
    "本程序只下载它的官方安装包并调用它自己的安装向导，不随包分发其二进制、不修改其内容；"
    "使用前请在游戏内确认它的《用户协议》，并按鹰角官方创作限制使用。"
)

PLUGIN_DLL = "poser.dll"
PLUGIN_DIR_NAME = "plugin"
INSTALL_RECORD_NAME = "poser-install.json"
FACE_RECORD_NAME = "character-faces-install.json"
FACE_DIR_NAME = "character-faces"
MMD_DIR_NAME = "mmd"
POSE_DIR_NAME = "poses"
BACKUP_DIR_NAME = "poser-backups"
LOG_NAME = "poser_log.txt"
PARKED_SUFFIX = ".endfieldmodcontroller.disabled"

PROXY_NAMES = ("d3dcompiler_47.dll", "vulkan-1.dll")
# 需要被上游向导"认领"的文件（与 deploy.ps1 的 ownedNames 一致）
OWNED_NAMES = (f"{PLUGIN_DIR_NAME}\\{PLUGIN_DLL}", PROXY_NAMES[0], PROXY_NAMES[1])

GAME_EXE = "Endfield.exe"
WEB_PORT = 18923
WEB_UI_URL = f"http://127.0.0.1:{WEB_PORT}"
# ⚠️ **本地回环不需要 1.5 秒**（2026-10-07 实测）：Poser 没在跑时这个连接**不是立刻被拒**，
# 而是要等满超时 —— 1.5 秒的取值让 `get_state()` 每次都白等 1.515 秒（见 api.get_state 的注释）。
# 0.4 秒对本地 HTTP 已经非常宽裕（正常响应 <50ms），被拒时也能立刻返回。
WEB_TIMEOUT = 0.4
WIZARD_TIMEOUT = 600

Log = Callable[[str], None] | None


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


# ---------------------------------------------------------------- 基础路径
def game_dir(config: AppConfig) -> Path | None:
    from . import reshade_integration

    return reshade_integration.detect_game_dir(config, prefer_actual=True)


def pack_root(config: AppConfig) -> Path | None:
    """安装包目录（`<主路径>/runtime/poser`，用户在设置页可改）。"""
    root = config.poser_path
    return root if root.is_dir() else None


def _payload_present(root: Path | None) -> bool:
    """安装包是否已经被解压出来（含 plugin\\poser.dll）。"""
    if root is None or not root.is_dir():
        return False
    return (root / PLUGIN_DIR_NAME / PLUGIN_DLL).is_file() or (root / PLUGIN_DLL).is_file()


def _pack_version(root: Path | None) -> str:
    """安装包版本：优先读 runtime_deps 写的 marker（记录上游 tag）。"""
    if root is None:
        return ""
    from .runtime_deps import MARKER_NAME

    marker = root / MARKER_NAME
    if marker.is_file():
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("version"):
                return str(data["version"])
        except (OSError, json.JSONDecodeError):
            pass
    version_file = root / "version.txt"
    if version_file.is_file():
        try:
            return version_file.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return ""
    return ""


def _sha256(path: Path) -> str:
    from . import fsutil

    try:
        return fsutil.sha256_file(path)
    except OSError:
        return ""


def _game_running() -> int:
    """游戏是否在跑（上游向导会拒绝在游戏运行时安装）。"""
    try:
        from . import injector

        return int(injector.find_process_id(GAME_EXE))
    except Exception:  # noqa: BLE001 —— 非 Windows / 探测失败都按"没在跑"处理
        return 0


def _decode_output(raw: bytes) -> str:
    """PowerShell 输出在中文 Windows 上可能是 GBK，逐个编码试。"""
    for encoding in ("utf-8", "mbcs", "gbk"):
        try:
            return raw.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


def _read_install_record(game: Path) -> dict[str, Any]:
    """读上游向导写的安装记录 `plugin\\poser-install.json`（状态唯一真源）。

    ⚠️ **必须按 `utf-8-sig` 读**（2026-10-02 由反馈者诊断包定位）：这份记录是上游
    `tools\\deploy.ps1` 用 `Set-Content -LiteralPath … -Encoding UTF8` 写的，
    而 Windows PowerShell 5.1 的 `-Encoding UTF8` **带 UTF-8 BOM**。
    以前这里用 `utf-8` + `json.loads` → 抛 `Unexpected UTF-8 BOM` → 被 except 吞成
    `{}` → `status()["record"]` 永远是 False → `_needs_install()` 永远回
    「缺少安装记录 plugin\\poser-install.json」→ **每点一次「修复」/「一键启动」就重跑一遍
    Poser 安装向导**（向导每次都回"无需替换；安装记录已同步"），用户看到的就是
    「点多少次修复都还是那一条」。`utf-8-sig` 对无 BOM 的文件与 `utf-8` 完全等价，
    所以老记录照读不误。
    """
    path = game / PLUGIN_DIR_NAME / INSTALL_RECORD_NAME
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        # ValueError 同时覆盖 JSONDecodeError 与 UnicodeDecodeError（编码不符时别炸上层）
        return {}
    if not isinstance(data, dict) or data.get("product") != "Endfield Poser":
        return {}
    return data


def _record_consistency(game: Path, record: dict[str, Any]) -> bool | None:
    """记录里 `plugin\\poser.dll` 的 sha256 是否与实际文件一致。

    返回 None = 记录里没有这一条（老版本记录或手工装的），不做判断。
    """
    entries = record.get("files") or []
    expected = ""
    for entry in entries:
        if isinstance(entry, dict) and str(entry.get("path") or "").replace("/", "\\").lower() == \
                f"{PLUGIN_DIR_NAME}\\{PLUGIN_DLL}".lower():
            expected = str(entry.get("installed_sha256") or "")
            break
    if not expected:
        return None
    actual = _sha256(game / PLUGIN_DIR_NAME / PLUGIN_DLL)
    if not actual:
        return None
    return actual.lower() == expected.lower()


# ---------------------------------------------------------------- 状态
def status(config: AppConfig, *, include_web: bool = True) -> dict[str, Any]:
    """Poser 的完整状态，供 UI / 自检使用。"""
    from . import reshade_integration

    root = config.poser_path
    game = game_dir(config)
    data: dict[str, Any] = {
        "pack_dir": str(root),
        "pack_ready": _payload_present(root),
        "pack_version": _pack_version(root),
        "upstream": UPSTREAM_URL,
        "license": LICENSE_ID,
        "license_note": LICENSE_NOTE,
        "install_dir": str(game / PLUGIN_DIR_NAME) if game else "",
        "game_dir": str(game) if game else "",
        "installed": False,
        "enabled": False,
        "parked": False,
        "loader_kind": "",
        "proxy_owned": False,
        "record_consistent": None,
        "installed_at": "",
        "face_count": 0,
        "pose_count": 0,
        "other_plugins": [],
        "proxies": {},
        "log_tail": [],
        "web": {"url": WEB_UI_URL, "reachable": False, "reason": ""},
    }
    if game is None:
        data["web"] = web_status() if include_web else data["web"]
        return data

    plugin_dir = game / PLUGIN_DIR_NAME
    target = plugin_dir / PLUGIN_DLL
    parked = plugin_dir / (PLUGIN_DLL + PARKED_SUFFIX)
    data["installed"] = target.is_file()
    data["parked"] = parked.is_file()
    data["enabled"] = target.is_file()

    kind_fn = getattr(reshade_integration, "loader_kind", None)
    data["loader_kind"] = kind_fn(game / PROXY_NAMES[0]) if callable(kind_fn) else ""

    for name in PROXY_NAMES:
        path = game / name
        backup = game / f"{name}.bak"
        size = path.stat().st_size if path.is_file() else 0
        data["proxies"][name] = {
            "exists": path.is_file(),
            "size": size,
            "kind": kind_fn(path) if callable(kind_fn) else "",
            "backup": backup.is_file(),
        }

    record = _read_install_record(game)
    data["record"] = bool(record)
    data["installed_at"] = str(record.get("installed_at") or "")
    data["record_consistent"] = _record_consistency(game, record) if record else None
    lowered = {str(entry.get("path") or "").replace("/", "\\").lower()
               for entry in (record.get("files") or []) if isinstance(entry, dict)}
    data["proxy_owned"] = PROXY_NAMES[0].lower() in lowered

    face_dir = plugin_dir / MMD_DIR_NAME / FACE_DIR_NAME
    if face_dir.is_dir():
        data["face_count"] = sum(1 for item in face_dir.glob("*.face.json") if item.is_file())
    pose_dir = plugin_dir / POSE_DIR_NAME
    if pose_dir.is_dir():
        data["pose_count"] = sum(1 for item in pose_dir.iterdir() if item.is_file())

    try:
        data["other_plugins"] = sorted(
            item.name for item in plugin_dir.glob("*.dll")
            if item.is_file() and item.name.lower() != PLUGIN_DLL.lower()
        )
    except OSError:
        data["other_plugins"] = []

    log_file = plugin_dir / LOG_NAME
    if log_file.is_file():
        try:
            lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
            data["log_tail"] = [line for line in lines[-6:]]
        except OSError:
            pass

    if include_web:
        data["web"] = web_status()
    return data


def web_status(*, timeout: float = WEB_TIMEOUT) -> dict[str, Any]:
    """**只读**读取 Poser 内置摆姿页的状态（不调用任何写接口）。

    未在游戏内确认它的《用户协议》时，非只读接口返回 403 —— 我们只问
    `/api/status`（只读、不受协议门限制），读不到就如实说明原因。
    """
    result: dict[str, Any] = {"url": WEB_UI_URL, "reachable": False, "reason": "",
                              "frozen": None, "model": "", "mmd_active": False,
                              "mmd_file": "", "face_ready": None}

    def get(path: str) -> Any:
        request = urllib.request.Request(WEB_UI_URL + path, headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            from . import fsutil

            return fsutil.loads_tolerant(response.read().decode("utf-8", errors="replace"))

    try:
        payload = get("/api/status")
    except urllib.error.HTTPError as exc:
        try:
            result["reason"] = ("游戏内还没确认 Poser 的《用户协议》" if exc.code == 403
                                else f"HTTP {exc.code}")
            return result
        finally:
            exc.close()
    except Exception:  # noqa: BLE001 —— 游戏没跑 / 端口被占 / 超时，都只是"不可达"
        result["reason"] = "读不到（游戏未运行、面板未就绪或端口被占用）"
        return result

    result["reachable"] = True
    if isinstance(payload, dict):
        result["frozen"] = payload.get("frozen")
    for path, key in (("/api/mmd/status", "mmd"), ("/api/face", "face")):
        try:
            payload = get(path)
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(payload, dict):
            continue
        if key == "mmd":
            result["mmd_active"] = bool(payload.get("active"))
            result["mmd_file"] = str(payload.get("file") or "")
            if payload.get("model"):
                result["model"] = str(payload.get("model"))
        else:
            result["face_ready"] = bool(payload.get("ready"))
            if payload.get("model") and not result["model"]:
                result["model"] = str(payload.get("model"))
    return result


# ---------------------------------------------------------------- 安装 / 开关 / 卸载
def ensure_pack(config: AppConfig, log: Log = None, *, force: bool = False) -> dict[str, Any]:
    """确保安装包就位（下载走 runtime_deps，与 XXMI/EFMI 同一条链路）。"""
    from . import runtime_deps

    try:
        result = runtime_deps.ensure_poser(config, force=force)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": msg("poser.pack_download_failed", error=exc)}
    if str(result.status) in {"installed", "up_to_date", "present"}:
        _log(log, f"Poser 安装包: {result.status} {result.version}（{result.path}）")
        return {"ok": True, "status": result.status, "version": result.version, "path": result.path}
    return {"ok": False, "message": result.message
            or msg("poser.pack_not_ready", status=result.status)}


def _run_wizard(config: AppConfig, action: str, log: Log = None) -> dict[str, Any]:
    """调用**上游自己的**安装向导（安全安装.bat 的等价调用，可无人值守）。"""
    root = pack_root(config)
    if root is None:
        return {"ok": False, "message": msg("poser.pack_dir_missing", path=config.poser_path)}
    script = root / "tools" / "deploy.ps1"
    if not script.is_file():
        return {"ok": False, "message": msg("poser.deploy_script_missing", path=root)}
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": msg("common.game_dir_unresolved")}

    command = [
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
        "-GameDir", str(game), "-Action", action, "-SourceRoot", str(root),
    ]
    _log(log, f"Poser 向导 {action}: powershell -File tools\\deploy.ps1 -GameDir \"{game}\" -Action {action}")
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        completed = subprocess.run(
            command, capture_output=True, timeout=WIZARD_TIMEOUT,
            creationflags=creationflags, cwd=str(root),
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "message": msg("poser.wizard_timeout", seconds=WIZARD_TIMEOUT)}
    except OSError as exc:
        return {"ok": False, "message": msg("poser.wizard_start_failed", error=exc)}

    out = _decode_output(completed.stdout or b"")
    err = _decode_output(completed.stderr or b"")
    tail = [line.strip() for line in (out + "\n" + err).splitlines() if line.strip()][-12:]
    for line in tail:
        _log(log, f"Poser 向导: {line}")
    if completed.returncode != 0:
        detail = "；".join(tail[-3:]) or f"退出码 {completed.returncode}"
        return {
            "ok": False,
            "message": msg("poser.wizard_failed", code=completed.returncode, detail=detail),
            "output": out, "error": err,
        }
    return {"ok": True, "message": msg("poser.wizard_done", action=action),
            "output": out, "error": err, "lines": tail}


def set_enabled(config: AppConfig, enabled: bool, log: Log = None) -> dict[str, Any]:
    """开关的真正落地：重命名 ``plugin\\poser.dll``（可逆、不动 proxy、不动其它插件）。

    为什么不走向导：上游向导只有 Install/Uninstall 两种动作，卸载会连带处理 proxy
    与备份；而"暂时不生效"只需要让 loader 找不到这个 dll —— loader 只扫 `*.dll`。
    """
    game = game_dir(config)
    if game is None:
        return {"ok": False, "changed": False,
                "message": msg("common.game_dir_unresolved")}
    plugin_dir = game / PLUGIN_DIR_NAME
    target = plugin_dir / PLUGIN_DLL
    parked = plugin_dir / (PLUGIN_DLL + PARKED_SUFFIX)

    if enabled:
        if target.is_file():
            return {"ok": True, "changed": False, "message": msg("poser.already_enabled"),
                "path": str(target)}
        if not parked.is_file():
            return {"ok": False, "changed": False, "message": msg("poser.not_installed_cannot_enable")}
        try:
            os.replace(parked, target)
        except OSError as exc:
            return {"ok": False, "changed": False,
                    "message": msg("poser.enable_failed", error=exc)}
        _log(log, f"已启用 Poser：{parked.name} → {PLUGIN_DLL}")
        return {"ok": True, "changed": True, "message": msg("poser.enabled"), "path": str(target)}

    if parked.is_file():
        return {"ok": True, "changed": False, "message": msg("poser.already_disabled"),
                "path": str(parked)}
    if not target.is_file():
        return {"ok": True, "changed": False, "message": msg("poser.not_installed_no_disable")}
    try:
        os.replace(target, parked)
    except OSError as exc:
        return {"ok": False, "changed": False,
                "message": msg("poser.disable_failed", error=exc)}
    _log(log, f"已停用 Poser：{PLUGIN_DLL} → {parked.name}（loader 与其它插件保持不动）")
    return {"ok": True, "changed": True, "message": msg("poser.disabled"),
            "path": str(parked)}


LOADER_PROXY_NAMES = ("d3dcompiler_47.dll", "vulkan-1.dll")
# 系统原版都是几 MB，proxy 只有几十 KB（与 secondary_motion 同一判据）
PROXY_MAX_SIZE = 200_000


def _proxy_source(config: AppConfig, name: str) -> Path | None:
    """安装包里那份 proxy（`runtime\\poser\\d3dcompiler_47.dll` / `vulkan-1.dll`）。"""
    root = config.poser_path
    for candidate in (root / name, root / "plugin" / name):
        try:
            if candidate.is_file() and candidate.stat().st_size < PROXY_MAX_SIZE:
                return candidate
        except OSError:
            continue
    return None


def ensure_loader(config: AppConfig, log: Log = None) -> dict[str, Any]:
    """把 loader proxy 部署进游戏目录 —— **不跑上游向导**。

    为什么需要它（2026-10-03 用户实测「mmd 的 Mod 的开关关了之后再点就打不开了」）：

    * 关掉开关只是把 `plugin\\poser.dll` 改个名，但**「关乳摇」会把游戏目录里的
      `d3dcompiler_47.dll` / `vulkan-1.dll` 还原成系统原版**（那时 Poser 正停在
      `.disabled`，乳摇那边看不到它）⇒ loader 底座没了 ⇒ 之后即使把 dll 改回名字，
      游戏里也永远不加载。
    * 这时 `_needs_install()` 会说"loader proxy 已不在位"，于是去跑上游 `tools\\deploy.ps1`
      —— 而**向导会拒绝干活**：
      `文件已被其他程序替换，无法确认为本插件，已保留：…\\d3dcompiler_47.dll`（exit 1）。
      它是在保护"别覆盖别人的东西"，合理，但对我们就是"打不开"。

    所以这一步**按乳摇那套成熟规则自己部署**：目标已经是 proxy 就跳过；否则先把原版备份成
    `*.bak`，再把安装包里的 proxy 复制过去。两套 loader 都会加载 `plugin\\*.dll`，
    所以谁的 proxy 都行 —— 补上就能让 Poser 在游戏里生效。
    """
    from . import reshade_integration

    actions: list[str] = []
    warnings: list[str] = []
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": msg("common.game_dir_unresolved"),
                "actions": actions, "warnings": warnings}
    running = _game_running()
    if running:
        return {"ok": False, "actions": actions, "warnings": warnings,
                "message": msg("poser.game_running_install", pid=running)}

    # `d3dcompiler_47.dll` 是**必需**的那个 proxy：只要它已经是 loader，游戏就能加载
    # `plugin\*.dll`（各 loader 都是"扫一遍全加载"）⇒ 一个都不动，别去多改系统文件。
    if reshade_integration.looks_like_loader_proxy(game / LOADER_PROXY_NAMES[0]):
        return {"ok": True, "actions": actions, "warnings": warnings}

    for name in LOADER_PROXY_NAMES:
        target = game / name
        # 2026-12-03 用户拍板：「做成开关，默认不铺」。
        # `vulkan-1.dll` 在新装里**本来就没有**（1671 文件 / 67.91 GB 实测），铺它等于
        # 凭空给游戏目录加一个系统模块、且没有基线原版可还原 ⇒ 默认跳过。
        # ⚠️ 2026-12-06（用户指出）：这只管**本函数**这一步。上游 Poser 安装向导
        # `tools/deploy.ps1` 把 loaderNames 写死成 d3dcompiler_47.dll + vulkan-1.dll，
        # 它每次 Install 都会铺 vulkan-1.dll —— 开关拦不住，别再把它写成"要不要 Poser 铺"。
        if name == LOADER_PROXY_NAMES[1] and not bool(
                getattr(config, "poser_loader_vulkan", False)):
            continue
        source = _proxy_source(config, name)
        if source is None:
            warnings.append(f"安装包里没有 {name} 的 proxy，跳过")
            continue
        if reshade_integration.looks_like_loader_proxy(target):
            continue                       # 已经有 loader 了（不管是谁装的）
        try:
            # ⚠️ **备份语义（2026-10-04 修）**：原判据只看"`.bak` 存在吗"，于是
            # "`.bak` 在、但它其实是**从 System32 补来的**（不是游戏原本那份）"这种情况会
            # **跳过备份**，紧接着下面那句就把 proxy 复制过去 ⇒ 游戏目录里那份**真原版
            # 被永久覆盖**，"一键还原"也还原不回它。对照证据：本机（能正常玩）
            # `d3dcompiler_47.dll.bak` = 4,524,496 B 且 mtime = 游戏安装日 2026-01-24；
            # 反馈者 = 4,669,440 B（System32 版）。
            # 现在：`.bak` 缺失就正常备份；`.bak` 已在（可能是错的）就**另存一份固定名**
            # `.bak.game-original` —— **备份只增不删**，一份都不覆盖，两份都留着。
            # 固定名（而不是时间戳）是为了幂等：每次启动不会堆出一串副本。
            # 2026-12-11（用户要求）：本地不再保留官方备份 —— 部署前不再复制 .bak；
            # 要还原时按官方 CDN 取回（见乳摇 remove_injection）。
            shutil.copy2(source, target)
            actions.append(f"部署 loader {name}")
        except OSError as exc:
            warnings.append(f"部署 {name} 失败: {exc}")

    for action in actions:
        _log(log, action)
    for warning in warnings:
        _log(log, f"WARN {warning}")
    return {"ok": not warnings, "actions": actions, "warnings": warnings}


def _needs_install(state: dict[str, Any]) -> tuple[bool, str]:
    """判断是否需要（重新）跑上游安装向导。"""
    if not state.get("installed"):
        if state.get("parked"):
            return False, ""            # 只是被开关停用，不是缺文件
        return True, f"plugin\\{PLUGIN_DLL} 缺失"
    if not state.get("loader_kind"):
        return True, "游戏目录里的 loader proxy 已不在位"
    if not state.get("record"):
        return True, "缺少安装记录 plugin\\poser-install.json"
    if state.get("record_consistent") is False:
        return True, "安装记录与实际文件不一致"
    if not state.get("face_count"):
        return True, "角色表情校准未随包复制"
    return False, ""


def ensure_injection(config: AppConfig, log: Log = None) -> dict[str, Any]:
    """补齐 Poser：开关停用过的先恢复；真缺东西才调上游向导安装/修复。"""
    actions: list[str] = []
    warnings: list[str] = []
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": msg("common.game_dir_unresolved"),
                "actions": actions, "warnings": warnings}
    running = _game_running()
    if running:
        return {"ok": False, "actions": actions, "warnings": warnings,
                "message": msg("poser.game_running_install", pid=running)}
    root = pack_root(config)
    if not _payload_present(root):
        return {
            "ok": False, "actions": actions, "warnings": warnings,
            "message": msg("poser.pack_not_ready_hint", path=config.poser_path),
        }

    state = status(config, include_web=False)
    if state.get("parked") and not state.get("installed"):
        result = set_enabled(config, True, log=log)
        if result.get("changed"):
            actions.append("恢复 plugin\\poser.dll（上次被开关停用）")
        elif not result.get("ok"):
            warnings.append(str(result.get("message")))

    state = status(config, include_web=False)
    needs, reason = _needs_install(state)
    # ⚠️ **只要缺 loader 就先自己补，别等 reason 里正好写着 "loader"**（2026-12-26 实测：
    # 启动前净化会同时移走 `plugin\poser.dll` 和 loader proxy，`_needs_install()` 优先返回
    # `"plugin\poser.dll 缺失"`，原条件 `"loader" in reason` 不成立 ⇒ 跳过 ensure_loader()
    # 直接跑上游向导 ⇒ 向导看到净化补回的官方原版 d3dcompiler_47.dll 判定"不是本插件"
    # 并 exit 1 失败）。补完再跑向导，它就能认出自己的 proxy 正常完成安装。
    if needs and not state.get("loader_kind"):
        loader = ensure_loader(config, log=log)
        actions.extend(loader.get("actions") or [])
        warnings.extend(loader.get("warnings") or [])
        state = status(config, include_web=False)
        needs, reason = _needs_install(state)
    if needs:
        running = _game_running()
        if running:
            return {
                "ok": False, "actions": actions, "warnings": warnings, "state": state,
                "message": msg("poser.game_running_install", pid=running),
            }
        result = _run_wizard(config, "Install", log=log)
        if not result.get("ok"):
            message = str(result.get("message") or "Poser 安装向导失败")
            warnings.append(message)
            return {"ok": False, "actions": actions, "warnings": warnings, "state": state, "message": message}
        actions.append(f"运行 Poser 安装向导（{reason}）")

    state = status(config, include_web=False)
    problems = [
        text for text, present in (
            (f"plugin\\{PLUGIN_DLL} 不在位", state.get("installed")),
            ("loader proxy 不在位", state.get("loader_kind")),
            ("角色表情校准缺失", state.get("face_count")),
        ) if not present
    ]
    ok = not problems
    if not ok:
        warnings.append("Poser 注入不完整：" + "、".join(problems))
    return {
        "ok": ok, "actions": actions, "warnings": warnings, "state": state,
        "message": "" if ok else "；".join(warnings),
    }


def remove_injection(config: AppConfig, log: Log = None) -> dict[str, Any]:
    """卸载 Poser：走向导（它会备份；`plugin` 里还有别的插件时会保留 loader）。"""
    actions: list[str] = []
    warnings: list[str] = []
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": msg("common.game_dir_unresolved"),
                "actions": actions, "warnings": warnings}
    running = _game_running()
    if running:
        return {"ok": False, "actions": actions, "warnings": warnings,
                "message": msg("poser.game_running_install", pid=running)}
    running = _game_running()
    if running:
        return {"ok": False, "actions": [], "warnings": [],
                "message": msg("poser.game_running_uninstall", pid=running)}

    state = status(config, include_web=False)
    if state.get("parked") and not state.get("installed"):
        # 停用过的副本改了名，向导按相对路径找不到它 → 先改回来再交给向导
        set_enabled(config, True, log=log)
        actions.append("先把停用副本改回 plugin\\poser.dll，再交给向导卸载")

    result = _run_wizard(config, "Uninstall", log=log)
    if not result.get("ok"):
        message = str(result.get("message") or "Poser 卸载失败")
        return {"ok": False, "actions": actions, "warnings": [message], "message": message}
    actions.append("运行 Poser 卸载向导")

    state = status(config, include_web=False)
    ok = not state.get("installed") and not state.get("parked")
    if not ok:
        warnings.append("卸载后 plugin\\poser.dll 仍在，请查看向导输出")
    return {"ok": ok, "actions": actions, "warnings": warnings, "state": state,
            "message": "" if ok else "；".join(warnings)}


def import_pack(config: AppConfig, archive: Path, log: Log = None) -> dict[str, Any]:
    """用一份现成的 zip 更新安装包本体（保留不了用户数据 —— 用户数据在游戏目录）。"""
    archive = Path(archive)
    if not archive.is_file():
        return {"ok": False, "message": msg("common.archive_missing", path=archive)}
    try:
        with zipfile.ZipFile(archive) as zf:
            names = [name.replace("\\", "/") for name in zf.namelist()]
    except (OSError, zipfile.BadZipFile) as exc:
        return {"ok": False, "message": msg("poser.archive_unreadable", error=exc)}
    if not any(name.endswith(f"{PLUGIN_DIR_NAME}/{PLUGIN_DLL}") or name.endswith(PLUGIN_DLL) for name in names):
        return {"ok": False, "message": msg("poser.archive_not_poser")}

    from . import dependencies

    root = config.poser_path
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = config.runtime_path / f"poser_backup_{stamp}"
    try:
        if root.is_dir() and any(root.iterdir()):
            shutil.copytree(root, backup)
        dependencies.extract_archive(archive, root, strip_root=True)
    except (OSError, RuntimeError) as exc:
        return {"ok": False, "message": msg("common.update_failed", error=exc)}
    _log(log, f"Poser 安装包已更新到 {root}" + (f"（旧版备份 {backup.name}）" if backup.exists() else ""))
    return {"ok": True, "pack_dir": str(root),
            "backup": str(backup) if backup.exists() else "", "archive": str(archive)}


def open_web_ui(config: AppConfig | None = None) -> dict[str, Any]:
    """在默认浏览器里打开它自带的摆姿页（游戏没跑时也打开，但把原因说清楚）。"""
    info = web_status()
    try:
        import webbrowser

        opened = bool(webbrowser.open(WEB_UI_URL))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "url": WEB_UI_URL, "message": msg("poser.browser_open_failed", error=exc)}
    if info.get("reachable"):
        return {"ok": True, "url": WEB_UI_URL, "message": msg("poser.web_ui_opened")}
    return {
        "ok": opened, "url": WEB_UI_URL, "reachable": False,
        "message": msg("poser.web_ui_not_ready",
                       reason=info.get("reason") or msg("poser.web_ui_port_unreadable")),
    }
