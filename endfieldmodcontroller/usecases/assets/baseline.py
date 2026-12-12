# SPDX-License-Identifier: AGPL-3.0-only
"""随包组件的**基线规则**：与"实测可用基线"的差异、库存清单、给人看的一行式摘要。

判据一律用**文件大小 +（可选）sha256**，**不要**用崩溃日志里模块的 `size`
——那是 SizeOfImage（内存映像），2026-09-30 拿它当文件大小用，误判过一整轮。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...assets import constants as _kd
from ...messages import msg

from . import dlssnr as _dlssnr
from . import ports as _ports
from . import sources as _sources


def baseline_hint(name: str) -> str:
    """给"缺失/大小不符"补一句"这意味着什么、该怎么修"。

    2026-09-30 issue #3：用户 `runtime\\dlss5\\nvngx_dlssnr.dll` 被动过，自检只报
    "与基线不一致"，看不出后果与动作 —— 而面板那边其实已经在喊 NR 起不来。

    ⚠️ 判据用 `variant_from_name()` 而不是写死文件名：运行库现在有 `official` / `sf` /
    `rtx40` 三个变体（`nvngx_dlssnr.sf.dll` 等），提示不能只认不带后缀那个名字。
    """
    if _dlssnr.variant_from_name(name):
        return msg("assets.baseline_hint_dlssnr")
    return ""


def baseline_mismatches(ports: _ports.Ports, config: Any, *, check_hash: bool = False) -> list[dict[str, Any]]:
    """随包组件与「实测可用基线」的差异列表（供启动自检告警）。

    判据一律用**文件大小 +（可选）sha256**，**不要**用崩溃日志里模块的 `size`
    ——那是 SizeOfImage（内存映像），2026-09-30 我拿它当文件大小用，误判过一整轮。

    ⚠️⚠️ **DLSS5 运行库按"本机生效的那一份"判**（2026-10-05）：目标文件是**按显卡架构
    选出来的变体**，若拿固定条目去比，40/30/20 系机器上那份**正确的** `sf` 会被判成
    "偏离随包基线" ⇒ 触发 `repair_mismatched` 换回 `official` ⇒ 下次再被判不符 ⇒
    **每次启动来回替换 165 MB 的死循环**。所以：只校验与 `effective` 同名的那条，
    其余变体的源文件本来就不该出现在 `dlss5_dir`。
    """
    target_root = Path(config.dlss5_path)
    mismatches: list[dict[str, Any]] = []
    try:
        effective = _dlssnr.select_dlssnr_variant(ports, config).effective
    except Exception:  # noqa: BLE001 - 判据异常时退化成"不校验运行库"，也不误报
        effective = ""

    for group, _root, name, entry in _sources.manifest_entries(ports, config):
        install_as = str(entry.get("install_as") or name)
        if install_as == _kd.DLSSNR_TARGET:
            if _dlssnr.variant_from_name(name) != effective:
                continue
            path = target_root / install_as
        else:
            path = target_root / name
        expected = int(entry.get("size") or 0)
        want_sha = str(entry.get("sha256") or "")
        if not ports.files.is_file(path):
            mismatches.append({
                "name": name, "group": group, "kind": "missing",
                "expected": expected, "actual": 0,
                "message": msg("assets.baseline_missing", name=name,
                               expected=expected, hint=baseline_hint(name)),
            })
            continue
        actual = ports.files.size(path)
        if expected and actual != expected:
            mismatches.append({
                "name": name, "group": group, "kind": "size",
                "expected": expected, "actual": actual,
                "message": msg("assets.baseline_size_mismatch", name=name,
                               actual=actual, expected=expected,
                               hint=baseline_hint(name)),
            })
            continue
        if check_hash and want_sha and 0 < expected <= _kd.MAX_HASH_BYTES:
            got = ports.files.sha256(path)
            if got and got.lower() != want_sha.lower():
                mismatches.append({
                    "name": name, "group": group, "kind": "hash",
                    "expected": expected, "actual": actual,
                    "message": msg("assets.baseline_hash_mismatch", name=name),
                })

    feed = target_root / _kd.FEED_NAME
    if ports.files.is_file(feed):
        size = ports.files.size(feed)
        if size not in _kd.FEED_KNOWN_GOOD_SIZES:
            mismatches.append({
                "name": _kd.FEED_NAME, "group": "online", "kind": "size",
                "expected": _kd.FEED_BASELINE_SIZE, "actual": size,
                "message": msg("assets.feed_unknown_version",
                               feed=_kd.FEED_NAME, size=size,
                               baseline=_kd.FEED_BASELINE_SIZE),
            })
        elif check_hash and size == _kd.FEED_BASELINE_SIZE:
            got = ports.files.sha256(feed)
            if got and got.lower() != _kd.FEED_BASELINE_SHA256:
                mismatches.append({
                    "name": _kd.FEED_NAME, "group": "online", "kind": "hash",
                    "expected": _kd.FEED_BASELINE_SIZE, "actual": size,
                    "message": msg("assets.feed_hash_mismatch", feed=_kd.FEED_NAME),
                })
    return mismatches


def baseline_summary(ports: _ports.Ports, config: Any, *, check_hash: bool = False) -> dict[str, Any]:
    """给自检 / 界面用的一行式摘要。"""
    mismatches = baseline_mismatches(ports, config, check_hash=check_hash)
    total = len(_sources.manifest_entries(ports, config)) + 1      # +1 = dlss5-feed.addon64
    return {
        "ok": not mismatches,
        "total": total,
        "mismatches": mismatches,
        "detail": "；".join(item["message"] for item in mismatches),
    }


def runtime_inventory(ports: _ports.Ports, config: Any, *, with_hash: bool = True) -> list[dict[str, Any]]:
    """**运行时组件清单**：文件名 / 字节 / sha256 / 与随包基线是否一致。

    给崩溃包与诊断包用（用户 2026-10-01 要求「一次抓全」）。2026-10-02 的现场里正是
    因为它缺失，才回答不了"崩溃那一刻装的是哪一版组件" —— 用户把 runtime 删掉重下之后，
    旧现场连清单都不剩，崩因只能停在"配套损坏"这个类别上。
    """
    root = Path(config.dlss5_path)
    if not ports.files.is_dir(root):
        return []
    baseline = {item["name"]: item for item in baseline_mismatches(ports, config, check_hash=with_hash)}
    rows: list[dict[str, Any]] = []
    for path in sorted(ports.files.iterdir(root)):
        path = Path(path)
        if not ports.files.is_file(path):
            continue
        size = ports.files.size(path)
        row: dict[str, Any] = {"name": path.name, "size": size}
        if with_hash and size <= _kd.INVENTORY_HASH_LIMIT:
            try:
                row["sha256"] = ports.files.sha256(path)
            except OSError:
                row["sha256"] = ""
        bad = baseline.get(path.name)
        row["baseline"] = "ok" if bad is None else f"{bad['kind']}(基线 {bad['expected']:,})"
        rows.append(row)
    return rows


def inventory_text(ports: _ports.Ports, config: Any, *, with_hash: bool = True) -> str:
    """把运行时清单渲染成一段可直接塞进崩溃包 / 诊断包的文本。"""
    rows = runtime_inventory(ports, config, with_hash=with_hash)
    if not rows:
        return msg("assets.dlss5_dir_missing")
    lines = [f"runtime\\dlss5 共 {len(rows)} 个文件（OK=与随包基线一致，!!=偏离基线）", ""]
    for row in rows:
        mark = "OK" if row.get("baseline") == "ok" else "!!"
        sha = str(row.get("sha256") or "")[:16]
        lines.append(
            f"{mark}  {row['size']:>13,} B  {sha:<16}  {row['name']}   [{row.get('baseline')}]"
        )
    return "\n".join(lines)
