# SPDX-License-Identifier: AGPL-3.0-only
"""官方清单：导入、索引、覆盖度、逐文件比对、拉取最新版本。

⚠️ **拿不到官方数据时状态是 `official_unknown`，任何调用方都不得据此判定"通过"**。
这条是 2026-12-04 用户拍板的口径：宁可说"不知道"，也不许把"没数据"当成"没问题"。

拉取（`fetch_official`）是这一层**唯一联网**的入口，且只由设置页那个「获取官方基线」
按钮 / 修复计划在缺数据时触发 —— 启动前的只读核对（`preflight`）绝不走它。
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from ...baseline import constants as _constants
from ...config import AppConfig
from ...messages import msg

from . import anchors as _anchors
from . import paths as _paths
from . import ports as _ports

#: 日志回调：与既有模块的 `log=` 约定一致。
Log = Callable[[str], None] | None


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


def read_official(ports: _ports.Ports, config: AppConfig) -> dict[str, Any] | None:
    """读外部导入的官方清单（`official.json`）。不存在返回 None。"""
    path = _paths.official_path(config)
    if not ports.files.is_file(path):
        return None
    data = ports.files.read_json(path)
    if not isinstance(data, dict):
        return None
    if not (data.get("files") or data.get("anchors")):
        return None
    return data


def _norm_rel(path: str) -> str:
    return str(path or "").replace("\\", "/").strip("/").lower()


def official_index(official: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """`{相对路径(小写, 正斜杠): {md5, sha256, size}}` —— 防止子目录同名文件覆盖根目录条目。"""
    index: dict[str, dict[str, Any]] = {}
    if not official:
        return index
    for item in official.get("files") or []:
        if not isinstance(item, dict):
            continue
        rel = _norm_rel(str(item.get("path") or item.get("relative") or ""))
        if not rel:
            continue
        index[rel] = {
            "md5": str(item.get("md5") or "").lower(),
            "sha256": str(item.get("sha256") or "").lower(),
            "size": int(item.get("size") or 0),
        }
    return index


def official_coverage(official: dict[str, Any] | None, entries: list[dict[str, Any]]) -> int:
    """基线里有几项在官方清单里也认得（用来提示"这份官方清单覆盖了多少"）。"""
    index = official_index(official)
    return sum(1 for entry in entries if _norm_rel(str(entry.get("relative") or "")) in index)


def compare_official(ports: _ports.Ports, relpath: str, path: Path | None,
                     official: dict[str, Any] | None) -> dict[str, Any]:
    """逐文件与官方比对：ok / mismatch / not_covered / official_unknown。"""
    if not official:
        return {"status": "official_unknown"}
    index = official_index(official)
    expected = index.get(_norm_rel(relpath))
    if not expected:
        return {"status": "not_covered"}
    if path is None or not ports.files.is_file(path):
        return {"status": "mismatch", "detail": msg("baseline.file_missing")}
    if expected.get("size") and ports.files.stat_size(path) != expected["size"]:
        return {"status": "mismatch",
                "detail": msg("baseline.size_mismatch",
                              actual_size=f"{ports.files.stat_size(path):,}",
                              official_size=f"{expected['size']:,}")}
    if expected.get("md5"):
        if _anchors.md5(ports, path) != expected["md5"]:
            return {"status": "mismatch", "detail": msg("baseline.md5_mismatch")}
    elif expected.get("sha256"):
        if _anchors.sha256(ports, path).lower() != expected["sha256"]:
            return {"status": "mismatch", "detail": msg("baseline.sha256_mismatch")}
    return {"status": "ok"}


def import_official(ports: _ports.Ports, config: AppConfig, path: str | Path) -> dict[str, Any]:
    """导入一份官方清单 JSON（抓包得到的 `latest_games` / 官方 verify 清单都可以）。

    只校验**结构**，不联网、不解密本地那两个加密文件。字段约定见模块 docstring。
    """
    source = Path(path)
    if not ports.files.is_file(source):
        return {"ok": False, "message": msg("baseline.file_missing_path", path=source)}
    try:
        data = json.loads(ports.files.read_text_tolerant(source))
    except (OSError, ValueError) as exc:
        return {"ok": False, "message": msg("baseline.read_error", error=exc)}
    if not isinstance(data, dict):
        return {"ok": False, "message": msg("baseline.not_json_object")}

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
                "message": msg("baseline.no_useful_fields")}

    try:
        ports.files.mkdir(_paths.base_dir(config))
        ports.files.write_json(_paths.official_path(config), payload)
    except OSError as exc:
        return {"ok": False, "message": msg("baseline.official_write_failed", error=exc)}
    return {"ok": True, "message": msg("baseline.official_imported", count=len(files_in)),
            "files": len(files_in), "anchors": bool(payload.get("anchors"))}


def fetch_official(ports: _ports.Ports, config: AppConfig, *,
                   timeout: int = _constants.OFFICIAL_TIMEOUT,
                   log: Log = None) -> dict[str, Any]:
    """从官方接口拉最新版本信息，写 official.json（**不需要登录**，实测免鉴权）。

    参数：appcode=6LL0KJuqHBVz33WK & channel=1 & sub_channel=1 & version=<本地版本>。
    本地版本取自已有的 official.json；没有就传空串（服务端按"未知版本"返回当前最新）。
    """
    previous = read_official(ports, config) or {}
    version = str((previous.get("anchors") or {}).get("version") or previous.get("version") or "")
    got = ports.upstream.fetch_latest(version, timeout=timeout)
    if not got.get("ok"):
        return {"ok": False, "state": got.get("state") or "network_error",
                "message": got.get("message") or msg("baseline.api_request_failed")}

    data = got.get("data") or {}
    pkg = data.get("pkg") or {}
    game_md5 = str(pkg.get("game_files_md5") or "").lower()
    file_path = str(pkg.get("file_path") or "")
    if not file_path:
        return {"ok": False, "state": "no_file_path",
                "message": msg("baseline.no_file_path")}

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
        ports.files.mkdir(_paths.base_dir(config))
        ports.files.write_json(_paths.official_path(config), record)
    except OSError as exc:
        return {"ok": False, "state": "write_failed",
                "message": msg("baseline.official_write_failed", error=exc)}

    _log(log, "官方基线：版本 %s，game_files_md5 %s…" % (official_version, game_md5[:8]))
    return {"ok": True, "state": "fetched", "version": official_version,
            "game_files_md5": game_md5, "total_size": record["total_size"],
            "message": msg("baseline.official_fetched", version=official_version)}
