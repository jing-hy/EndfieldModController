# SPDX-License-Identifier: AGPL-3.0-only
r"""Mod 冲突汇总：**按实际覆盖的游戏资源标识**判定，而不是按名字猜。

判据分两层：

① **精确层**：解析每个 Mod 的 ini，比较它实际覆盖的资源标识
   （`TextureOverride_<hash>_<部位>` / 行内 `hash=` / EFMI 的 `object_guid`）——相交即为真冲突；
② **角色层**：用 core 的角色别名表从目录名推断角色，同角色多个给出提示
   （同角色未必冲突，所以只提示不阻断）。

另外任何**不带 `MC_` 前缀**的目录都视为"控制器不知道的手动 Mod"并报出。
用户 2026-10-02：「报了独享标识可能冲突的，**只要能进，都记忆不再报**」——
所以"已经实测跑通过"的组合会由 `crashwatch` 过滤掉（那条静态推测已被实测否掉）。
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any, Callable

from ...selfcheck.constants import _RES_ID_PATTERNS, MOD_CONFLICT_IGNORE_NAMES
from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def resource_ids(ports: _ports.Ports, mod_dir: Path, limit_files: int = 40) -> set[str]:
    r"""提取一个 Mod 实际覆盖的游戏资源标识。

    终末地 Mod 的 ini 有几种写法（实测）：
      * `[TextureOverride_723fa5f9_别礼纱_VertexLimitRaise]` —— 节名里带 hash
      * `[TextureOverridehairib]` + 下一行 `hash = c88d3e16` —— 行内 hash
      * EFMI ALPHA-1 格式：`global $object_guid = 204102` —— 对象 id
    这些标识比"角色名"精确：两个 Mod 撞上同一批标识就一定会互相覆盖。
    返回带类型前缀的集合（`h:` 资源 hash / `g:` 对象 id / `v:` 顶点数）。
    """
    files = ports.files
    found: set[str] = set()
    try:
        inis = files.rglob_files(mod_dir, "*.ini")[:limit_files]
    except OSError:
        return found
    for ini in inis:
        try:
            text = files.read_text(ini, encoding="utf-8", errors="replace")
        except OSError:
            continue
        for idx, pattern in enumerate(_RES_ID_PATTERNS):
            prefix = ("h:", "h:", "g:", "v:")[idx]
            for m in pattern.finditer(text):
                found.add(prefix + m.group(1).lower())
    return found


def conflict_summary(ports: _ports.Ports, config: Any, mods_dir: Path,
                     names: list[str]) -> list[dict[str, Any]]:
    r"""按「实际覆盖的资源标识相交」判定冲突。

    注意：很多 Mod 会同时 override 一批**公共资源**（实测有 4 个 hash 被 5 个以上
    Mod 共用），直接用交集会大量误报。所以先统计频率，把"被本组里超过 1/3 的 Mod
    覆盖"的标识当作公共资源排除，只看**两个 Mod 独享**的低频标识 —— 那才是真冲突。

    **返回结构化冲突组**（2026-10-01 改）：不再只是给人看的字符串 —— 前端要
    「每组冲突一个下拉框、让用户挑保留哪个」（用户要求"一键关闭其中一个（自行选择）…
    在冲突的中间下拉框选择要保留的，每组冲突单独下拉框"），所以这里给出
    `[{"names": [a, b], "shared": [...], "text": "「a」与「b」覆盖同一批资源（…）"}]`。
    """
    groups: list[dict[str, Any]] = []
    ids: dict[str, set[str]] = {name: resource_ids(ports, mods_dir / name) for name in names}
    freq: Counter[str] = Counter()
    for values in ids.values():
        freq.update(values)
    threshold = 2   # 只被"这两个 Mod"覆盖的标识才算独享；被 3 个以上 Mod 共用的都是公共资源
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            # 单个标识相交可能是巧合，要求至少 2 个独享标识同时相交
            shared = {x for x in (ids[a] & ids[b]) if freq[x] <= threshold}
            if len(shared) >= 2:
                ordered = sorted(shared)
                sample = ", ".join(ordered[:3])
                groups.append({
                    "names": [a, b],
                    "shared": ordered,
                    "text": f"「{a}」与「{b}」覆盖同一批资源（{len(ordered)} 个独享标识: {sample}…）",
                })
    return groups


def check_mod_conflicts(ports: _ports.Ports, config: Any, report: Report,
                        log: Callable[[str], None] | None = None) -> None:
    r"""检测 EFMI\Mods 里的 Mod 冲突。"""
    files = ports.files
    components = ports.components
    mods_dir = config.staging_mods_path
    if not files.is_dir(mods_dir):
        report.add("mod_conflicts", True, "Mods 目录不存在（跳过）")
        return
    ignore_prefix = ("MC_Controller", "MC_Probe", "MC__deps")
    ignore_names = MOD_CONFLICT_IGNORE_NAMES
    try:
        children = files.list_dir(mods_dir)
    except OSError as exc:
        report.add("mod_conflicts", False, f"读取 Mods 失败: {exc}", manual=True)
        return

    staged: list[str] = []
    manual: list[str] = []
    for child in children:
        if not child.is_dir() or child.name in ignore_names or child.name.startswith(ignore_prefix):
            continue
        (staged if child.name.startswith("MC_") else manual).append(child.name)

    groups = conflict_summary(ports, config, mods_dir, staged)
    # **已经实测跑通过的组合：它们之间的"独享标识相交"不再报**（用户 2026-10-02 原话：
    #   「报了独享标识可能冲突的，**只要能进，都记忆不再报**」）。
    #   静态推测本来就只说"可能冲突"；用户带着这套进得去游戏，那条就等于被实测否掉了 ——
    #   继续报只会让人白折腾（2026-10-02 外部反馈里"湿润效果修复 vs 各皮肤"那 12 条就是这么来的：
    #   湿润效果修复是通用效果前置包，它跟每个皮肤都有交集是**设计使然**，不是两个 Mod 抢资源）。
    proven_ignored = 0
    try:
        kept_groups: list[dict[str, Any]] = []
        for item in groups:
            names = [str(x) for x in (item.get("names") or [])]
            if len(names) == 2 and components.conflict_pair_proven(config, names[0], names[1]):
                proven_ignored += 1
                continue
            kept_groups.append(item)
        groups = kept_groups
    except Exception:  # noqa: BLE001 —— 过滤失败就当没过滤，别把整项自检弄挂
        proven_ignored = 0
    problems: list[str] = [str(item.get("text") or "") for item in groups]

    # 角色层：用 core 的别名解析（比 MC_ 前缀可靠）
    try:
        by_char: dict[str, list[str]] = {}
        for name in staged:
            kind, group = components.infer_kind_and_group([name], {})
            if kind == "character" and group:
                by_char.setdefault(group, []).append(name)
        for char, group_names in sorted(by_char.items()):
            if len(group_names) > 1:
                already = any(all(n in str(p) for n in group_names) for p in problems)
                if not already:
                    problems.append(f"角色「{char}」有 {len(group_names)} 个 Mod: {', '.join(group_names)}")
    except Exception:  # noqa: BLE001
        pass

    if manual:
        shown = ", ".join(manual[:4]) + ("…" if len(manual) > 4 else "")
        problems.append(f"Mods 里有 {len(manual)} 个非控制器生成的目录（手动放的）: {shown}")

    # **把结构化冲突组补上库内 mod id**（2026-10-01）：前端「选择要保留的 Mod」弹窗
    # 要按 mod id 取消勾选。staging 目录名 = `MC_{safe_name(group)}_{safe_name(name)}`，
    # 所以扫一遍库、按同一公式重建名字就能精确反查（不靠猜、不比字符串相似度）。
    if groups:
        try:
            index = {
                f"MC_{components.safe_name(mod.group)}_{components.safe_name(mod.name)}": mod
                for mod in components.scan_library(config)
            }
        except Exception:  # noqa: BLE001
            index = {}
        for group in groups:
            entries = []
            for name in group.get("names") or []:
                found = index.get(name)
                entries.append({"name": name, "id": str(getattr(found, "id", "") or "")})
            group["mods"] = entries
            # resolvable = 每个 Mod 都能在库里定位到 id（定位不到就只能提示、不能自动处理）
            group["resolvable"] = all(entry["id"] for entry in entries)

    detail = "；".join(problems)
    # 留痕：崩溃监视要用它判断"这次崩溃是不是 Mod 冲突造成的" —— 是的话弹窗要走
    # 另一套文案与按钮（用户 2026-09-30 要求「确定是 mod 冲突要区别于其他崩溃情况」）。
    try:
        ports.observe.record_mod_conflicts(config, ok=not problems, detail=detail,
                                           conflicts=problems, groups=groups, mods=staged)
    except Exception:  # noqa: BLE001
        pass

    if problems:
        extra = f"（另有 {proven_ignored} 条『独享标识相交』以前跑通过、已忽略）" if proven_ignored else ""
        report.add("mod_conflicts", False, detail + extra, manual=True)
        report.action("检测到 Mods 冲突（见上），请在 Mod 库页重新「生成控制器」清理")
    else:
        note = (f"（另有 {proven_ignored} 条『独享标识相交』以前跑通过、已忽略）"
                if proven_ignored else "")
        report.add("mod_conflicts", True, f"{len(staged)} 个 staging Mod，按资源 hash 比对无冲突{note}")
