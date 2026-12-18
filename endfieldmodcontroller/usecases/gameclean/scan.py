# SPDX-License-Identifier: AGPL-3.0-only
"""审计：读游戏目录，列清**哪些东西不属于它**（只读，一个字节都不动）。

编排在这里、判据在 `rules.py`、事实经端口取：

* 扫哪几处、按什么顺序扫、哪条要算哈希 —— 本文件；
* "这条到底算不算第三方" —— `rules.loader_proxy_verdict` 等纯函数；
* 目录在哪、注入物长什么样 —— `ports.layout`（判定本来就归 ReShade 卡）。

`injection_snapshot()` 是同一个审计的**轻量版**：只回答"在不在"、不算哈希，
给"净化后按开关铺回了哪些"做前后差集用。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...gameclean.constants import (
    CATEGORY_LABELS,
    DLSS5_ONLY_LIBS,
    EFF_BACKUP_BASES,
    EFF_DATA_PATHS,
    EFF_USER_DATA_PATHS,
    NEW_NVNGX_SIZES,
    PLUGIN_DATA_DIRS,
    POSER_DATA_PATHS,
    POSER_USER_DATA_PATHS,
    RESHADE_MARKERS,
)
from ...messages import msg
from . import paths as _paths
from . import rules as _rules
from .models import Finding
from .ports import Logger, Ports


def _log(log: Logger, message: str) -> None:
    if log:
        log(message)


def _sha(ports: Ports, path: Path) -> str:
    return ports.files.sha256(path)


def _snapshot_entry(ports: Ports, relative: str) -> dict[str, Any] | None:
    """随包快照里这个位置的结论；**快照坏了就当没记录**（退回只按基线的判定）。"""
    try:
        return ports.baseline.candidate_snapshot_entry(relative)
    except Exception:  # noqa: BLE001
        return None


def baseline_entry(ports: Ports, config: Any, relative: str) -> dict[str, Any] | None:
    """基线里**这个相对路径**的条目（没有 = 基线没记录过它）。

    ⚠️ 必须按**完整相对路径**比（2026-12-06 实测）：原来的比对只比文件名，
    于是 `CefView/d3dcompiler_47.dll` 永远匹配不到基线条目 ⇒ 官方原版每轮都被当第三方
    移走，前端又自动从官方 CDN 补回 —— 一键启动陷入"移走 → 补回 → 再移走"的死循环。
    """
    try:
        manifest = ports.baseline.manifest(config)
        if not manifest:
            return None
        target = _paths.normalize_relative(relative)
        return next((item for item in manifest.get("files") or []
                     if _paths.normalize_relative(str(item.get("relative") or "")) == target), None)
    except Exception:  # noqa: BLE001 —— 读不到基线就按"没记录"处理
        return None


def matches_baseline(ports: Ports, config: Any, path: Path, relative: str) -> bool:
    """这个文件的内容是不是**基线里记的那份原版**？（sha256 一致才算）

    为什么需要它（2026-12-04 实测）：`is_third_party_proxy()` 里有一条判据是
    "与 System32 的同名文件不同 ⇒ 被顶替"，而**游戏自带的 d3dcompiler_47.dll 本来**
    就与 System32 不同（游戏 4,524,496 B / System32 4,669,440 B）⇒ 原版被**误判成**
    第三方 proxy，每次一键启动都"备份并移走 + 从基线还原"一遍：内容没变，但改了
    mtime、多出一份无意义备份，日志还写着"移走第三方注入"，把人往错方向带。
    基线是原版的单一真源：与它逐字节一致就不是第三方。
    """
    entry = baseline_entry(ports, config, relative)
    recorded = str((entry or {}).get("sha256") or "")
    return bool(recorded) and _sha(ports, path) == recorded


# ────────────────────────── 逐类扫描 ──────────────────────────


def _loader_proxies(ports: Ports, config: Any, game_dir: Path, log: Logger) -> list[Finding]:
    """① 加载器 proxy（**含可执行文件的子目录也要扫**，2026-10-09）。

    子目录同样是有效的劫持位：`AntiCheatExpert` 之类目录里会躺着整套 ReShade，
    只扫根目录会整体漏掉。
    """
    found: list[Finding] = []
    layout = ports.layout
    for root in layout.scan_roots(game_dir):
        for name in layout.loader_proxy_modules():
            path = root / name
            if not ports.files.is_file(path):
                continue
            # 2026-10-01：判据从"内容像 loader proxy（sbm / poser 标记）"放宽为
            # `is_third_party_proxy()` —— 内容标记、**OptiScaler 特征**、或"与 System32
            # 原版不同（被顶替）"三条任一命中即算第三方。用户要求「**一键还原游戏本体要
            # 全部移走**」：原先 OptiScaler 的 `winhttp.dll` 既不在名单、内容也没有我们的
            # 标记 → **整体漏判**，用户以为还原干净了、其实注入链还挂在那儿。
            origin = layout.proxy_origin(path)
            if not origin:
                continue
            relative = _paths.relative_label(game_dir, path)
            # ★ 2026-12-06：先看**随包官方快照**（不联网）：官方说有、且大小与官方一致
            #   ⇒ 就是官方原版，别动。官方明确说没有 ⇒ 本地有就是第三方。
            #   快照里没记录的位置才退回旧判定（本地基线 → 内容标记）。
            snapshot = _snapshot_entry(ports, relative)
            local_size = ports.files.stat_size(path)
            entry = baseline_entry(ports, config, relative)
            verdict = _rules.loader_proxy_verdict(
                relative=relative,
                origin=origin,
                snapshot=snapshot,
                local_size=local_size,
                baseline_recorded=entry is not None,
                baseline_matches=(entry is not None
                                  and matches_baseline(ports, config, path, relative)),
            )
            if verdict == _rules.KEEP:
                continue
            if verdict == _rules.KEEP_UNPROVEN:
                _log(log, f"{relative}: 与 System32 不同，但基线里没有这个位置 —— "
                          "无从证明它被顶替，按「不一致才动」保留")
                continue
            backup = path.with_name(name + ".bak")
            found.append(Finding(
                "loader_proxy", relative, str(path),
                size=local_size, sha256=_sha(ports, path),
                detail=(f"{_rules.origin_label(origin)}；系统原版备份"
                        f"{'存在' if ports.files.is_file(backup) else '不存在'}"
                        f"（{backup.name}）"),
            ))
    return found


def _injector_data_files(ports: Ports, game_dir: Path) -> list[Finding]:
    """①.5 第三方注入器留下的**配置/日志**（`OptiScaler.ini` / `,OptiScaler.log`）。

    proxy 都移走了、这些还留着，用户会以为"没还原干净"。用户 2026-10-01 明确要求
    「一键还原游戏本体要**全部移走**」，所以一并备份移走（restore 时原样放回）。
    """
    found: list[Finding] = []
    for name in ports.layout.injector_data_names():
        path = game_dir / name
        if not ports.files.is_file(path):
            continue
        found.append(Finding(
            "injector_data", name, str(path), size=ports.files.stat_size(path),
            sha256=_sha(ports, path),
            detail="第三方注入器（OptiScaler）的配置/日志，原版游戏不会有",
        ))
    return found


def _plugin_entries(ports: Ports, game_dir: Path) -> list[Finding]:
    """② `plugin/` 里的 payload 与日志（含已被停用但没删掉的副本）。"""
    found: list[Finding] = []
    layout = ports.layout
    plugin_dir = game_dir / layout.plugin_dir_name()
    if not ports.files.is_dir(plugin_dir):
        return found
    for item in sorted(ports.files.list_dir(plugin_dir)):
        if not ports.files.is_file(item):
            continue
        relative = f"{plugin_dir.name}/{item.name}"
        category = _rules.plugin_item_category(
            relative=relative, name=item.name, suffix=item.suffix,
            disabled_suffix=layout.plugin_disabled_suffix(),
        )
        if category is None:
            continue
        lowered = item.name.lower()
        is_disabled = (lowered.endswith(layout.plugin_disabled_suffix().lower())
                       or "disabled" in lowered)
        if category == "plugin_payload":
            found.append(Finding(
                "plugin_payload", relative, str(item),
                size=ports.files.stat_size(item), sha256=_sha(ports, item),
                detail=_rules.payload_detail(is_disabled),
            ))
        else:
            found.append(Finding(
                "plugin_log", relative, str(item),
                size=ports.files.stat_size(item), detail="插件写的日志/探针输出",
            ))
    return found


def _plugin_data_dirs(ports: Ports, game_dir: Path) -> list[Finding]:
    """③ 插件在游戏目录写的数据目录（原版不可能有）。"""
    found: list[Finding] = []
    for name in PLUGIN_DATA_DIRS:
        path = game_dir / name
        if not ports.files.is_dir(path):
            continue
        found.append(Finding(
            "plugin_data", name, str(path), is_dir=True, size=ports.files.dir_size(path),
            detail="插件在游戏目录写的数据（characters/presets/logs/runtime）",
        ))
    return found


def _poser_data(ports: Ports, game_dir: Path, *, include_user_data: bool = False) -> list[Finding]:
    """③-b Endfield Poser 的数据（安装记录 / 它的备份 / 姿态库 / 表情校准）。

    只移动不删除；还原时按 manifest 原样搬回（与其它分类同一条路径）。
    手动还原（`include_user_data=True`）时一并收走用户协议确认记录与界面配置。
    """
    found: list[Finding] = []
    targets = list(POSER_DATA_PATHS) + (list(POSER_USER_DATA_PATHS) if include_user_data else [])
    for relative in targets:
        path = game_dir / relative
        if ports.files.is_file(path):
            found.append(Finding(
                "poser_data", relative, str(path), size=ports.files.stat_size(path),
                sha256=_sha(ports, path),
                detail="Endfield Poser 写的文件（净化会先备份，可用「一键还原」搬回）",
            ))
        elif ports.files.is_dir(path):
            found.append(Finding(
                "poser_data", relative, str(path), is_dir=True,
                size=ports.files.dir_size(path),
                detail="Endfield Poser 的数据目录（姿态库 / 表情校准 / 安装备份）",
            ))
    return found


def _eff_data(ports: Ports, game_dir: Path, *, include_user_data: bool = False) -> list[Finding]:
    """③-c EFF（Endfield Framework）的附属文件；手动还原时一并收走配置与 mods。"""
    found: list[Finding] = []
    targets = list(EFF_DATA_PATHS) + (list(EFF_USER_DATA_PATHS) if include_user_data else [])
    for relative in targets:
        path = game_dir / relative
        if ports.files.is_file(path):
            found.append(Finding(
                "eff_data", relative, str(path), size=ports.files.stat_size(path),
                sha256=_sha(ports, path),
                detail="EFF 写的文件（净化会先备份，可用「一键还原」搬回）",
            ))
        elif ports.files.is_dir(path):
            found.append(Finding(
                "eff_data", relative, str(path), is_dir=True,
                size=ports.files.dir_size(path),
                detail="EFF 的 Mod 目录（手动还原时一并备份移出，可一键还原）",
            ))
    plugin_dir = game_dir / ports.layout.plugin_dir_name()
    if ports.files.is_dir(plugin_dir):
        for base in EFF_BACKUP_BASES:
            for pattern in _rules.backup_variant_patterns(base):
                try:
                    candidates = ports.files.glob(plugin_dir, pattern)
                except OSError:
                    continue
                for item in candidates:
                    if ports.files.is_file(item):
                        rel = f"{plugin_dir.name}/{item.name}"
                        found.append(Finding(
                            "eff_data", rel, str(item),
                            size=ports.files.stat_size(item), sha256=_sha(ports, item),
                            detail="EFF 升级留下的旧文件备份（净化会先备份，可一键还原）",
                        ))
    return found


def _reshade_traces(ports: Ports, game_dir: Path, log: Logger,
                    existing: list[Finding]) -> list[Finding]:
    """③ ReShade 痕迹（**含可执行文件的子目录也要扫**，2026-10-09）。

    真实误装的形态就是子目录里躺着一整套（`AntiCheatExpert\\dxgi.dll` +
    `ReShade.ini` + `reshade-shaders\\`）。
    """
    found: list[Finding] = []
    layout = ports.layout
    for root in layout.scan_roots(game_dir):
        for name in RESHADE_MARKERS:
            path = root / name
            label = _paths.relative_label(game_dir, path)
            # ⚠️ **去重**（2026-10-05）：`d3d12.dll` / `dxgi.dll` 这些名字**同时**出现在
            # ① 段的 loader proxy 名单里 —— 一个文件既被判"第三方 proxy"（① 段）、
            # 内容又像 ReShade 载荷（这一段）时会被报**两次**，净化清单里同一份文件出现两条
            # （备份/还原时两边互相打架）。同相对路径只留先出现的那条。
            if any(item.relative == label for item in existing) or any(
                    item.relative == label for item in found):
                continue
            if ports.files.is_file(path):
                if (_rules.reshade_marker_needs_content_check(name)
                        and not looks_like_reshade_payload(ports, path)):
                    _log(log, f"跳过 {label}：内容不像 ReShade 载荷（可能是游戏自带或他方注入）")
                    continue
                found.append(Finding(
                    "reshade", label, str(path), size=ports.files.stat_size(path),
                    sha256=_sha(ports, path),
                    detail="ReShade 痕迹：本方案的承诺是不往游戏目录写这些东西",
                ))
            elif ports.files.is_dir(path):
                found.append(Finding(
                    "reshade", label, str(path), is_dir=True,
                    size=ports.files.dir_size(path),
                    detail="ReShade shader 目录残留",
                ))
    return found


def looks_like_reshade_payload(ports: Ports, path: Path) -> bool:
    """内容级判定：这个 dll 是否真的是 ReShade / 我们的注入载荷。

    判定不了时**保守返回 False**（2026-10-04 修：原来返回 True）。这个函数是"要不要
    把这个文件移走"的判据：返回 True = 会被备份并从游戏目录**移走**。判定本身抛错时
    当作"不是我们的载荷"—— 漏移只是体检少报一项（用户毫无感觉），而误移会让
    **游戏当场起不来**（游戏自带的 d3d12.dll 被搬走，要用户自己点还原才能回来）。
    """
    layout = ports.layout
    try:
        if layout.looks_like_loader_proxy(path):
            return True
        # 2026-10-01：补一条更宽的第三方判定（OptiScaler 特征 / 顶替了系统模块），
        # 否则 OptiScaler 那类注入会被当成游戏自带文件而留下。
        if layout.proxy_origin(path):
            return True
        return bool(layout.looks_like_reshade_dll(path))
    except (OSError, ValueError):
        return False


def _reshade_rotated_logs(ports: Ports, game_dir: Path) -> list[Finding]:
    """ReShade 的**轮转日志**（`ReShade.log1` / `ReShade.log2`…）。

    `RESHADE_MARKERS` 只能列精确名，于是"游戏目录里装过 ReShade"的铁证会一直留着
    （2026-10-05 反馈者的包里就有 `ReShade.log1`，净化完全不认它）。
    """
    found: list[Finding] = []
    for extra in ports.files.glob(game_dir, "ReShade.log[0-9]*"):
        if not ports.files.is_file(extra):
            continue
        found.append(Finding(
            "reshade", extra.name, str(extra), size=ports.files.stat_size(extra),
            sha256=_sha(ports, extra),
            detail="ReShade 的轮转日志（说明游戏目录里装过 ReShade）",
        ))
    return found


def _dlss5_libs(ports: Ports, game_dir: Path) -> list[Finding]:
    """DLSS5 专属运行库（游戏原版没有）。"""
    found: list[Finding] = []
    for name in DLSS5_ONLY_LIBS:
        path = game_dir / name
        if not ports.files.is_file(path):
            continue
        found.append(Finding(
            "dlss5_lib", name, str(path), size=ports.files.stat_size(path),
            sha256=_sha(ports, path),
            detail="DLSS5 神经渲染专用运行库，游戏原版没有这个文件",
        ))
    return found


def _injection_artifacts(ports: Ports, game_dir: Path) -> list[Finding]:
    """①.6 第三方加载器/注入器留下的**非 DLL 痕迹**（2026-10-04 加）。

    用户当天原话：「在设置做个开关，一键还原终末地**清除所有第三方注入**，默认开，
    开了之后**不管是不是管理器注入的，都要去掉（要备份）**」。
    上面 ①/①.5 只覆盖"proxy DLL"与 OptiScaler 的几个文件；3DMigoto / 自造 loader
    在游戏目录里还会留下 `d3dx.ini` / `d3dx_user.ini` / `ShaderFixes\\` /
    `loader_debug.log` / `inject_order.txt` / `mc_bootstrap.*` —— 那些同样是
    "原版不会有"的东西，留着就谈不上"清干净"。只移动不删除，随时可还原。
    """
    found: list[Finding] = []
    for name in ports.layout.injection_artifacts():
        path = game_dir / name
        try:
            if ports.files.is_file(path):
                found.append(Finding(
                    "injector_data", name, str(path), size=ports.files.stat_size(path),
                    sha256=_sha(ports, path),
                    detail="第三方加载器/注入器留下的配置或日志（原版游戏不会有）",
                ))
            elif ports.files.is_dir(path):
                found.append(Finding(
                    "injector_data", name, str(path), is_dir=True,
                    size=ports.files.dir_size(path),
                    detail="第三方加载器的 shader 缓存目录（原版游戏不会有）",
                ))
        except OSError:
            continue
    return found


def _overridden_nvngx(ports: Ports, game_dir: Path) -> list[Finding]:
    """④ 被替换过的 nvngx（原版大小不同即可疑，另看 `.game_original` 备份）。"""
    found: list[Finding] = []
    for name, new_size in NEW_NVNGX_SIZES.items():
        path = game_dir / name
        if not (ports.files.is_file(path) and ports.files.stat_size(path) == new_size):
            continue
        original = path.with_name(name + ".game_original")
        found.append(Finding(
            "nvngx_overridden", name, str(path), size=ports.files.stat_size(path),
            sha256=_sha(ports, path),
            detail=(f"是方案里的新版（{new_size:,} B）；游戏原版备份"
                    f"{'在 ' + original.name if ports.files.is_file(original) else '不存在，需重装或校验文件'}"),
        ))
    return found


def _injector_backups(ports: Ports, game_dir: Path) -> list[Finding]:
    """⑤ 游戏目录里遗留的**备份文件**（2026-10-09 用户要求：「在终末地本体清空之后，
    不要留备份在终末地的文件夹，全部处理到外面」）。

    为什么单列一类：`<game>\\d3dcompiler_47.dll.bak` 这类原版备份是**注入过程的副产品**
    （loader 把原版挪成 `.bak`、再把自己的 proxy 放上去）。净化把 proxy 移走后，这些
    `.bak` 就成了没有主人的残留 —— 原版游戏目录里不会有它们，而用户看到的是"我点了
    还原、目录里还是一堆备份文件"。所以它们要和 proxy 一样被搬进**外部**备份区。

    ⚠️ 只认**已知注入相关名字**的备份变体（`<名字>.bak*` / `<名字>.game_original` /
       `<名字>.mc.bak*`）：游戏自己带的、用户自己放的 `.bak` 一律不碰。
    ⚠️⚠️ 顺序上它们必须**最后搬**（见 `clean.backup_and_clean`）：`<name>.bak` 是"把系统
       原版放回游戏目录"的来源，先搬走就只能退而从 System32 取，用的就不是游戏原本那份了。
    """
    found: list[Finding] = []
    layout = ports.layout
    bases = (
        list(layout.loader_proxy_modules())
        + list(RESHADE_MARKERS)
        + list(DLSS5_ONLY_LIBS)
        + list(NEW_NVNGX_SIZES)
        + list(layout.injector_data_names())
        + list(layout.injection_artifacts())
    )
    for base in bases:
        for pattern in _rules.backup_variant_patterns(base):
            try:
                candidates = ports.files.glob(game_dir, pattern)
            except OSError:
                continue
            for item in candidates:
                try:
                    if not ports.files.is_file(item):
                        continue
                    found.append(Finding(
                        "injector_backup", item.name, str(item),
                        size=ports.files.stat_size(item), sha256=_sha(ports, item),
                        detail=("第三方注入器/加载器留下的备份文件；净化会一并搬到外部备份区，"
                                "还原时按清单原样搬回（完全可还原）"),
                    ))
                except OSError:
                    continue
    return found


def _dedupe(findings: list[Finding]) -> list[Finding]:
    """去重（2026-10-04 加）：同一路径可能被两个分类扫到（例如 `ShaderFixes` 既在
    加载器痕迹清单里、目录里又可能有 ReShade 痕迹）—— 重复条目会让净化把同一份
    东西搬两次，第二次源已不在 ⇒ 报成错误、`ok=False`（"失败保留原状"看起来坏了）。
    按绝对路径去重，先出现的分类优先。
    """
    unique: list[Finding] = []
    seen: set[str] = set()
    for finding in findings:
        key = finding.absolute.lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(finding)
    return unique


def audit(ports: Ports, config: Any, *, log: Logger = None,
          include_user_data: bool = False) -> dict[str, Any]:
    """列出游戏目录里所有**原版不会有**的东西。"""
    # ⚠️ `prefer_actual=True`（2026-10-04）：审计必须针对"**用户实际在玩的那份**"——
    #    反馈者那台 `config.game_exe` 指向 D 盘、XXMI 实际跑 E 盘，于是整份审计结论
    #    （含"游戏目录里没有检测到第三方注入 proxy"）都指向一个他根本不玩的安装。
    game_dir = ports.layout.game_dir(config, prefer_actual=True)
    if game_dir is None:
        return {"ok": False, "message": msg("common.game_dir_not_found"), "game_dir": "",
                "findings": [], "clean": False}

    findings: list[Finding] = []
    findings.extend(_loader_proxies(ports, config, game_dir, log))
    findings.extend(_injector_data_files(ports, game_dir))
    findings.extend(_plugin_entries(ports, game_dir))
    findings.extend(_plugin_data_dirs(ports, game_dir))
    findings.extend(_poser_data(ports, game_dir, include_user_data=include_user_data))
    findings.extend(_eff_data(ports, game_dir, include_user_data=include_user_data))
    findings.extend(_reshade_traces(ports, game_dir, log, findings))
    findings.extend(_reshade_rotated_logs(ports, game_dir))
    findings.extend(_dlss5_libs(ports, game_dir))
    findings.extend(_injection_artifacts(ports, game_dir))
    findings.extend(_overridden_nvngx(ports, game_dir))
    findings.extend(_injector_backups(ports, game_dir))
    findings = _dedupe(findings)

    return {
        "ok": not findings,
        "clean": not findings,
        "game_dir": str(game_dir),
        "findings": [f.to_dict() for f in findings],
        "counts": {category: sum(1 for f in findings if f.category == category)
                   for category in CATEGORY_LABELS if any(f.category == category for f in findings)},
    }


def injection_snapshot(ports: Ports, config: Any) -> set[str]:
    """游戏目录里**此刻**有哪些"原版不会有"的注入物 → 相对路径集合。

    只回答"在不在"、**不算 sha256**：它给"**净化后按开关铺回了哪些**"做前后差集用
    （用户 2026-10-05 要求：「净化后没有'按开关铺回了哪些'的显式说明也做一下」）。
    每次一键启动要跑两遍，不该为它哈希几十 MB。

    与 `audit()` 同一套判据（同一批名单与 `proxy_origin()`），只是省掉哈希与详情。
    """
    game_dir = ports.layout.game_dir(config, prefer_actual=True)
    if game_dir is None:
        return set()
    layout = ports.layout
    found: set[str] = set()
    for name in layout.loader_proxy_modules():
        path = game_dir / name
        try:
            if not ports.files.is_file(path):
                continue
            origin = layout.proxy_origin(path)
        except OSError:
            continue
        if not origin:
            continue
        # 与 audit() 同一条规则（2026-12-06）：只有「基线里记过这个位置且内容对不上」
        # 才算注入；基线没记录就按「不一致才动」保留。
        if origin == "third-party" and _rules.may_be_game_bundled(name):
            if matches_baseline(ports, config, path, name):
                continue
            if baseline_entry(ports, config, name) is None:
                continue
        found.add(name)
    for name in layout.injector_data_names():
        try:
            if ports.files.is_file(game_dir / name):
                found.add(name)
        except OSError:
            continue
    plugin_dir = game_dir / layout.plugin_dir_name()
    if ports.files.is_dir(plugin_dir):
        try:
            for item in ports.files.list_dir(plugin_dir):
                if ports.files.is_file(item):
                    found.add(f"{plugin_dir.name}/{item.name}")
        except OSError:
            pass
    return found
