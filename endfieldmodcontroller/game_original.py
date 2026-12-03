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
    """给 UI / 诊断包看的一眼状态。"""
    game = game_dir(config)
    manifest = read_manifest(config)
    official = read_official(config)
    result: dict[str, Any] = {
        "ok": True,
        "base_dir": str(base_dir(config)),
        "game_dir": str(game) if game else "",
        "has_baseline": bool(manifest),
        "captured_at": int((manifest or {}).get("captured_at") or 0),
        "anchors": (manifest or {}).get("anchors") or {},
        "current_anchors": anchors(game),
        "official": {
            "present": bool(official),
            "source": (official or {}).get("source") or "none",
            "files": len((official or {}).get("files") or []),
        },
        "files": [],
        "bytes": 0,
    }
    total = 0
    for entry in (manifest or {}).get("files") or []:
        path = files_dir(config) / str(entry.get("relative") or "")
        try:
            total += path.stat().st_size
        except OSError:
            pass
        item = {"relative": entry.get("relative"), "size": int(entry.get("size") or 0),
                "sha256": entry.get("sha256") or "", "mtime": entry.get("mtime") or 0,
                "backup_exists": path.is_file()}
        if game is not None and entry.get("relative"):
            item.update(_classify(config, game, entry, official))
        result["files"].append(item)
    result["bytes"] = total
    if not manifest:
        result["message"] = "还没有原版基线（点「备份游戏原版系统模块」）"
    elif any(item.get("status") == "proxy" for item in result["files"]):
        result["message"] = "游戏目录里的系统模块现在是 loader proxy，不是原版"
    elif any(item.get("status") == "different" for item in result["files"]):
        result["message"] = "游戏目录里的文件与基线不一致"
    else:
        result["message"] = "基线与游戏目录一致"
    return result


def preflight(config: AppConfig, *, log: Log = None) -> dict[str, Any]:
    """一键启动前的核对（**只报与刷新基线，不改游戏目录里的任何文件**）。

    判定表（与计划书 §4.C 一致）：
      * 没有游戏目录 → `no_game_dir`
      * 没有基线 + 当前不是 proxy → 采集（`captured`）
      * 没有基线 + 当前是 proxy → `no_trusted_baseline`（不采集）
      * 有基线 + 任一受管文件是 proxy → `hijacked`（**不刷新**）
      * 有基线 + 锚点变了 + 无 proxy → 刷新（`refreshed`）
      * 有基线 + 锚点没变 + 某文件与基线不同 → `modified`（不刷新，避免把用户改动收编）
      * 其它 → `ok`
    """
    game = game_dir(config)
    if game is None:
        return {"ok": False, "state": "no_game_dir", "message": "没有找到游戏目录", "files": []}

    official = read_official(config)
    manifest = read_manifest(config)
    current = anchors(game)

    if manifest is None:
        proxy_hits = [name for name in managed_modules(config)
                      if looks_like_our_proxy(config, game / name)]
        if proxy_hits:
            message = ("游戏目录里的 " + "、".join(proxy_hits) + " 是 loader proxy，"
                       "没有可信的原版基线可采。先把它们换回游戏自带那份"
                       "（官方启动器的「校验 / 修复游戏文件」），再备份基线。")
            _log(log, "WARN " + message)
            return {"ok": False, "state": "no_trusted_baseline", "message": message,
                    "files": [], "anchors": current}
        captured = capture(config, reason="first_run", log=log)
        captured["anchors"] = current
        return captured

    files = [_classify(config, game, entry, official) for entry in manifest.get("files") or []]
    proxy_hits = [item["relative"] for item in files if item.get("status") == "proxy"]
    if proxy_hits:
        message = ("游戏目录里的 " + "、".join(proxy_hits) + " 现在是 loader proxy（不是原版）。"
                   "原版可能已经被覆盖：不要点「还原游戏本体」，先用官方启动器的"
                   "「校验 / 修复游戏文件」把这两份换回来，再点「备份游戏原版系统模块」。")
        _log(log, "WARN " + message)
        return {"ok": False, "state": "hijacked", "message": message,
                "files": files, "anchors": current}

    if _anchors_equal((manifest.get("anchors") or {}), current):
        if any(item.get("status") == "different" for item in files):
            message = "游戏目录里的系统模块与基线不一致（锚点未变，可能是手工改过）——基线保持不动"
            _log(log, "WARN " + message)
            return {"ok": False, "state": "modified", "message": message,
                    "files": files, "anchors": current}
        return {"ok": True, "state": "ok", "message": "原版基线与游戏目录一致",
                "files": files, "anchors": current}

    # 锚点变了 ⇒ 游戏更新过 ⇒ 用当前文件刷新基线（此时已确认没有 proxy）
    refreshed = capture(config, reason="game_update", log=log)
    refreshed["previous_anchors"] = manifest.get("anchors") or {}
    refreshed["anchors"] = current
    if refreshed.get("ok"):
        refreshed["state"] = "refreshed"
        refreshed["message"] = "游戏更新过 —— 已用当前文件刷新原版基线"
        _log(log, "原版基线：检测到游戏更新，已刷新基线")
    else:
        refreshed["state"] = "refresh_failed"
    return refreshed


def restore_module(config: AppConfig, name: str, *, log: Log = None) -> dict[str, Any]:
    """用**可信基线**把某个受管文件放回游戏目录。

    可信 = 基线里确实有这一项 **且** `files\\<name>` 的 sha256 与清单一致。
    不可信时**什么都不做**（绝不拿 System32 版或 proxy 冒充原版）。
    """
    game = game_dir(config)
    if game is None:
        return {"ok": False, "message": "没有找到游戏目录"}
    manifest = read_manifest(config)
    if not manifest:
        return {"ok": False, "message": "没有原版基线 —— 先用官方启动器「校验 / 修复游戏文件」，再备份基线"}
    entry = next((item for item in manifest.get("files") or []
                  if str(item.get("relative") or "").lower() == name.lower()), None)
    if entry is None:
        return {"ok": False, "message": f"基线里没有 {name}（它可能是用户没备份过的模块）"}
    source = _file_entry(config, entry)
    if not source.is_file():
        return {"ok": False, "message": f"基线里的 {name} 副本不见了（删过？）"}
    digest = _sha256(source)
    if not digest or digest != entry.get("sha256"):
        return {"ok": False, "message": f"基线里的 {name} 与其清单指纹对不上，拒绝还原（基线可能被改过）"}
    target = game / name
    try:
        fsutil.write_bytes_atomic(target, source.read_bytes())
    except OSError as exc:
        return {"ok": False, "message": f"还原 {name} 失败（文件被占用？）: {exc}"}
    _log(log, f"已用基线还原 {name}（{target.stat().st_size:,} B）")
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
    return {"ok": True, "message": f"已还原 {name}", "path": str(target),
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
