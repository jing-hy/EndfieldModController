# SPDX-License-Identifier: AGPL-3.0-only
r"""游戏目录里"我们会覆盖的系统模块"的**原版基线**（备份 / 核对 / 官方清单接口）。

## 为什么要有这个模块（2026-12-02）

用户机器上反复出现同一类事故：把 `<游戏目录>\d3dcompiler_47.dll` / `vulkan-1.dll`
换成 loader proxy（乳摇 / Poser 的底座），或者把 proxy 的 `.bak` 当成"游戏原版"再还原回去
—— 结果游戏目录里永久没有**游戏自带**的那两份，游戏起不来；而且谁都说不清"原版长什么样"。

现在这套机制只回答三件事，且**不猜**：

1. **基线是什么**：`capture()` 把游戏目录里那份原样复制到 `<数据根>\game_original\`，
   记下 size / sha256 / mtime，外加**游戏版本锚点**（`game_files` / `verify_files` 的 md5+size）。
2. **现在对不对**：`preflight()` 每次一键启动前跑一遍：锚点没变就不动；锚点变了（游戏更新过）
   就用当前文件刷新基线；当前文件是**我们铺的 proxy** 则只报不动。
3. **官方怎么说**：`official_manifest()` 读外部导入的官方清单（`<数据根>\game_original\official.json`）。
   ⚠️ **拿不到官方数据时状态是 `official_unknown`，任何调用方都不得据此判定"通过"**。

## 红线条（与 `game_clean` 同一套）

* 只增不删：刷新基线前把旧的整份移到 `_prev\<stamp>\`（只留最近一份，可回退一步）。
* 不拿 System32 冒充原版：`_prev`/基线里的文件一律以 **sha256** 认定，大小只做快速筛。
* 判"是不是我们铺的 proxy"用**内容标记 + 随包 proxy 的 sha256 白名单**，
  **不再用"小于 200 KB 就是 proxy"**（本次事故就是这条判据放过了 1.7 MB 的 System32 版）。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path
from typing import Any, Callable

from . import fsutil
from .config import AppConfig

#: 我们会往游戏目录里写/替换的系统模块（模块名 → 允许放在游戏根目录的相对路径）。
#: 只列**我们真的会动**的：两个 loader 底座；`nvngx_dlss.dll` 仅当用户打开了
#: "部署新版 DLSS 运行库"（`deploy_new_nvngx`）时才算 —— 否则那不是我们的战场。
BASE_PROXY_MODULES = ("d3dcompiler_47.dll", "vulkan-1.dll")
NVNGX_MODULE = "nvngx_dlss.dll"

#: 基线目录名（在**数据根**下，不在 `runtime\` 里 —— 依赖清空只清 runtime/assets）。
BASE_DIR_NAME = "game_original"
MANIFEST_NAME = "manifest.json"
OFFICIAL_NAME = "official.json"
FILES_DIR_NAME = "files"
PREV_DIR_NAME = "_prev"

#: 游戏版本锚点：启动器更新时与游戏文件同批写入，**md5 与启动器口径一致**。
ANCHOR_FILES = ("game_files", "verify_files")

Log = Callable[[str], None] | None


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


# ---------------------------------------------------------------------------
# 路径
# ---------------------------------------------------------------------------
def base_dir(config: AppConfig) -> Path:
    """基线根目录：`<数据根>\\game_original\\`（**不在清理白名单里**）。"""
    return Path(config.base_dir) / BASE_DIR_NAME


def manifest_path(config: AppConfig) -> Path:
    return base_dir(config) / MANIFEST_NAME


def official_path(config: AppConfig) -> Path:
    return base_dir(config) / OFFICIAL_NAME


def files_dir(config: AppConfig) -> Path:
    return base_dir(config) / FILES_DIR_NAME


def game_dir(config: AppConfig) -> Path | None:
    """用户**实际在玩**的那份游戏目录（与 `game_clean.audit` 同一口径）。"""
    from . import reshade_integration

    try:
        return reshade_integration.detect_game_dir(config, prefer_actual=True)
    except Exception:  # noqa: BLE001 —— 定位失败不该让调用方炸
        return None


def managed_modules(config: AppConfig) -> tuple[str, ...]:
    """本机当前要纳入基线的模块（默认两个 loader 底座）。"""
    modules = list(BASE_PROXY_MODULES)
    if bool(getattr(config, "deploy_new_nvngx", False)):
        modules.append(NVNGX_MODULE)
    return tuple(modules)


# ---------------------------------------------------------------------------
# 指纹
# ---------------------------------------------------------------------------
def _sha256(path: Path) -> str:
    try:
        return fsutil.sha256_file(path)
    except OSError:
        return ""


def _md5(path: Path) -> str:
    """与官方启动器的 `game_files_md5` 同一种算法。"""
    try:
        digest = hashlib.md5()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return ""


#: 随包 proxy 的 sha256 白名单缓存（key = assets 根目录字符串）。
_BUNDLED_PROXY_CACHE: dict[str, set[str]] = {}


def bundled_proxy_hashes(config: AppConfig) -> set[str]:
    """随包 loader proxy 的 sha256 集合 —— **判"这是我们铺的"的最硬证据**。

    为什么要它（2026-12-02 现场）：故障机游戏目录里的 `vulkan-1.dll` 是 35,328 B 的 proxy，
    而 `.bak` 是 1,695,280 B 的 **System32 版**。只按大小判"≥200 KB 就是原版"会把后者当原版
    还原回去 —— 游戏照样起不来。这里改成与**我们随包那份 proxy** 比哈希：命中即"我们的"。
    """
    try:
        assets = Path(config.base_dir) / "assets"
    except Exception:  # noqa: BLE001
        return set()
    key = str(assets)
    cached = _BUNDLED_PROXY_CACHE.get(key)
    if cached is not None:
        return cached
    found: set[str] = set()
    names = {name.lower() for name in BASE_PROXY_MODULES}
    for root in (assets / "secondary_motion", assets / "poser"):
        try:
            if not root.is_dir():
                continue
        except OSError:
            continue
        try:
            for path in root.rglob("*"):
                if not path.is_file() or path.name.lower() not in names:
                    continue
                digest = _sha256(path)
                if digest:
                    found.add(digest)
        except OSError:
            continue
    _BUNDLED_PROXY_CACHE[key] = found
    return found


def looks_like_our_proxy(config: AppConfig, path: Path) -> str:
    """这份文件是不是"被塞进游戏目录的 proxy"？返回原因（空串 = 看着像正经模块）。

    三条判据（任一命中即不是原版）：
      ① 内容带 loader 标记（`[LOADER] started` / `[PROXY] plugins loaded via`）；
      ② sha256 命中**随包 proxy** 白名单；
      ③ 小于 200 KB 且不是我们已知的任何模块 —— 兜底（真 DLL 都是 MB 级）。
    """
    try:
        if not path.is_file():
            return ""
    except OSError:
        return ""
    try:
        from . import reshade_integration

        if reshade_integration.looks_like_loader_proxy(path):
            return "loader-markers"
        if reshade_integration.looks_like_optiscaler(path):
            return "optiscaler"
    except Exception:  # noqa: BLE001
        pass
    digest = _sha256(path)
    if digest and digest in bundled_proxy_hashes(config):
        return "bundled-proxy"
    try:
        if path.stat().st_size < 200_000:
            return "too-small"
    except OSError:
        return ""
    return ""


def anchors(game: Path | None) -> dict[str, dict[str, Any]]:
    """游戏版本锚点：`game_files` / `verify_files` 的 size + md5（不存在则 absent）。"""
    result: dict[str, dict[str, Any]] = {}
    if game is None:
        return result
    for name in ANCHOR_FILES:
        path = game / name
        try:
            if not path.is_file():
                result[name] = {"present": False}
                continue
            result[name] = {
                "present": True,
                "size": path.stat().st_size,
                "md5": _md5(path),
            }
        except OSError:
            result[name] = {"present": False}
    return result


# ---------------------------------------------------------------------------
# 基线读写
# ---------------------------------------------------------------------------
def read_manifest(config: AppConfig) -> dict[str, Any] | None:
    """读当前基线（读不出来 = 没有基线，调用方据此走"没基线"分支）。"""
    path = manifest_path(config)
    if not path.is_file():
        return None
    data = fsutil.read_json(path)
    if not isinstance(data, dict) or not data.get("files"):
        return None
    return data


def _file_entry(config: AppConfig, entry: dict[str, Any]) -> Path:
    return files_dir(config) / str(entry.get("relative") or "")


def _rotate_prev(config: AppConfig) -> None:
    """刷新基线前把旧的一份整份移到 `_prev\\<stamp>\\`（只留最近一份）。"""
    root = base_dir(config)
    prev_root = root / PREV_DIR_NAME
    try:
        if prev_root.is_dir():
            shutil.rmtree(prev_root)
    except OSError:
        pass
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = prev_root / stamp
    try:
        target.mkdir(parents=True, exist_ok=True)
        for name in (MANIFEST_NAME, FILES_DIR_NAME):
            source = root / name
            if source.is_file():
                shutil.copy2(source, target / name)
            elif source.is_dir():
                shutil.copytree(source, target / name, dirs_exist_ok=True)
    except OSError as exc:  # 回退副本失败不该拦住基线刷新
        _log(None, f"WARN 基线回退副本失败（不影响本次刷新）: {exc}")


def capture(config: AppConfig, *, reason: str = "manual", log: Log = None) -> dict[str, Any]:
    """采集/刷新基线。

    **只要有任何一个受管文件看起来是 proxy，就整体放弃**（不改动现有基线）——
    半套基线比没有基线更危险：它会让 `restore_module` 把 proxy 当原版放回去。
    """
    game = game_dir(config)
    if game is None:
        return {"ok": False, "state": "no_game_dir", "message": "没有找到游戏目录", "files": []}

    entries: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    missing: list[str] = []
    for name in managed_modules(config):
        source = game / name
        if not source.is_file():
            missing.append(name)
            continue
        why = looks_like_our_proxy(config, source)
        if why:
            skipped.append({"relative": name, "reason": why})
            continue
        try:
            entries.append({
                "relative": name,
                "size": source.stat().st_size,
                "sha256": _sha256(source),
                "mtime": int(source.stat().st_mtime),
                "source": "game_dir",
            })
        except OSError as exc:
            skipped.append({"relative": name, "reason": f"读不到: {exc}"})

    if skipped:
        detail = "、".join(f"{item['relative']}（{item['reason']}）" for item in skipped)
        message = (f"**不采集基线**：{detail} 是 loader proxy / 第三方文件，不是游戏原版。"
                   "先把它们换回游戏自带那份（官方启动器的「校验 / 修复游戏文件」），再来备份。")
        _log(log, "WARN " + message)
        return {"ok": False, "state": "proxy_present", "message": message,
                "files": [], "skipped": skipped, "missing": missing}
    if not entries:
        message = ("游戏目录里没有可备份的系统模块"
                   + ("（缺 " + "、".join(missing) + "）" if missing else ""))
        _log(log, "WARN " + message)
        return {"ok": False, "state": "nothing_to_capture", "message": message,
                "files": [], "skipped": [], "missing": missing}

    root = base_dir(config)
    try:
        root.mkdir(parents=True, exist_ok=True)
        target_files = files_dir(config)
        target_files.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {"ok": False, "state": "write_failed",
                "message": f"建基线目录失败: {exc}", "files": []}

    _rotate_prev(config)

    # 先落文件副本（复制成功后再写清单 —— 清单指向不存在的文件比没有清单更糟）
    for entry in entries:
        source = game / str(entry["relative"])
        dest = target_files / str(entry["relative"])
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
        except OSError as exc:
            return {"ok": False, "state": "copy_failed",
                    "message": f"复制 {entry['relative']} 失败: {exc}", "files": []}

    official = read_official(config) or {}
    manifest = {
        "schema": 1,
        "game_dir": str(game),
        "captured_at": int(time.time()),
        "reason": reason,
        "anchors": anchors(game),
        "files": entries,
        "official": {
            "source": official.get("source") or "none",
            "captured_at": official.get("captured_at") or 0,
            "files_covered": _official_coverage(official, entries),
        },
    }
    try:
        fsutil.write_json(manifest_path(config), manifest)
    except OSError as exc:
        return {"ok": False, "state": "write_failed",
                "message": f"写基线清单失败: {exc}", "files": []}

    _log(log, f"原版基线已{'刷新' if reason == 'game_update' else '采集'}：{len(entries)} 个文件 → {root}")
    return {"ok": True, "state": "captured", "reason": reason,
            "message": f"已备份 {len(entries)} 个系统模块到 {root}",
            "files": entries, "skipped": [], "missing": missing,
            "anchors": manifest["anchors"]}


# ---------------------------------------------------------------------------
# 官方清单（预留接口）
# ---------------------------------------------------------------------------
def read_official(config: AppConfig) -> dict[str, Any] | None:
    """读外部导入的官方清单（`official.json`）。不存在返回 None。"""
    path = official_path(config)
    if not path.is_file():
        return None
    data = fsutil.read_json(path)
    if not isinstance(data, dict):
        return None
    if not (data.get("files") or data.get("anchors")):
        return None
    return data


def _official_index(official: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """`{文件名(小写): {md5, sha256, size}}` —— 只按文件名匹配（官方清单是相对游戏根）。"""
    index: dict[str, dict[str, Any]] = {}
    if not official:
        return index
    for item in official.get("files") or []:
        if not isinstance(item, dict):
            continue
        path = str(item.get("path") or item.get("relative") or "").replace("\\", "/")
        name = path.rsplit("/", 1)[-1].lower()
        if not name:
            continue
        index[name] = {
            "md5": str(item.get("md5") or "").lower(),
            "sha256": str(item.get("sha256") or "").lower(),
            "size": int(item.get("size") or 0),
        }
    return index


def _official_coverage(official: dict[str, Any] | None, entries: list[dict[str, Any]]) -> int:
    index = _official_index(official)
    return sum(1 for entry in entries if str(entry.get("relative") or "").lower() in index)


def _compare_official(config: AppConfig, relpath: str, path: Path | None,
                      official: dict[str, Any] | None) -> dict[str, Any]:
    """逐文件与官方比对：ok / mismatch / not_covered / official_unknown。"""
    if not official:
        return {"status": "official_unknown"}
    index = _official_index(official)
    expected = index.get(relpath.lower())
    if not expected:
        return {"status": "not_covered"}
    if path is None or not path.is_file():
        return {"status": "mismatch", "detail": "文件不存在"}
    if expected.get("size") and path.stat().st_size != expected["size"]:
        return {"status": "mismatch",
                "detail": f"大小 {path.stat().st_size:,} ≠ 官方 {expected['size']:,}"}
    if expected.get("md5"):
        if _md5(path) != expected["md5"]:
            return {"status": "mismatch", "detail": "md5 与官方不一致"}
    elif expected.get("sha256"):
        if _sha256(path).lower() != expected["sha256"]:
            return {"status": "mismatch", "detail": "sha256 与官方不一致"}
    return {"status": "ok"}


def import_official(config: AppConfig, path: str | Path) -> dict[str, Any]:
    """导入一份官方清单 JSON（抓包得到的 `latest_games` / 官方 verify 清单都可以）。

    只校验**结构**，不联网、不解密本地那两个加密文件。字段约定见模块 docstring。
    """
    source = Path(path)
    if not source.is_file():
        return {"ok": False, "message": f"文件不存在: {source}"}
    try:
        data = json.loads(fsutil.read_text_tolerant(source))
    except (OSError, ValueError) as exc:
        return {"ok": False, "message": f"读不出来: {exc}"}
    if not isinstance(data, dict):
        return {"ok": False, "message": "顶层必须是 JSON 对象"}

    payload: dict[str, Any] = {
        "source": str(data.get("source") or "imported"),
        "captured_at": int(data.get("captured_at") or time.time()),
        "imported_from": str(source),
    }
    # ① 锚点：兼容启动器 latest_games 的字段名
    anchors_in: dict[str, Any] = {}
    raw_anchors = data.get("anchors")
    if isinstance(raw_anchors, dict):
        anchors_in.update(raw_anchors)
    for key in ("game_files_md5", "v2_verify_files_md5", "v2_verify_files_size"):
        if key in data:
            anchors_in[key] = data[key]
    if anchors_in:
        payload["anchors"] = anchors_in
    # ② 逐文件清单（可选）
    files_in: list[dict[str, Any]] = []
    for item in data.get("files") or []:
        if not isinstance(item, dict):
            continue
        rel = str(item.get("path") or item.get("relative") or "").strip()
        if not rel:
            continue
        files_in.append({
            "path": rel.replace("\\", "/"),
            "md5": str(item.get("md5") or "").lower(),
            "sha256": str(item.get("sha256") or "").lower(),
            "size": int(item.get("size") or 0),
        })
    if files_in:
        payload["files"] = files_in
    if not (payload.get("anchors") or payload.get("files")):
        return {"ok": False,
                "message": "没读到任何有用字段（需要 anchors 或 files）"}

    try:
        base_dir(config).mkdir(parents=True, exist_ok=True)
        fsutil.write_json(official_path(config), payload)
    except OSError as exc:
        return {"ok": False, "message": f"写 official.json 失败: {exc}"}
    return {"ok": True, "message": f"已导入官方清单（{len(files_in)} 个文件）",
            "files": len(files_in), "anchors": bool(payload.get("anchors"))}


# ---------------------------------------------------------------------------
# 状态与核对
# ---------------------------------------------------------------------------
def _classify(config: AppConfig, game: Path, entry: dict[str, Any],
              official: dict[str, Any] | None) -> dict[str, Any]:
    name = str(entry.get("relative") or "")
    path = game / name
    result: dict[str, Any] = {"relative": name, "baseline_sha256": entry.get("sha256") or "",
                              "baseline_size": int(entry.get("size") or 0)}
    if not path.is_file():
        result["status"] = "missing"
    else:
        why = looks_like_our_proxy(config, path)
        if why:
            result["status"] = "proxy"
            result["detail"] = why
        else:
            current = _sha256(path)
            result["current_sha256"] = current
            result["current_size"] = path.stat().st_size
            result["status"] = "same" if current and current == entry.get("sha256") else "different"
    result["official"] = _compare_official(config, name, path if path.is_file() else None, official)
    return result


def _anchors_equal(left: dict[str, Any], right: dict[str, Any]) -> bool:
    for name in ANCHOR_FILES:
        a = (left or {}).get(name) or {}
        b = (right or {}).get(name) or {}
        if bool(a.get("present")) != bool(b.get("present")):
            return False
        if not a.get("present"):
            continue
        if a.get("size") != b.get("size") or a.get("md5") != b.get("md5"):
            return False
    return True


def status(config: AppConfig) -> dict[str, Any]:
    """给 UI / 诊断包看的一眼状态（2026-12-04：只看**官方基线**，不再有本地副本）。"""
    game = game_dir(config)
    official = read_official(config)
    current = anchors(game)
    expected = str((official or {}).get("anchors", {}).get("game_files_md5")
                   or (official or {}).get("game_files_md5") or "").lower()
    local_md5 = str((current.get("game_files") or {}).get("md5") or "").lower()
    match = bool(expected and local_md5 and expected == local_md5)
    version = str((official or {}).get("version") or "")
    result: dict[str, Any] = {
        "ok": True,
        "base_dir": str(base_dir(config)),
        "game_dir": str(game) if game else "",
        # 兼容旧字段名（前端 / 诊断包还在读 has_baseline）
        "has_baseline": bool(official),
        "has_official": bool(official),
        "official_version": version,
        "official_game_files_md5": expected,
        "local_game_files_md5": local_md5,
        "anchors_match": match,
        "captured_at": int((official or {}).get("captured_at") or 0),
        "anchors": current,
        "current_anchors": current,
        "official": {
            "present": bool(official),
            "source": (official or {}).get("source") or "none",
            "version": version,
            "files": len((official or {}).get("files") or []),
            "file_path": str((official or {}).get("file_path") or ""),
        },
        "legacy_backup": files_dir(config).is_dir(),
        "files": [],
        "bytes": 0,
    }
    if not official:
        result["message"] = "还没有官方基线（点「获取官方基线」）"
    elif not local_md5:
        result["message"] = "读不到 game_files（游戏目录对吗？）"
    elif match:
        result["message"] = "与官方基线一致（版本 %s）" % (version or "?")
    else:
        result["message"] = "版本锚点与官方不一致（游戏更新过或被改过）"
    return result


def preflight(config: AppConfig, *, log: Log = None) -> dict[str, Any]:
    """一键启动前的核对（**只读、绝不联网、不写任何文件**）。

    2026-12-04 改（用户拍板「不必从游戏里面搬了，直接去掉备份文件夹」）：
    不再采集/刷新本地文件副本，只回答一个问题 —— **游戏目录的版本锚点
    （`game_files` 的 md5）跟官方基线对不对得上**。

    判定表：
      * 没有游戏目录 → `no_game_dir`
      * 没有官方基线 → `official_unknown`（不阻断启动；提示去设置页「获取官方基线」）
      * 锚点一致 → `ok`
      * 锚点不一致 → `anchor_mismatch`（游戏更新过或被改；需要重新获取官方基线再核对）
      * 缺 md5 → `anchor_unknown`
    """
    game = game_dir(config)
    if game is None:
        return {"ok": False, "state": "no_game_dir", "message": "没有找到游戏目录", "files": []}

    current = anchors(game)
    official = read_official(config)
    if not official:
        message = "还没有官方基线 —— 设置页点「获取官方基线」后才知道游戏文件是不是原版"
        _log(log, "WARN " + message)
        return {"ok": True, "state": "official_unknown", "message": message,
                "files": [], "anchors": current}

    expected = str((official.get("anchors") or {}).get("game_files_md5")
                   or official.get("game_files_md5") or "").lower()
    local_md5 = str((current.get("game_files") or {}).get("md5") or "").lower()
    version = str(official.get("version") or "")
    if not expected or not local_md5:
        return {"ok": True, "state": "anchor_unknown",
                "message": "拿不到 game_files 的 md5（本地或官方缺一项），无法核对版本",
                "files": [], "anchors": current, "official_version": version}
    if expected == local_md5:
        return {"ok": True, "state": "ok",
                "message": f"游戏目录与官方基线一致（版本 {version or '?'}）",
                "files": [], "anchors": current, "official_version": version}
    message = (f"游戏目录的版本锚点与官方基线不一致（本地 {local_md5[:8]}…，"
               f"官方 {expected[:8]}…）—— 游戏更新过，或文件被改过。"
               "去设置页点「获取官方基线」重新核对。")
    _log(log, "WARN " + message)
    return {"ok": False, "state": "anchor_mismatch", "message": message,
            "files": [], "anchors": current, "official_version": version}


def restore_module(config: AppConfig, relative: str, *, log: Log = None) -> dict[str, Any]:
    """用**可信基线**把某个受管文件放回游戏目录。

    可信 = 基线里确实有这一项 **且** `files\\<relative>` 的 sha256 与清单一致。
    不可信时**什么都不做**（绝不拿 System32 版或 proxy 冒充原版）。

    ★ 2026-12-06：参数是**相对游戏目录的完整路径**（`CefView/vulkan-1.dll`），不是文件名。
      只按文件名匹配会把子目录里的原版放回根目录（位置错），也会把"基线里根本没有
      子目录条目"误报成"没有可信原版"，启动链据此中止 —— 一键启动卡在补文件循环里。
    """
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": "没有找到游戏目录"}
    manifest = read_manifest(config)
    if not manifest:
        return {"ok": False, "message": "没有原版基线 —— 先用官方启动器「校验 / 修复游戏文件」，再备份基线"}
    wanted = str(relative or "").replace("\\", "/").strip("/").lower()
    entry = next((item for item in manifest.get("files") or []
                  if str(item.get("relative") or "").replace("\\", "/").strip("/").lower() == wanted), None)
    if entry is None:
        return {"ok": False, "message": f"基线里没有 {relative}（它可能是用户没备份过的模块）"}
    source = _file_entry(config, entry)
    if not source.is_file():
        return {"ok": False, "message": f"基线里的 {relative} 副本不见了（删过？）"}
    digest = _sha256(source)
    if not digest or digest != entry.get("sha256"):
        return {"ok": False, "message": f"基线里的 {relative} 与其清单指纹对不上，拒绝还原（基线可能被改过）"}
    target = game / str(entry.get("relative") or relative)
    try:
        # 子目录还原（CefView/x.dll）要先把目录建回来：净化搬走后目录可能已空/被删。
        target.parent.mkdir(parents=True, exist_ok=True)
        fsutil.write_bytes_atomic(target, source.read_bytes())
    except OSError as exc:
        return {"ok": False, "message": f"还原 {relative} 失败（文件被占用？）: {exc}"}
    _log(log, f"已用基线还原 {relative}（{target.stat().st_size:,} B）")
    # ★ 2026-12-04（用户指出「EMC 改完之后你也没保存 md5」）：写回之后**把清单里这条的
    #   实际 mtime 同步过去**。内容没变（上面已核过 sha256），变的只是文件时间；
    #   不同步的话，清单还停在"采集那一刻"，`status` / 诊断里"与游戏目录一致"这句话
    #   与磁盘上的文件时间对不上，看起来像基线没生效。
    try:
        entry["mtime"] = int(target.stat().st_mtime)
        entry["restored_at"] = int(time.time())
        fsutil.write_json(manifest_path(config), manifest)
    except OSError as exc:
        _log(log, f"WARN 同步基线清单的 mtime 失败（不影响本次还原）: {exc}")
    return {"ok": True, "message": f"已还原 {relative}", "path": str(target),
            "sha256": digest, "size": target.stat().st_size,
            "mtime": int(target.stat().st_mtime)}


def summary_lines(config: AppConfig) -> list[str]:
    """诊断包 `summary.txt` 用的一小段（只读，不触发采集）。"""
    try:
        state = status(config)
    except Exception as exc:  # noqa: BLE001
        return [f"  读取失败: {exc}"]
    if not state.get("has_baseline"):
        return [f"  基线: 还没有（目录 {state.get('base_dir')}）"]
    lines = [
        f"  基线: {state.get('base_dir')}（{len(state.get('files') or [])} 个文件，"
        f"{state.get('bytes', 0):,} B）",
        f"  与游戏目录: {state.get('message')}",
        f"  官方清单: {'已导入' if state['official']['present'] else '未导入（official_unknown）'}",
    ]
    for item in state.get("files") or []:
        official = (item.get("official") or {}).get("status") or "-"
        lines.append(f"    {item.get('relative')}: {item.get('status')}"
                     f"（官方核对 {official}）")
    return lines


# ---------------------------------------------------------------------------
# 官方接口（2026-12-04 实测；取证见 docs/dev/官方接口-20261204.md）
# ---------------------------------------------------------------------------
#: 官方版本接口。**参数名是 appcode** —— 写成 app_code 会得到
#: 404 "app not patchExist"（踩过：那个错误码是"参数名不对"，不是"资源不存在"）。
OFFICIAL_BASE = "https://launcher.hypergryph.com"
OFFICIAL_APPCODE = "6LL0KJuqHBVz33WK"
OFFICIAL_CHANNEL = "1"
OFFICIAL_SUB_CHANNEL = "1"
OFFICIAL_TIMEOUT = 20

#: 原版**应该有**、且我们（或 Mod）可能替换掉的文件（相对游戏目录，POSIX 分隔）。
#: 核对方式：对官方 CDN 发 HEAD 拿 Content-Length，与本地比大小（**不下载内容**）。
#: 大小对不上 / 本地缺失 ⇒ 需要从官方 CDN 下载补回。
CANDIDATE_FILES = (
    "d3dcompiler_47.dll",
    "vulkan-1.dll",
    "nvngx_dlss.dll",
    "nvngx_dlssg.dll",
    "nvngx_dlssd.dll",
    "nvngx_deepdvc.dll",
    "sl.common.dll",
    "sl.deepdvc.dll",
    "sl.dlss.dll",
    "sl.dlss_d.dll",
    "sl.dlss_g.dll",
    "sl.interposer.dll",
    "sl.pcl.dll",
    "sl.reflex.dll",
    "CefView/d3dcompiler_47.dll",
    "CefView/vulkan-1.dll",
)


def _official_opener():
    """不走系统代理的 opener —— 游戏接口本来就是直连，多一层代理只多一个变数。"""
    import urllib.request

    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def candidate_files(config: AppConfig) -> list[str]:
    """要核对的文件清单：固定候选 + 从随包 assets 里扫到的 dll 名（将来加注入物不漏）。"""
    names = set(CANDIDATE_FILES)
    assets = Path(config.base_dir) / "assets"
    try:
        for root in (assets / "secondary_motion", assets / "poser"):
            if not root.is_dir():
                continue
            for path in root.rglob("*.dll"):
                name = path.name
                if name.lower() in {"d3dcompiler_47.dll", "vulkan-1.dll"}:
                    names.add(name)          # 只在根目录出现，别重复加子目录变体
    except OSError:
        pass
    return sorted(names, key=lambda item: (item.lower().startswith("cefview"), item.lower()))


def fetch_official(config: AppConfig, *, timeout: int = OFFICIAL_TIMEOUT,
                   log: Log = None) -> dict[str, Any]:
    """从官方接口拉最新版本信息，写 official.json（**不需要登录**，实测免鉴权）。

    参数：appcode=6LL0KJuqHBVz33WK & channel=1 & sub_channel=1 & version=<本地版本>。
    本地版本取自已有的 official.json；没有就传空串（服务端按"未知版本"返回当前最新）。
    """
    import urllib.error
    import urllib.parse

    previous = read_official(config) or {}
    version = str((previous.get("anchors") or {}).get("version") or previous.get("version") or "")
    query = urllib.parse.urlencode({
        "appcode": OFFICIAL_APPCODE,
        "channel": OFFICIAL_CHANNEL,
        "sub_channel": OFFICIAL_SUB_CHANNEL,
        "version": version,
    })
    url = OFFICIAL_BASE + "/api/game/get_latest?" + query
    try:
        with _official_opener().open(url, timeout=timeout) as resp:
            payload = resp.read()
    except urllib.error.HTTPError as exc:
        return {"ok": False, "state": "http_error",
                "message": "官方接口返回 %s（%s）" % (exc.code, exc.reason)}
    except Exception as exc:  # noqa: BLE001 —— 断网/DNS 失败都要如实报
        return {"ok": False, "state": "network_error",
                "message": "请求官方接口失败: %s" % exc}

    try:
        data = json.loads(payload.decode("utf-8"))
    except ValueError:
        return {"ok": False, "state": "bad_json", "message": "官方接口返回的不是 JSON"}
    if not isinstance(data, dict):
        return {"ok": False, "state": "bad_json", "message": "官方接口返回的不是对象"}
    pkg = data.get("pkg") or {}
    game_md5 = str(pkg.get("game_files_md5") or "").lower()
    file_path = str(pkg.get("file_path") or "")
    if not file_path:
        return {"ok": False, "state": "no_file_path",
                "message": "官方响应里没有 file_path（拿不到单文件下载基址）"}

    official_version = str(data.get("version") or "")
    record: dict[str, Any] = {
        "schema": 1,
        "source": "official_api",
        "captured_at": int(time.time()),
        "version": official_version,
        "client_version": str(data.get("client_version") or ""),
        "game_files_md5": game_md5,
        "file_path": file_path,
        "total_size": int(pkg.get("total_size") or 0),
        # 兼容旧的读取口径（read_official 认 anchors/files 任一非空）
        "anchors": {"game_files_md5": game_md5, "version": official_version},
        "files": [],
    }
    try:
        base_dir(config).mkdir(parents=True, exist_ok=True)
        fsutil.write_json(official_path(config), record)
    except OSError as exc:
        return {"ok": False, "state": "write_failed", "message": "写 official.json 失败: %s" % exc}

    _log(log, "官方基线：版本 %s，game_files_md5 %s…" % (official_version, game_md5[:8]))
    return {"ok": True, "state": "fetched", "version": official_version,
            "game_files_md5": game_md5, "total_size": record["total_size"],
            "message": "已获取官方基线（版本 %s）" % official_version}


# ---------------------------------------------------------------------------
# 随包官方候选快照（official_candidates.json，2026-12-06）
# ---------------------------------------------------------------------------
#: 每个候选路径在**官方 CDN 上是否存在、多大**的随包快照。
#: 与 `component_versions.json` 同一套打法：运行时只读它、绝不联网；发版前由
#: `scripts/check_official_candidates.py` 联网核对一遍，不一致就中止发版。
#: 它解决两件事：
#:   ① 净化能判定「CefView/d3dcompiler_47.dll 就是官方原版」（大小对得上），不再误移；
#:   ② 官方新增/删除候选文件时，清单不会悄悄过期（过期清单会让补文件补错/补不回来）。
OFFICIAL_CANDIDATES_NAME = "official_candidates.json"


def candidate_snapshot_path() -> Path:
    return Path(__file__).with_name(OFFICIAL_CANDIDATES_NAME)


def read_candidate_snapshot() -> dict[str, Any] | None:
    """读随包快照；没有/读不出返回 None（调用方退回"只按基线"的判定）。"""
    path = candidate_snapshot_path()
    if not path.is_file():
        return None
    try:
        data = fsutil.read_json(path)
    except Exception:  # noqa: BLE001 —— 快照坏了就当没有，不阻断启动
        return None
    if not isinstance(data, dict) or not data.get("files"):
        return None
    return data


def candidate_snapshot_entry(relative: str) -> dict[str, Any] | None:
    """快照里这个**相对路径**的官方结论（exists / size）；没有记录返回 None。"""
    snap = read_candidate_snapshot()
    if not snap:
        return None
    wanted = str(relative or "").replace("\\", "/").strip("/").lower()
    for item in snap.get("files") or []:
        if str(item.get("relative") or "").replace("\\", "/").strip("/").lower() == wanted:
            return item
    return None

def official_file_url(official: dict[str, Any] | None, relpath: str) -> str:
    """单文件下载地址 = file_path + / + 游戏内相对路径（实测免鉴权、免 auth_key）。"""
    import urllib.parse

    base = str((official or {}).get("file_path") or "").rstrip("/")
    rel = str(relpath or "").replace("\\", "/").lstrip("/")
    if not base or not rel:
        return ""
    return base + "/" + urllib.parse.quote(rel, safe="/")


def official_probe(url: str, *, timeout: int = OFFICIAL_TIMEOUT) -> dict[str, Any]:
    """用 HEAD 问官方 CDN「这个文件多大」（实测支持 HEAD，返回 Content-Length）。"""
    import urllib.error
    import urllib.request

    if not url:
        return {"exists": False, "size": 0, "state": "no_url", "message": "没有下载基址"}
    try:
        request = urllib.request.Request(url, method="HEAD")
        with _official_opener().open(request, timeout=timeout) as resp:
            size = int(resp.headers.get("content-length") or 0)
            return {"exists": True, "size": size, "state": "ok", "message": ""}
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {"exists": False, "size": 0, "state": "not_found",
                    "message": "官方 CDN 上没有这个文件"}
        return {"exists": False, "size": 0, "state": "http_error", "message": "HTTP %s" % exc.code}
    except Exception as exc:  # noqa: BLE001
        return {"exists": False, "size": 0, "state": "network_error", "message": str(exc)}


def plan_repair(config: AppConfig, *, log: Log = None, timeout: int = OFFICIAL_TIMEOUT) -> dict[str, Any]:
    """核对「游戏目录 vs 官方」，产出一份可执行的修复计划（**先只读，不改文件**）。

    给 UI 的两份清单：
      * need_download：原版**应该有**、但本地缺失或大小与官方不符的文件（从官方 CDN 补回）
      * need_remove  ：原版**根本没有**的文件（game_clean.audit() 的口径：注入 proxy、
                       plugin/*.dll、插件数据目录…），由净化流程移走
    """
    game = game_dir(config)
    if game is None:
        return {"ok": False, "state": "no_game_dir", "message": "没有找到游戏目录",
                "files": [], "need_download": [], "need_remove": []}

    official = read_official(config)
    fetched = False
    if not official:
        got = fetch_official(config, timeout=timeout, log=log)
        if not got.get("ok"):
            return {"ok": False, "state": "official_unknown",
                    "message": (got.get("message") or "拿不到官方基线")
                               + "（断网时会这样；稍后再试，或先用官方启动器修复）",
                    "files": [], "need_download": [], "need_remove": []}
        official = read_official(config)
        fetched = True
    if not official:
        return {"ok": False, "state": "official_unknown", "message": "官方基线写盘后读不回来",
                "files": [], "need_download": [], "need_remove": []}

    expected_md5 = str((official.get("anchors") or {}).get("game_files_md5")
                       or official.get("game_files_md5") or "").lower()
    local_md5 = str((anchors(game).get("game_files") or {}).get("md5") or "").lower()
    if not expected_md5 or not local_md5:
        anchor_state = "unknown"
    else:
        anchor_state = "match" if expected_md5 == local_md5 else "mismatch"

    candidates = candidate_files(config)
    probes: dict[str, dict[str, Any]] = {}

    def _probe(rel: str) -> tuple[str, dict[str, Any]]:
        return rel, official_probe(official_file_url(official, rel), timeout=timeout)

    try:
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for rel, result in pool.map(_probe, candidates):
                probes[rel] = result
    except Exception as exc:  # noqa: BLE001 —— 并发库出问题时退回串行
        _log(log, "WARN 官方大小探测并发失败，改串行: %s" % exc)
        for rel in candidates:
            probes[rel] = _probe(rel)[1]

    files: list[dict[str, Any]] = []
    need_download: list[dict[str, Any]] = []
    for rel in candidates:
        local = game / rel
        local_size = 0
        local_present = False
        try:
            if local.is_file():
                local_present = True
                local_size = local.stat().st_size
        except OSError:
            local_present = False
        probe = probes.get(rel) or {}
        official_size = int(probe.get("size") or 0)
        if not probe.get("exists"):
            if probe.get("state") == "not_found":
                # ★ 官方这个版本里**没有**这个文件（实测：根目录的 vulkan-1.dll 就是这种情况）：
                #   本地有 = 多余的（移走），本地也没有 = 两边都没有，无事。
                state = "extra_local" if local_present else "absent_on_both"
                action = "remove" if local_present else "none"
            else:
                state = "probe_failed"
                action = "none"
        elif not local_present:
            state = "missing"
            action = "download"
        elif official_size and local_size != official_size:
            state = "size_mismatch"
            action = "download"
        else:
            state = "ok"
            action = "none"
        item = {
            "relative": rel,
            "state": state,
            "action": action,
            "local_size": local_size,
            "official_size": official_size,
            "detail": str(probe.get("message") or ""),
        }
        files.append(item)
        if action == "download":
            need_download.append(item)

    # 原版根本没有的文件（注入物 / plugin 载荷 / 插件数据目录）——交给净化去移走
    need_remove: list[dict[str, Any]] = []
    try:
        from . import game_clean

        audit = game_clean.audit(config)
        # ★ 交叉过滤（2026-12-04 实测踩到）：audit 会把 CefView 下**与官方大小一致**的
        #   d3dcompiler_47.dll / vulkan-1.dll 也判成 loader_proxy（它只按"与 System32 不同"
        #   判第三方）。这里以「官方路径 + 官方大小」为准：命中 ok 的一律不是非原版。
        ok_paths = {str(item["relative"]).lower() for item in files if item["state"] == "ok"}
        for finding in audit.get("findings") or []:
            if str(finding.get("relative") or "").lower() in ok_paths:
                continue
            need_remove.append({
                "relative": finding.get("relative"),
                "category": finding.get("category"),
                "label": finding.get("label"),
                "size": finding.get("size") or 0,
                "is_dir": bool(finding.get("is_dir")),
                "action": "remove",
            })
    except Exception as exc:  # noqa: BLE001
        _log(log, "WARN 扫描「原版没有的文件」失败: %s" % exc)

    # 官方清单里没有、但本地存在的那几个候选文件（例如根目录的 vulkan-1.dll）
    for item in files:
        if item.get("action") == "remove" and item.get("state") == "extra_local":
            need_remove.append({
                "relative": item.get("relative"),
                "category": "official_absent",
                "label": "原版没有这个文件",
                "size": int(item.get("local_size") or 0),
                "is_dir": False,
                "action": "remove",
            })

    ok = not need_download and not need_remove
    if need_download:
        message = "需要补 %d 个官方文件" % len(need_download)
    elif need_remove:
        message = "有 %d 项非原版文件需要移走" % len(need_remove)
    else:
        message = "与官方一致：候选 %d 个文件都对得上" % len(candidates)
    if anchor_state == "mismatch":
        message += "；版本锚点与官方不一致（游戏可能更新过，建议重新获取官方基线）"
    _log(log, "官方核查：%s（另有 %d 项非原版文件）" % (message, len(need_remove)))
    return {
        "ok": ok,
        "state": "planned",
        "fetched_official": fetched,
        "anchor_state": anchor_state,
        "local_game_files_md5": local_md5,
        "official_game_files_md5": expected_md5,
        "official_version": str(official.get("version") or ""),
        "message": message,
        "files": files,
        "need_download": need_download,
        "need_remove": need_remove,
        "candidates": len(candidates),
    }


def download_official_file(config: AppConfig, relpath: str, *, timeout: int = 120,
                           log: Log = None, expected_size: int = 0) -> dict[str, Any]:
    """把官方 CDN 上的某个文件下载回来，**先写临时文件、校验通过再原子替换**。"""
    import os

    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": "没有找到游戏目录"}
    url = official_file_url(read_official(config), relpath)
    if not url:
        return {"ok": False, "message": "没有官方下载基址（先获取官方基线）"}
    target = game / str(relpath).replace("\\", "/")
    temp = target.with_name(target.name + ".emc-download")
    written = 0
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with _official_opener().open(url, timeout=timeout) as resp, temp.open("wb") as handle:
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                written += len(chunk)
        if expected_size and written != expected_size:
            temp.unlink()
            return {"ok": False,
                    "message": "%s 下载不完整（%d / %d B）" % (relpath, written, expected_size)}
        os.replace(temp, target)
    except Exception as exc:  # noqa: BLE001
        try:
            temp.unlink()
        except OSError:
            pass
        return {"ok": False, "message": "下载 %s 失败: %s" % (relpath, exc)}
    _log(log, "已从官方补回 %s（%d B）" % (relpath, written))
    return {"ok": True, "message": "已还原 %s（%d B）" % (relpath, written),
            "relative": relpath, "size": written, "path": str(target)}


def purge_legacy_backup(config: AppConfig, *, log: Log = None) -> dict[str, Any]:
    """删掉旧的本地备份副本（files 目录 + manifest.json）。

    用户 2026-12-04：「不必从游戏里面搬了，可以直接去掉备份文件夹」——
    官方 CDN 现在是唯一真源，本地副本既占空间又可能与新版本对不上。
    official.json **不动**（那是官方基线本身）。
    """
    root = base_dir(config)
    removed: list[str] = []
    try:
        files = files_dir(config)
        if files.is_dir():
            shutil.rmtree(files)
            removed.append(FILES_DIR_NAME)
        manifest = manifest_path(config)
        if manifest.is_file():
            manifest.unlink()
            removed.append(MANIFEST_NAME)
    except OSError as exc:
        return {"ok": False, "message": "清理旧备份失败: %s" % exc, "removed": removed}
    if removed:
        _log(log, "已清理旧的本地备份副本: " + "、".join(removed))
    return {"ok": True, "removed": removed,
            "message": ("已清理 " + "、".join(removed)) if removed else "没有旧的本地备份副本"}