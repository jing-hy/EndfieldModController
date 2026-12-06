# SPDX-License-Identifier: AGPL-3.0-only
"""发版前联网核对「官方候选文件清单」是否仍与官方 CDN 一致（用户 2026-12-06 要求）。

背景：`endfieldmodcontroller/game_original.py` 的 `CANDIDATE_FILES` 决定了一键启动前
净化 / 官方文件修复**认哪些位置是原版**（例如 `CefView/d3dcompiler_47.dll`）。它和
`component_versions.json` 是同一类"随包快照"：运行时只读、绝不联网，所以**发版是它
唯一的刷新时机**。官方一旦新增/删除文件或换版本，过期清单会直接造成两种故障：
  * 把官方原版判成第三方移走 → 补回 → 再移走（2026-12-06 实测的一键启动死循环）；
  * 该补的官方文件不在清单里 → 永远补不回来。

做法：拉官方接口拿单文件下载基址 → 对每个候选发 HEAD 问「存不存在、多大」→ 与随包
快照 `endfieldmodcontroller/official_candidates.json` 逐项比对：
  * 一致      → ✓
  * 快照缺项  → ⚠；官方新增/删除了文件，清单该更新
  * 大小不符  → ⚠；官方换版了，清单该更新
  * 探测失败  → ？ 网络/限流，**不算**清单过期（不误报）

用法：
    python scripts/check_official_candidates.py            # 只检查，永远 return 0
    python scripts/check_official_candidates.py --strict    # 不一致时 return 1（发版流程用）
    python scripts/check_official_candidates.py --update    # 把当前官方结果写回快照
    python scripts/check_official_candidates.py --skip      # 明确跳过（离线构建）
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from endfieldmodcontroller import game_original  # noqa: E402
from endfieldmodcontroller.config import AppConfig  # noqa: E402


def _fix_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


def _norm(relative: str) -> str:
    return str(relative or "").replace(chr(92), "/").strip("/").lower()


def fetch_official_readonly(timeout: int = 30) -> dict[str, Any]:
    """只读拉官方版本信息（**不写 official.json**，发版机不该被顺手改数据根）。"""
    query = urllib.parse.urlencode({
        "appcode": game_original.OFFICIAL_APPCODE,
        "channel": game_original.OFFICIAL_CHANNEL,
        "sub_channel": game_original.OFFICIAL_SUB_CHANNEL,
        "version": "",
    })
    url = game_original.OFFICIAL_BASE + "/api/game/get_latest?" + query
    try:
        with game_original._official_opener().open(url, timeout=timeout) as resp:
            payload = resp.read()
    except Exception as exc:  # noqa: BLE001 —— 断网/DNS 失败都要如实报
        return {"ok": False, "message": "请求官方接口失败: %s" % exc}
    try:
        data = json.loads(payload.decode("utf-8"))
    except ValueError:
        return {"ok": False, "message": "官方接口返回的不是 JSON"}
    if not isinstance(data, dict):
        return {"ok": False, "message": "官方接口返回的不是对象"}
    pkg = data.get("pkg") or {}
    file_path = str(pkg.get("file_path") or "")
    if not file_path:
        return {"ok": False, "message": "官方响应里没有 file_path（拿不到单文件下载基址）"}
    return {
        "ok": True,
        "official": {
            "file_path": file_path,
            "version": str(data.get("version") or pkg.get("version") or ""),
            "game_files_md5": str(pkg.get("game_files_md5") or "").lower(),
        },
    }


def probe_all(official: dict[str, Any], candidates: list[str],
              timeout: int = 30) -> dict[str, dict[str, Any]]:
    """对每个候选发一次 HEAD（8 路并发；并发库出问题就退回串行）。"""
    def _one(rel: str) -> tuple[str, dict[str, Any]]:
        return rel, game_original.official_probe(
            game_original.official_file_url(official, rel), timeout=timeout)

    probes: dict[str, dict[str, Any]] = {}
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for rel, result in pool.map(_one, candidates):
                probes[rel] = result
    except Exception:  # noqa: BLE001
        for rel in candidates:
            probes[rel] = _one(rel)[1]
    return probes


def snapshot_index(snapshot: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not snapshot:
        return {}
    return {_norm(item.get("relative")): item for item in snapshot.get("files") or []}


def build_snapshot(official: dict[str, Any], probes: dict[str, dict[str, Any]],
                   candidates: list[str]) -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    for rel in candidates:
        probe = probes.get(rel) or {}
        if probe.get("state") == "ok":
            files.append({"relative": rel, "exists": True, "size": int(probe.get("size") or 0)})
        elif probe.get("state") == "not_found":
            files.append({"relative": rel, "exists": False, "size": 0})
        # 探测失败的项不写进快照：留着上一次的结论（或干脆没有记录），
        # 免得"网络抖一下"就把快照里的官方大小抹成 0。
    return {
        "schema": 1,
        "official_version": str(official.get("version") or ""),
        "game_files_md5": str(official.get("game_files_md5") or ""),
        "generated_at": int(time.time()),
        "source": "official_api",
        "note": "由 scripts/check_official_candidates.py --update 生成；发版前 --strict 会重新联网核对。",
        "files": files,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="发版前核对官方候选文件清单")
    parser.add_argument("--strict", action="store_true", help="不一致时 return 1")
    parser.add_argument("--update", action="store_true", help="把当前官方结果写回快照")
    parser.add_argument("--skip", action="store_true", help="明确跳过（离线构建）")
    args = parser.parse_args(argv)
    _fix_console()
    if args.skip:
        print("[官方候选清单] 已按 --skip 跳过核对")
        return 0

    print("[官方候选清单] 联网核对官方 CDN …", flush=True)
    got = fetch_official_readonly()
    if not got.get("ok"):
        print("  ？ " + str(got.get("message") or "拿不到官方基线")
              + "（网络问题**不算**清单过期，不阻断发版）")
        return 0
    official = got["official"]
    candidates = list(game_original.candidate_files(AppConfig()))
    probes = probe_all(official, candidates)
    snapshot = game_original.read_candidate_snapshot()
    recorded = snapshot_index(snapshot)

    stale: list[str] = []
    unknown: list[str] = []
    for rel in candidates:
        probe = probes.get(rel) or {}
        state = probe.get("state") or ""
        if state == "ok":
            official_exists, official_size = True, int(probe.get("size") or 0)
        elif state == "not_found":
            official_exists, official_size = False, 0
        else:
            unknown.append(rel)
            print("  ？ %s: 探测失败（%s）" % (rel, probe.get("message") or state or "未知"),
                  flush=True)
            continue
        old = recorded.get(_norm(rel))
        if old is None:
            stale.append(rel)
            print("  ⚠ %s: 快照里没有这一项（官方: %s）"
                  % (rel, ("存在 %s B" % format(official_size, ",")) if official_exists
                     else "不存在"), flush=True)
            continue
        old_exists = bool(old.get("exists"))
        old_size = int(old.get("size") or 0)
        if old_exists != official_exists or old_size != official_size:
            stale.append(rel)
            print("  ⚠ %s: 官方 %s / 快照 %s"
                  % (rel,
                     ("存在 %s B" % format(official_size, ",")) if official_exists else "不存在",
                     ("存在 %s B" % format(old_size, ",")) if old_exists else "不存在"),
                  flush=True)
            continue
        print("  ✓ %s: %s" % (rel,
                              ("存在 %s B" % format(official_size, ",")) if official_exists
                              else "官方没有"), flush=True)

    if args.update:
        payload = build_snapshot(official, probes, candidates)
        target = game_original.candidate_snapshot_path()
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + chr(10),
                          encoding="utf-8", newline=chr(10))
        print("已写回快照：%s（官方版本 %s，%d 项）"
              % (target, official.get("version") or "?", len(payload["files"])))
        return 0

    if unknown:
        print("？ %d 项探测失败（网络问题，不计为清单过期）" % len(unknown))
    if stale:
        print("⚠ 官方候选清单过期：%d 项与官方对不上。" % len(stale)
              + "跑 `python scripts/check_official_candidates.py --update` 更新快照后重跑本脚本"
              + "（清单决定净化认哪些位置是原版，过期会让一键启动反复补文件）。")
        return 1 if args.strict else 0
    print("✓ 官方候选清单与官方 CDN 一致（%d 项）" % len(candidates))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
